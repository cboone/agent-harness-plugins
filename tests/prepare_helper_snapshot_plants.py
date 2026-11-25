"""Generate reproducible mutations of the snapshot boundary."""

import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = Path("docs/reviews/2026-11-07-helper-snapshot-plants")
PLUGINS = ["plant-defects", "review-pr-with-codex", "review-until-clean",
           "review-anti-patterns", "trim-comments", "trim-text"]



def write_isolated(template, kind, judges):
    for name, judge in judges.items():
        value = json.loads(json.dumps(template))
        wrapper = DIRECTORY / (kind + "-" + name + "-check")
        code = "#!/usr/bin/env bash\nset -euo pipefail\n\n"
        if kind == "invocation":
            code += 'export REPO_ROOT\nREPO_ROOT="$(pwd -P)"\nsource "${REPO_ROOT}/bin/lib/git-environment.bash"\n'
        else:
            code += "source bin/lib/git-environment.bash\n"
        code += f"uv run --no-project python tests/helper_{kind}_test.py --case {judge}\n"
        (ROOT / wrapper).write_text(code)
        (ROOT / wrapper).chmod(0o755)
        value["check"], value["judge"] = str(wrapper), judge
        value["inputs"] = sorted(set(value["inputs"] + [str(wrapper)]))
        if kind == "snapshot":
            value["variants"] = [variant for variant in value["variants"] if variant["name"] == name]
            value["green"]["contains"] = ["ASSERTION verdict: helper-snapshots: pass"]
        else:
            value["variants"][0]["name"] = name
        marker = value["variants"][0]["red"]["contains"][-1]
        if kind == "invocation":
            marker = {"script-guard": "script-guard-refusal", "guard-presence": "guard-presence-refusal", "library-guard": "library-guard-refusal",
                      "direct-library": "direct-library-refusal", "load-stop": "library-load-stop-refusal",
                      "wrapped-settings": "wrapped-setting-refusal", "evidence-guard": "evidence-guard-refusal"}[name]
        value["variants"][0]["red"]["contains"] = ["FAIL: " + judge, "AssertionError", marker]
        (ROOT / f"2026-11-07-helper-{kind}-{name}-plants.json").write_text(json.dumps(value, indent=2) + "\n")



def write_producer_plants(template):
    value = json.loads(json.dumps(template))
    judges = {}
    aspects = "plugins/review-pr-with-codex/scripts/codex-aspects"
    gate = "plugins/plant-defects/scripts/checked-gate"
    tool = "plugins/plant-defects/scripts/helper-snapshot"
    core = "plugins/plant-defects/scripts/checked_core.py"
    text = (ROOT / aspects).read_text()
    patches = []
    guard_start = text.index('function require_scope_file() {\n') + len('function require_scope_file() {\n')
    scope_guard = text[guard_start:text.index('\n\n', guard_start)] + '\n'
    if "'.helper_bundle == $bundle'" not in scope_guard or 'produced this scope' not in scope_guard:
        raise ValueError("scope producer predicate differs from its reviewed form")
    if text.count(scope_guard) != 1:
        raise ValueError("scope producer predicate anchor changed")
    patches.append(("scope-producer-predicate", aspects, text.replace(scope_guard, ''), "test_foreign_scope_validate_is_refused", "scope-producer-refusal"))
    consumers = [
        ("validate", "cmd_validate", '  require_scope_file "${scope}"\n'),
        ("prompt", "cmd_prompt", '  require_scope_file "${scope}"\n'),
        ("run", "cmd_run", '  require_scope_file "${scope}"\n'),
        ("gate_before", "cmd_gate", '  require_scope_file "${scope}"\n'),
        ("gate_after", "cmd_gate", '  require_scope_file "${after}"\n'),
        ("finish_before", "cmd_gate", '  require_scope_file "${scope}"\n'),
        ("finish_after", "cmd_gate", '  require_scope_file "${after}"\n'),
        ("changes_before", "cmd_changes", '  require_scope_file "${before}"\n'),
        ("changes_after", "cmd_changes", '  require_scope_file "${after}"\n'),
    ]
    for name, function, line in consumers:
        start = text.index('function ' + function + '() {')
        end = text.index('\n}\n', start) + 3
        body = text[start:end]
        if body.count(line) != 1:
            raise ValueError("scope consumer guard anchor changed: " + name)
        changed = text[:start] + body.replace(line, '') + text[end:]
        patches.append(("scope-producer-" + name.replace('_', '-'), aspects, changed,
                        "test_foreign_scope_" + name + "_is_refused", "scope-producer-refusal"))
    status_guard = '     elif any($statuses[0][]; .helper_bundle != $bundle) then "a selected aspect status names a different helper bundle"\n'
    cleanup_guard = '      elif any($v[0][]; .helper_bundle != $bundle) then "cleanup status names a different helper bundle"\n'
    specs = [
        ("status-producer-emission", aspects, '      membership_paths: ($members[0] | map(.path)),\n      helper_bundle: $bundle', '      membership_paths: ($members[0] | map(.path))', "test_status_records_include_producer", "status-producer-record"),
        ("status-producer-foreign", aspects, status_guard, '', "test_foreign_status_producer_is_refused", "foreign-status-producer-refusal"),
        ("status-producer-missing", aspects, status_guard, '', "test_missing_status_producer_is_refused", "missing-status-producer-refusal"),
        ("cleanup-status-producer-foreign", aspects, cleanup_guard, '', "test_foreign_cleanup_status_producer_is_refused", "cleanup-status-producer-refusal"),
        ("cleanup-status-producer-missing", aspects, cleanup_guard, '', "test_missing_cleanup_status_producer_is_refused", "cleanup-status-producer-refusal"),
        ("status-producer-legacy", aspects, status_guard, status_guard.replace('.helper_bundle != $bundle', '(has("helper_bundle") | not) or .helper_bundle != $bundle'), "test_legacy_direct_status_is_accepted", "legacy-status-acceptance"),
        ("cleanup-status-producer-legacy", aspects, cleanup_guard, cleanup_guard.replace('.helper_bundle != $bundle', '(has("helper_bundle") | not) or .helper_bundle != $bundle'), "test_legacy_direct_status_is_accepted", "legacy-cleanup-status-acceptance"),
        ("gate-render-producer", gate, '    require_helper_bundle(value)\n', '', "test_gate_render_producer_is_refused", "gate-producer-refusal"),
        ("gate-verify-producer", gate, '    require_helper_bundle(value)\n', '', "test_gate_verify_producer_is_refused", "gate-producer-refusal"),
        ("core-producer-predicate", core, 'value.get("helper_bundle") == helper_bundle_identity()', 'True', "test_gate_render_producer_is_refused", "gate-producer-refusal"),
        ("context-producer", tool, 'current == json.loads(os.environ["HELPER_BUNDLE_IDENTITY"])', 'True', "test_invocation_context_producer_is_refused", "context-producer-refusal"),
        ("context-producer-path", tool, 'snapshot == context and expected == os.environ["HELPER_SNAPSHOT_HASH"]', 'True', "test_invocation_context_path_is_refused", "invocation-context-refusal"),
        ("context-producer-hash", tool, 'snapshot == context and expected == os.environ["HELPER_SNAPSHOT_HASH"]', 'True', "test_invocation_context_hash_is_refused", "invocation-context-refusal"),
        ("snapshot-producer-version", tool, 'all(value[key] == metadata[key] for key in ("name", "version"))', 'True', "test_snapshot_producer_metadata_is_refused", "snapshot-producer-metadata-refusal"),
        ("snapshot-producer-hash", tool, 'identity(members) == value["sha256"]', 'True', "test_snapshot_producer_metadata_is_refused", "snapshot-producer-metadata-refusal"),
        ("backend-producer", tool, 'set(backend) == {"nonce", "helper_bundle", "exit_code"}\n            and backend["helper_bundle"] == bundle_identity(value)', 'True', "test_backend_record_producer_is_refused", "backend-producer-refusal"),
    ]
    for name, source, old, new, judge, marker in specs:
        original = (ROOT / source).read_text()
        if original.count(old) != 1:
            raise ValueError("producer mutation anchor changed: " + name)
        patches.append((name, source, original.replace(old, new), judge, marker))
    for name, source, changed, judge, marker in patches:
        original = (ROOT / source).read_text()
        patch = DIRECTORY / (name + '.patch')
        (ROOT / patch).write_text(''.join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile='a/'+source, tofile='b/'+source)))
        value['inputs'].append(str(patch))
        value['variants'].append(dict(name=name, patch=str(patch), red=dict(exit_code=1, contains=[marker])))
        judges[name] = judge
    write_isolated(value, 'snapshot', judges)


def main():
    (ROOT / DIRECTORY).mkdir(exist_ok=True)
    tool = "plugins/plant-defects/scripts/helper-snapshot"
    core = "plugins/plant-defects/scripts/checked_core.py"
    aspects = "plugins/review-pr-with-codex/scripts/codex-aspects"
    scope = "plugins/review-pr-with-codex/scripts/review-scope"
    mutations = [
        ("cache-path", tool, 'target = snapshot.absolute() / "bundle" / entry\n    env = environment(snapshot, expected, value)',
         'target = Path(value["source"]) / entry\n    env = environment(snapshot, expected, value)\n'
         '    for key in ("HELPER_SNAPSHOT_PATH", "HELPER_SNAPSHOT_HASH", "HELPER_BUNDLE_IDENTITY"):\n'
         '        env.pop(key, None)',
         "test_release_during_run_deletes_cache", "release-survival"),
        ("snapshot-bytes", tool, 'files[name] = dict(sha256=digest(data),',
         'files[name] = dict(sha256=digest(b"" if name == "README.md" else data),',
         "test_tampered_snapshot_is_refused", "snapshot-byte-refusal"),
        ("snapshot-modes", tool, 'mode=stat.S_IMODE(info.st_mode))',
         'mode=0o644 if name == "README.md" else stat.S_IMODE(info.st_mode))',
         "test_tampered_mode_is_refused", "snapshot-mode-refusal"),
        ("other-bundle", core, 'require(value.get("helper_bundle") == helper_bundle_identity(),',
         'require(True,', "test_release_during_run_deletes_cache", "different-bundle-refusal"),
        ("caller-membership", tool, '    require_member(caller, root, value, file_ids)\n',
         '', "test_caller_membership_is_refused", "caller-membership-refusal"),
        ("caller-inode", tool,
         'and (info.st_dev, info.st_ino) == file_ids[name] == (current.st_dev, current.st_ino),',
         'and True,', "test_caller_inode_change_is_refused", "caller-inode-refusal"),
        ("repository-identity", scope, "} | repository_identity'", "} + {helper_bundle: env.HELPER_BUNDLE_IDENTITY}'",
         "test_repository_identity_is_shared", "repository-id-composition"),
        ("recursive-identity", scope,
         '| .submodules |= map(if .initialized then .scope |= repository_identity else . end);',
         ';', "test_recursive_repository_identity_is_shared", "recursive-id-composition"),
        ("missing-reply-provenance", aspects,
         'elif $bundle != null and ($values[0] | has("helper_bundle") | not) then "the output has no helper_bundle provenance"\n'
         '        elif $values[0].helper_bundle != $bundle then "the output names a different helper bundle"',
         'elif ($values[0] | has("helper_bundle")) and $values[0].helper_bundle != $bundle then "the output names a different helper bundle"',
         "test_result_provenance_is_independent", "missing-result-provenance"),
        ("reply-producer", aspects, '$values[0].helper_bundle != $bundle', 'false',
         "test_result_provenance_is_independent", "different-result-producer"),
        ("missing-gate-provenance", aspects,
         'elif $bundle != null and any($results[0][]; has("helper_bundle") | not) then "a review has no helper_bundle provenance"\n'
         '     elif any($results[0][]; .helper_bundle != $bundle) then "a review names a different helper bundle"',
         'elif any($results[0][]; has("helper_bundle") and .helper_bundle != $bundle) then "a review names a different helper bundle"',
         "test_result_provenance_is_independent", "gate-missing-result-provenance"),
        ("gate-producer", aspects, 'any($results[0][]; .helper_bundle != $bundle)', 'false',
         "test_result_provenance_is_independent", "gate-result-producer-refusal"),
        ("outside-aspects", aspects, '[[ "${selected_aspects}" != "${bundled_aspects}" ]]', '[[ false == true ]]',
         "test_unbundled_aspects_are_refused", "unbundled-aspects-refusal"),
        ("fixture-context", "bin/lib/git-environment.bash",
         ' | HELPER_BUNDLE_IDENTITY | HELPER_SNAPSHOT_PATH | HELPER_SNAPSHOT_HASH', '',
         "test_fixture_launcher_clears_context", "fixture-context-reset"),
    ]
    for name in ("checked-gate", "checked-plant"):
        mutations.append(("partial-" + name, "plugins/plant-defects/scripts/" + name,
                          'if any(name in os.environ for name in ("HELPER_SNAPSHOT_PATH", "HELPER_SNAPSHOT_HASH", "HELPER_BUNDLE_IDENTITY")):',
                          'if os.environ.get("HELPER_SNAPSHOT_PATH"):',
                          "test_partial_snapshot_context_is_refused", "partial-context-refusal"))
    for name in ("review-scope", "codex-aspects", "check-edit-worktree"):
        plugin = "review-anti-patterns" if name == "check-edit-worktree" else "review-pr-with-codex"
        mutations.append(("partial-" + name, "plugins/" + plugin + "/scripts/" + name,
                          'if [[ -n "${HELPER_SNAPSHOT_PATH+x}${HELPER_SNAPSHOT_HASH+x}${HELPER_BUNDLE_IDENTITY+x}" ]]; then',
                          'if [[ -n "${HELPER_SNAPSHOT_PATH:-}" ]]; then',
                          "test_partial_snapshot_context_is_refused", "partial-context-refusal"))
    inputs = ["tests/helper_snapshot_judge_test.py", "tests/helper_snapshot_judge.py", "tests/helper_snapshot_test.py", "tests/fixtures/helper-snapshot-proof", "tests/fixtures/helper-snapshot-codex", "tests/fixtures/helper-snapshot-uv", "bin/lib/git-environment.bash"]
    for name in PLUGINS:
        inputs.extend(p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "plugins" / name).rglob("*"))
                      if p.is_file())
    variants = []
    for name, source, old, new, assertion, marker in mutations:
        text = (ROOT / source).read_text()
        if text.count(old) != 1:
            raise ValueError(f"mutation anchor changed: {name}")
        patch = DIRECTORY / (name + ".patch")
        (ROOT / patch).write_text("".join(difflib.unified_diff(
            text.splitlines(keepends=True), text.replace(old, new).splitlines(keepends=True),
            fromfile="a/" + source, tofile="b/" + source)))
        if name in ("partial-review-scope", "partial-codex-aspects"):
            library = "plugins/review-pr-with-codex/scripts/review-git.bash"
            library_text = (ROOT / library).read_text()
            predicate = 'if [[ -n "${HELPER_SNAPSHOT_PATH+x}${HELPER_SNAPSHOT_HASH+x}${HELPER_BUNDLE_IDENTITY+x}" ]]; then'
            if library_text.count(predicate) != 1:
                raise ValueError("library context mutation anchor changed")
            with (ROOT / patch).open("a") as output:
                output.write("".join(difflib.unified_diff(library_text.splitlines(keepends=True),
                    library_text.replace(predicate, 'if [[ -n "${HELPER_SNAPSHOT_PATH:-}" ]]; then').splitlines(keepends=True),
                    fromfile="a/"+library, tofile="b/"+library)))
        inputs.append(patch.as_posix())
        variants.append(dict(name=name, patch=patch.as_posix(), red=dict(exit_code=1,
                             contains=["ASSERTION verdict: " + assertion + ": fail", marker])))
    control_source = "plugins/plant-defects/README.md"
    control_text = (ROOT / control_source).read_text()
    control_patch = DIRECTORY / "valid-context-control.patch"
    (ROOT / control_patch).write_text("".join(difflib.unified_diff(
        control_text.splitlines(keepends=True), (control_text + "\nSnapshot control fixture.\n").splitlines(keepends=True),
        fromfile="a/" + control_source, tofile="b/" + control_source)))
    inputs.append(control_patch.as_posix())
    manifest = dict(inputs=sorted(inputs), check="tests/fixtures/helper-snapshot-proof", timeout=300,
                    green=dict(exit_code=0, contains=["ASSERTION verdict: helper-snapshots: pass",
                                                     "CONTEXT control: valid-snapshot: pass"]),
                    variants=variants, controls=[dict(name="valid-context", patch=control_patch.as_posix())])
    (ROOT / "2026-11-07-helper-snapshot-plants.json").write_text(json.dumps(manifest, indent=2) + "\n")

    validator = "bin/validate-plugins"
    text = (ROOT / validator).read_text()
    anchor = "if (direct && !wrapped) {"
    if text.count(anchor) != 1:
        raise ValueError("snapshot instruction guard anchor changed")
    patch = DIRECTORY / "instruction-guard.patch"
    (ROOT / patch).write_text("".join(difflib.unified_diff(
        text.splitlines(keepends=True), text.replace(anchor, "if (0) {").splitlines(keepends=True),
        fromfile="a/" + validator, tofile="b/" + validator)))
    invocation_inputs = ["tests/helper_snapshot_judge_test.py", "tests/helper_snapshot_judge.py", "README.md", "tests/helper_invocation_test.py", "tests/fixtures/helper-invocation-proof",
                         "tests/fixtures/helper-invocation-setup",
                         "tests/fixtures/validate-plugin-fixture", patch.as_posix(), control_patch.as_posix()]
    for directory in ("plugins", "bin", "docs", ".claude-plugin"):
        invocation_inputs.extend(p.relative_to(ROOT).as_posix() for p in sorted((ROOT / directory).rglob("*"))
                                 if p.is_file() and not p.is_symlink())
    invocation = dict(inputs=sorted(set(invocation_inputs)), check="tests/fixtures/helper-invocation-proof",
                      setup="tests/fixtures/helper-invocation-setup", timeout=300,
                      fixture_hashes={"tests/fixtures/validate-plugin-fixture": hashlib.sha256(
                          (ROOT / "tests/fixtures/validate-plugin-fixture").read_bytes()).hexdigest()},
                      green=dict(exit_code=0, contains=["ASSERTION verdict: helper-invocations: pass"]),
                      variants=[dict(name="instruction-guard", patch=patch.as_posix(), red=dict(exit_code=1,
                        contains=["ASSERTION verdict: test_direct_cache_is_refused: fail", "direct-cache-refusal",
                                  "ASSERTION verdict: test_direct_alias_is_refused: fail", "direct-alias-refusal"]))],
                      controls=[dict(name="verified-invocation", patch=control_patch.as_posix())])
    (ROOT / "2026-11-07-helper-invocation-plants.json").write_text(json.dumps(invocation, indent=2) + "\n")

    resume = json.loads(json.dumps(manifest))
    resume["check"] = "tests/fixtures/helper-snapshot-resume-proof"
    resume["variants"] = [v for v in resume["variants"] if v["name"] in ("fixture-phase", "cache-path", "snapshot-bytes", "snapshot-modes") or v["name"].startswith("partial-")]
    files = [aspects, "plugins/review-pr-with-codex/scripts/review-scope", "plugins/review-until-clean/scripts/review-scope", "plugins/review-anti-patterns/scripts/check-edit-worktree", "plugins/review-pr-with-codex/scripts/review-git.bash", "plugins/review-until-clean/scripts/review-git.bash"]
    patches = []
    for name in files:
        original = (ROOT / name).read_text()
        changed = original.replace(' > /dev/null || exit 1', ' > /dev/null').replace(' > /dev/null || return', ' > /dev/null')
        changed = changed.replace('source "${SCRIPT_DIR}/review-git.bash" || exit 1', 'source "${SCRIPT_DIR}/review-git.bash"')
        patches.extend(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+name, tofile="b/"+name))
    extra = [("conditional-source", "".join(patches), "test_conditional_source_is_refused", "conditional-source-refusal")]
    name = "tests/helper_snapshot_judge.py"
    original = (ROOT / name).read_text()
    changed = original.replace('raise RuntimeError(message)', 'raise AssertionError(message)')
    extra.append(("fixture-phase", "".join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+name, tofile="b/"+name)), "test_fixture_phase_failures_are_refused", "fixture-phase-refusal"))
    name = "plugins/review-anti-patterns/skills/review-anti-patterns/references/codex-exec.md"
    original = (ROOT / name).read_text()
    fallback_guard = ('  uv run --script "${launcher}" verify "${snapshot}" "${snapshot_hash}" > /dev/null || exit 1\n'
                      '  uv run --script "${launcher}" allow-fallback "${snapshot}" "${snapshot_hash}" \\\n'
                      '    "${invocation_dir}" "${invocation_nonce}" "${codex_status}" > /dev/null || exit 1\n')
    if original.count(fallback_guard) != 1:
        raise ValueError("fallback verification anchor changed")
    changed = original.replace('    exit "${codex_status}"\n', '').replace(fallback_guard, '')
    extra.append(("terminal-refusal", "".join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+name, tofile="b/"+name)), "test_documented_refusal_is_terminal", "documented-refusal-terminal"))
    lifecycle_judges = {}
    for plugin in ("review-anti-patterns", "trim-comments", "trim-text"):
        source = f"plugins/{plugin}/skills/{plugin}/references/codex-exec.md"
        original = (ROOT / source).read_text()
        if original.count(fallback_guard) != 1:
            raise ValueError("consumer fallback verification anchor changed")
        changed = original.replace(fallback_guard, '')
        for failure, judge in (("deletion", "test_documented_launcher_deletion_is_terminal"),
                               ("invalidity", "test_documented_launcher_invalidity_is_terminal"),
                               ("transient", "test_documented_transient_startup_is_terminal")):
            name = "launcher-" + failure + "-" + plugin
            extra.append((name, "".join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+source, tofile="b/"+source)), judge, "documented-refusal-terminal"))
            lifecycle_judges[name] = judge
    source = "plugins/plant-defects/scripts/helper-snapshot"
    original = (ROOT / source).read_text()
    protocol_mutations = [
        ("stale-marker", 'isinstance(value, dict) and value.get("nonce") == nonce', 'isinstance(value, dict)', "test_stale_invocation_is_refused", "stale-invocation-refusal"),
        ("missing-marker", 'started = read_invocation(directory, "started.json", nonce)', 'started = dict(nonce=nonce)', "test_missing_start_record_is_refused", "missing-start-refusal"),
        ("missing-backend", 'backend = read_invocation(directory, "backend.json", nonce)', 'backend = dict(nonce=nonce, helper_bundle=bundle_identity(value), exit_code=status)', "test_missing_backend_record_is_refused", "missing-backend-refusal"),
        ("private-directory", 'stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700', 'stat.S_ISDIR(info.st_mode)', "test_invocation_record_forms_are_refused", "invocation-form-refusal"),
        ("private-record", 'stat.S_IMODE(info.st_mode) == 0o600', 'True', "test_invocation_record_forms_are_refused", "invocation-form-refusal"),
        ("marker-shape", 'set(started) == {"nonce"}', 'True', "test_invocation_record_forms_are_refused", "invocation-form-refusal"),
        ("backend-identity", 'set(backend) == {"nonce", "helper_bundle", "exit_code"}\n            and backend["helper_bundle"] == bundle_identity(value)', 'True', "test_invocation_record_forms_are_refused", "invocation-form-refusal"),
        ("backend-status", 'type(backend["exit_code"]) is int and 0 <= backend["exit_code"] <= 255\n            and backend["exit_code"] == status', 'True', "test_backend_status_mismatch_is_refused", "backend-status-refusal"),
        ("reply-record", 'if status == 0:', 'if False:', "test_reply_failure_requires_record", "reply-record-refusal"),
        ("reply-record-shape", 'set(reply) == {"nonce", "reason"} and reply["reason"] in ("empty", "invalid")', 'True', "test_invalid_reply_record_is_refused", "invalid-reply-record-refusal"),
        ("reply-backend-status", 'invocation_evidence(snapshot, expected, directory, nonce, 0)', 'pass', "test_reply_record_requires_completed_backend", "reply-backend-status-refusal"),
        ("reserved-status", 'status != REFUSAL_STATUS', 'True', "test_reserved_backend_status_is_terminal", "reserved-backend-refusal"),
        ("write-private", 'os.fchmod(stream.fileno(), 0o600)', 'os.fchmod(stream.fileno(), 0o644)', "test_invocation_records_are_private", "private-invocation-record"),
        ("backend-verification", 'value = verify(snapshot, expected)\n    require(argv and argv[0]', 'value = json.loads((snapshot / "manifest.json").read_bytes())\n    require(argv and argv[0]', "test_recorded_backend_requires_verification", "recorded-backend-verification"),
        ("nonce-format", 'len(nonce) == 64 and all(char in "0123456789abcdef" for char in nonce)', 'True', "test_invalid_invocation_nonce_is_refused", "invalid-invocation-nonce"),
    ]
    for name, old, new, judge, marker in protocol_mutations:
        if original.count(old) != 1:
            raise ValueError("protocol mutation anchor changed: " + name)
        changed = original.replace(old, new)
        extra.append((name, "".join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+source, tofile="b/"+source)), judge, marker))
        lifecycle_judges[name] = judge
    core_source = (ROOT / core).read_text()
    reraise = "os.kill(os.getpid(), signum)"
    if core_source.count(reraise) != 1:
        raise ValueError("backend signal mutation anchor changed")
    exit_one = core_source.replace(reraise, "raise SystemExit(1)")
    patch = difflib.unified_diff(core_source.splitlines(keepends=True), exit_one.splitlines(keepends=True),
                                 fromfile="a/" + core, tofile="b/" + core)
    extra.append(("backend-signal", "".join(patch), "test_signalled_backend_is_terminal", "signalled-backend-status"))
    lifecycle_judges["backend-signal"] = "test_signalled_backend_is_terminal"
    if original.count('require(not any(directory.iterdir()),') != 1 or original.count('.open("xb") as stream:') != 2:
        raise ValueError("fresh invocation mutation anchor changed")
    changed = original.replace('require(not any(directory.iterdir()),', 'require(True,')
    changed = changed.replace('with (directory / name).open("xb") as stream:', 'with (directory / name).open("wb") as stream:')
    name = "fresh-invocation"
    extra.append((name, "".join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+source, tofile="b/"+source)), "test_reused_invocation_directory_is_refused", "reused-invocation-refusal"))
    lifecycle_judges[name] = "test_reused_invocation_directory_is_refused"
    name = "plugins/plant-defects/scripts/checked-plant"
    original = (ROOT / name).read_text()
    changed = original.replace('    require_helper_bundle(value)\n', '')
    extra.append(("plant-producer", "".join(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+name, tofile="b/"+name)), "test_plant_producer_mismatch_is_refused", "plant-producer-refusal"))
    libraries = ["plugins/review-pr-with-codex/scripts/review-git.bash", "plugins/review-until-clean/scripts/review-git.bash"]
    patches = []
    for name in libraries:
        original = (ROOT / name).read_text()
        changed = original.replace(" > /dev/null || return", " > /dev/null")
        patches.extend(difflib.unified_diff(original.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+name, tofile="b/"+name))
    extra.append(("loaded-library", "".join(patches), "test_loaded_library_returns_on_refusal", "loaded-library-refusal"))
    for name, content, assertion, marker in extra:
        patch = DIRECTORY / (name + ".patch")
        (ROOT / patch).write_text(content)
        resume["inputs"].append(str(patch))
        resume["variants"].append(dict(name=name, patch=str(patch), red=dict(exit_code=1, contains=["ASSERTION verdict: " + assertion + ": fail", marker])))
    resume["variants"] = [variant for variant in resume["variants"] if not variant["name"].startswith("partial-")]
    write_isolated(resume, "snapshot", {**lifecycle_judges,
        "fixture-phase": "test_fixture_phase_failures_are_refused",
        "cache-path": "test_release_during_run_deletes_cache", "snapshot-bytes": "test_tampered_snapshot_is_refused",
        "snapshot-modes": "test_tampered_mode_is_refused", "conditional-source": "test_conditional_source_is_refused",
        "terminal-refusal": "test_documented_refusal_is_terminal", "loaded-library": "test_loaded_library_returns_on_refusal", "plant-producer": "test_plant_producer_mismatch_is_refused"})

    resumed_invocation = json.loads(json.dumps(invocation))
    resumed_invocation["check"] = "tests/fixtures/helper-invocation-resume-proof"
    text = (ROOT / validator).read_text()
    changed = text
    policy_load = next(line.strip() for line in text.splitlines() if line.strip().startswith("if (command ~ /(source|"))
    for before in ('guards != 1', policy_load, 'if (!terminal)', 'if (library_load && !(verified_shell && normalized ~ /[|][|][[:space:]]+exit[[:space:]]+1/))', 'if (pending && !(approval && offline))'):
        if changed.count(before) != 1:
            raise ValueError("restart guard mutation anchor changed: " + before)
        changed = changed.replace(before, "if (0) {" if before == policy_load else ("0" if before == "guards != 1" else "if (0)"))
    patch = DIRECTORY / "guard-validator.patch"
    (ROOT / patch).write_text("".join(difflib.unified_diff(text.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+validator, tofile="b/"+validator)))
    resumed_invocation["inputs"].append(str(patch))
    resumed_invocation["variants"] = [dict(name="guard-validator", patch=str(patch), red=dict(exit_code=1, contains=[
        "ASSERTION verdict: test_script_guard_is_enforced: fail", "script-guard-refusal",
        "ASSERTION verdict: test_library_guard_is_enforced: fail", "library-guard-refusal",
        "ASSERTION verdict: test_direct_library_is_refused: fail", "direct-library-refusal",
        "ASSERTION verdict: test_wrapped_settings_are_enforced: fail", "wrapped-setting-refusal"]))]
    write_isolated(resumed_invocation, "invocation", {
        "script-guard": "test_script_guard_is_enforced", "guard-presence": "test_guard_presence_is_enforced", "library-guard": "test_library_guard_is_enforced",
        "direct-library": "test_direct_library_is_refused", "load-stop": "test_library_load_stop_is_enforced", "wrapped-settings": "test_wrapped_settings_are_enforced"})


    evidence = json.loads(json.dumps(invocation))
    text = (ROOT / validator).read_text()
    before = '(verify|check|allow-fallback|reply-failure)'
    if text.count(before) != 1:
        raise ValueError("evidence guard mutation anchor changed")
    changed = text.replace(before, '(verify|check)')
    patch = DIRECTORY / "evidence-guard.patch"
    (ROOT / patch).write_text("".join(difflib.unified_diff(text.splitlines(keepends=True), changed.splitlines(keepends=True), fromfile="a/"+validator, tofile="b/"+validator)))
    evidence["inputs"].append(str(patch))
    evidence["variants"] = [dict(name="evidence-guard", patch=str(patch), red=dict(exit_code=1, contains=["evidence-guard-refusal"]))]
    write_isolated(evidence, "invocation", {"evidence-guard": "test_evidence_guards_are_enforced"})
    write_producer_plants(resume)



if __name__ == "__main__":
    main()
