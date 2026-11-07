"""Execute documented enumeration; check the lifecycle instruction contract.

These checks cover skill text and its shell example, not model decisions about
completion, dates or meaningful names. Git repositories are disposable fixtures.
"""

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def require(condition, assertion):
    if not condition:
        raise AssertionError(assertion)


def run(argv, cwd, env):
    return subprocess.run(
        argv, cwd=cwd, env=env, check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def documents(root, skill):
    path = root / "plugins" / skill / "skills" / skill
    text = (path / "SKILL.md").read_text()
    require("./references/plan-handling.md" in text, "shared-reference-wired")
    reference = (path / "references/plan-handling.md").read_text()
    blocks = re.findall(r"```bash\n(.*?)\n```", reference, re.S)
    require(len(blocks) == 1, "enumeration-example-present")
    return text, reference, blocks[0]


def scope_mappings(text, reference):
    rows = {}
    for line in reference.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 4 or cells[0] not in {"Selection", "Answer", "Modifier", "Continuation"}:
            continue
        selector = cells[1].strip("`").casefold()
        require(selector not in rows, f"scope-map-duplicate:{selector}")
        rows[selector] = cells[2].strip("`")
        allowed = {"staged-only", "plans-only", "all-changes"} if cells[0] in {"Selection", "Answer"} else {"saved scope"}
        require(rows[selector] in allowed, f"scope-map-kind:{selector}")

    selectors = {
        "pr", "--staged", "--plan", "--all", "--push", "ordinary commit", "commit staged",
        "only staged changes", "include everything", "parent continuation",
        "commit the plan", "give the plan a meaningful name and commit",
        "commit the plan as one commit, then the changes as another",
        "commit, then push", "commit and push", "commit, then open a pr",
    }
    if "## Options" in text:
        options = text.split("## Options", 1)[1].split("\n## ", 1)[0]
        selectors.update(re.findall(r"\*\*(--[\w-]+)\*\*", options))
    selectors.update(name.casefold() for name in re.findall(r'^### "([^"]+)"$', text, re.M))
    selectors.update(name.casefold() for name in re.findall(r'"(commit[^"\n]+)"', text, re.I))
    for selector in sorted(selectors):
        require(selector in rows, f"scope-map:{selector}")
        require(rows[selector] in {"staged-only", "plans-only", "all-changes", "saved scope"}, f"scope-map-mode:{selector}")
    expected = {
        "pr": "all-changes", "--staged": "staged-only", "--plan": "plans-only", "commit staged": "staged-only",
        "--all": "all-changes", "--push": "saved scope", "ordinary commit": "all-changes",
        "only staged changes": "staged-only", "include everything": "all-changes",
        "parent continuation": "saved scope", "commit the plan": "plans-only",
        "give the plan a meaningful name and commit": "plans-only",
        "commit the plan as one commit, then the changes as another": "all-changes",
        "commit, then push": "saved scope", "commit and push": "saved scope",
        "commit, then open a pr": "saved scope",
    }
    for selector, scope in expected.items():
        require(rows[selector] == scope, f"scope-map-value:{selector}")
    return rows


def candidate_fixture(example, base):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_COUNT": "2",
        "GIT_CONFIG_KEY_0": "maintenance.autoDetach", "GIT_CONFIG_VALUE_0": "false",
        "GIT_CONFIG_KEY_1": "gc.autoDetach", "GIT_CONFIG_VALUE_1": "false",
        "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
        "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        "plan_base": base,
    })
    with tempfile.TemporaryDirectory(prefix="plan-handling-") as directory:
        repo = Path(directory)

        def git(*args):
            return run(["git", *args], repo, env)

        def write(path, content="# Plan\n"):
            target = repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)

        git("init", "-q", "-b", "main")
        write("README.md", "Fixture\n")
        write("docs/plans/todo/2026-11-07-unrelated.md")
        git("add", ".")
        git("-c", "commit.gpgSign=false", "commit", "-qm", "fixture base")
        git("checkout", "-qb", "feature/plans")
        committed = {
            "docs/plans/todo/wandering-copper-lantern.md",
            "docs/plans/done/2026-11-07-complete.md",
            "docs/plans/todo/2026-11-07-metadata.md",
            "docs/plans/todo/wandering-copper-build-plan.md",
            "docs/plans/wandering-copper-lantern.md",
            "docs/plans/todo/plan with spaces.md",
        }
        for path in committed:
            write(path, "---\nlifecycle: permanent\n---\n# Plan\n" if "metadata" in path else "# Plan\n")
        git("add", ".")
        git("-c", "commit.gpgSign=false", "commit", "-qm", "committed plans")
        require(git("status", "--porcelain") == b"", "fixture-clean-tree")

        def candidates():
            output = run(["bash", "--noprofile", "--norc", "-c", example], repo, env)
            require(not output or output.endswith(b"\0"), "nul-delimited-candidates")
            paths = set()
            for raw_path in output.split(b"\0"):
                if not raw_path:
                    continue
                path = os.fsdecode(raw_path)
                if (repo / path).is_file():
                    paths.add(path)
            return paths

        clean = candidates()
        require(clean == (committed if base else set()), "committed-candidate-union")
        uncommitted = {
            "docs/plans/todo/unstaged.md", "docs/plans/todo/staged.md",
            "docs/plans/todo/untracked.md", "docs/plans/todo/untracked-build-plan.md",
            "docs/plans/root-plan.md", "docs/plans/todo/untracked-metadata.md",
        }
        write("docs/plans/todo/unstaged.md")
        git("add", ".")
        git("-c", "commit.gpgSign=false", "commit", "-qm", "tracked plan")
        committed.add("docs/plans/todo/unstaged.md")
        write("docs/plans/todo/unstaged.md", "# Changed plan\n")
        for path in uncommitted - {"docs/plans/todo/unstaged.md"}:
            write(path, "---\nlifecycle: permanent\n---\n# Plan\n" if "metadata" in path else "# Plan\n")
        git("add", "docs/plans/todo/staged.md")
        write("docs/plans/todo/staged.md", "# Staged plan with further unstaged edits\n")
        write("docs/other.md")
        require(candidates() == ((committed if base else set()) | uncommitted), "uncommitted-candidate-union")


def check(root, skill, proof):
    text, reference, example = documents(root, skill)
    flat = " ".join(reference.split())
    if proof == "union":
        candidate_fixture(example, "main")
    elif proof == "fallback":
        candidate_fixture(example, "")
        require("On the default branch itself, or when no base resolves" in flat, "default-branch-fallback")
        require("report that fallback" in flat, "fallback-reported")
    elif proof in {"frontmatter", "suffix", "root"}:
        signals = {
            "frontmatter": "Its frontmatter contains `lifecycle: permanent`.",
            "suffix": "Its filename ends in `-build-plan.md`.",
            "root": "It sits directly in `docs/plans/`, outside `todo/` and `done/`.",
        }
        require(signals[proof] in flat, f"permanent-{proof}-signal")
        require("Never auto-move a permanent plan to `done/`" in flat, "permanent-move-exemption")
        require("These signals apply to both already-committed and uncommitted candidates" in flat, "permanence-both-candidate-sets")
        require("Rename permanent plans in their existing directory and preserve the `-build-plan.md` suffix" in flat, "permanent-cleanup-location-suffix")
    elif proof == "done":
        candidate_fixture(example, "main")
        require("An acceptably named plan already in `done/` is a no-op: no move, no error, and no empty commit" in flat, "done-plan-no-op")
    elif proof == "wiring":
        require("before" in text.lower() and "clean-working-tree" in text, "clean-tree-plan-entry")
        require("When plan files are detected among uncommitted changes" not in text, "old-plan-gate-removed")
        require("If there are no changes at all" not in text, "old-commit-exit-removed")
        require("If there are no staged changes, unstaged changes, or untracked files, skip this step" not in text, "old-pr-exit-removed")
        require("Check every candidate's filename, including already-committed plans" in flat, "cleanup-all-candidates")
        require("partially complete" in flat, "partial-completion-guard")
        require("A completed-plan move is its own signed commit with `docs: move plan to done for <meaningful-description>`" in flat, "separate-move-commit")
    elif proof == "scope":
        require("resolve the caller's commit scope before renaming, staging or committing plans" in flat, "scope-before-plan-mutation")
        if skill == "commit":
            workflow = " ".join(text.split())
            require("do not rename, stage or commit plans before step 2 resolves scope" in workflow, "commit-discovery-read-only")
            require("./references/plan-handling.md#select-commit-scope" in text, "shared-scope-table-wired")
    elif proof == "post-commit":
        if skill == "commit":
            workflow = " ".join(text.split())
            require("After the last chunk, always continue to step 7, including after a plan-only commit" in workflow, "plan-only-post-commit")
    elif proof == "scope-mapping":
        scope_mappings(text, reference)
        require("./references/plan-handling.md#select-commit-scope" in text, "shared-scope-table-wired")
    elif proof == "all-plan-edits":
        require(scope_mappings(text, reference)["--all"] == "all-changes", "all-changes-scope")
        require("Under all-changes and plans-only scope, include both staged and unstaged plan edits" in flat, "all-plan-edits-included")
        require("The partial-staging guard applies only to staged-only scope" in flat, "staged-guard-scoped")
    elif proof == "staged-plan-edits":
        require(scope_mappings(text, reference)["--staged"] == "staged-only", "staged-only-scope")
        require("Under staged-only scope, exclude unstaged plan content; defer cleanup for partially staged plans" in flat, "unstaged-plan-edits-excluded")
    else:
        raise ValueError(f"Unknown proof: {proof}")


def main():
    root = Path(os.environ.get("REPO_ROOT", Path(__file__).resolve().parents[1]))
    skill, proof = sys.argv[1:]
    require(skill in {"pr", "commit"}, "known-skill")
    check(root, skill, proof)
    print(f"{skill}: {proof} contract checked")


if __name__ == "__main__":
    main()
