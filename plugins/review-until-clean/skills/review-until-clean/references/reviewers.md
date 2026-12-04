<!-- `/simplify` is Claude Code's built-in command, named here as an example reviewer, not a plugin in this marketplace. -->
<!-- `/pr-review-toolkit:review-pr` is an external plugin, named here as an example reviewer. -->
<!-- validate-plugins: ignore /simplify /pr-review-toolkit:review-pr -->

# Reviewers

How the loop runs a reviewer it knows nothing about, how it tells a finished review from one that did not finish, and how it turns what came back into findings.

Delegated skills keep their own launch and completion contracts. The loop provides a bundled launch path for direct Codex and a pass-through path for other shell commands.

## What a reviewer is

`--reviewer` accepts a skill, command or shell command. Bare `codex` selects the [direct Codex path](#direct-codex). The remaining values use these rules:

| Kind          | Examples                                                              | How it runs                            |
| ------------- | --------------------------------------------------------------------- | -------------------------------------- |
| Skill/command | `/pr-review-toolkit:review-pr`, `/review-pr-with-codex --effort high` | In this session, as a skill or command |
| Shell command | `coderabbit review --agent --fresh`                                   | As a process, from the repository root |

Classify by the first word. When it names a skill or command available in this session, such as `/simplify` or `/pr-review-toolkit:review-pr`, the value is a skill or command. Anything else is a shell command, including one given by absolute path, such as `/opt/homebrew/bin/coderabbit review --agent --fresh`. A leading `/` alone does not decide it. The reviewer's own options go inside the value, and the loop passes them through untouched. One run uses one reviewer. Combining reviewers means running the loop once for each.

**Not a reviewer:** anything that needs a confirmation or a billing approval an agent cannot give. `/code-review ultra`, Claude Code's built-in cloud review, is one: its launch needs an interactive confirmation, and an agent cannot start it. Do not use it, and do not suggest it as a substitute when the requested reviewer is unavailable.

### Availability

Check before the first round, by kind:

- **Skill or command:** it appears in this session's list of available skills or commands. A name that does not resolve is a missing reviewer, not an empty review.
- **Shell command:** `command -v` succeeds on its first word after any leading `NAME=value` assignments, so `LC_ALL=C coderabbit review --agent --fresh` checks `coderabbit`. When the value is too involved to read that way, skip the check and let the run decide: an exit status of 127, the shell's "command not found", is reported as a missing reviewer rather than as a failed review.

A reviewer that is installed but not authenticated usually fails only when it runs. That is a failed round like any other: report that the reviewer is unauthenticated, rather than that it found nothing, and do not attempt to authenticate it.

Do not switch reviewers to rescue a run. The reviewer is chosen in step 2 and recorded in the ledger; changing it mid-run changes what every later round is comparable to. Report the failure and name `--reviewer` as the way to rerun with another.

## The contract

A round's review is acceptable only if both hold:

1. **A finished review is distinguishable from one that did not finish**, by every signal its kind offers. See [Completion signals](#completion-signals).
1. **Its findings end up in the schema `review-scope --schema` prints**, because the reviewer emitted them that way or because you transcribed its reply into it.

They are separate on purpose. Transcription is allowed. Letting the transcription decide whether the review happened is not: a crashed reviewer and a clean reviewer both transcribe to `"findings": []`, so only the raw reply and the process status can tell them apart.

### Completion signals

| Kind          | A finished review                                                                                                   | A failed round                                                                                               |
| ------------- | ------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Shell command | Exit status 0 **and** output, as defined below                                                                      | A non-zero exit, a timeout, no output even with stderr, output that is only an error, output that is cut off |
| Skill/command | A report that says the review completed, whether with findings or with none, recorded verbatim before transcription | No report, a report that is only an error, a report that ends partway, a report that says it could not run   |

Every signal, not any one. A process that exits 0 having printed nothing passes an exit-status check on its own, and that is exactly the case this loop must not read as clean.

**A shell reviewer's output is its stdout, and only when stdout holds at least one non-whitespace character.** Every rule in this skill that asks whether a reviewer printed anything means this, and nothing else. Stderr does not count, because many CLIs write progress lines there, so a run that exits 0 with only stderr has reported nothing. Whitespace does not count either: a stdout of a newline or a few spaces carries no review, and it transcribes to no findings exactly as a crash does.

A reviewer that emits structured output, such as JSON, adds a signal: the output must parse. Output that was supposed to be structured and does not parse is a failed round. Do not repair it by hand, and do not fall back to reading it as prose; the reviewer did not do what it does, and its content is unknown.

A reviewer that echoes what it reviewed adds another: the echoed value must match the round. Most reviewers do not, and that is not a hole. The snapshot binding is enforced by step 8 recomputing it, not by the reviewer repeating it.

## Running a reviewer

### Skill or command

Invoke it in this session exactly as given, with nothing added to its arguments. Run it over the repository as it is; do not narrow its scope, and do not tell it which findings to look for.

A skill or command runs with this session's own tools, so nothing structural stops it writing. That is allowed: see [Report rounds and edit rounds](#report-rounds-and-edit-rounds). What is not allowed is a reviewer pushing, posting to a pull request, or rewriting history. Do not run a reviewer with an option that does any of those. If its report shows it did, or a check in [Pushes, fetches and rewritten history](#pushes-fetches-and-rewritten-history) catches it, stop the run as `failed`. Those checks apply to both kinds of reviewer, and they catch the common cases only.

### Direct Codex

For `--reviewer codex`, resolve `scripts/run-codex-review` from this skill's installed plugin directory. Pass the `direct` profile, which the runner maps to the `read-only` sandbox. Leave the model, effort and context window arguments empty and let Codex resolve its settings. Follow the [Codex override rule](./codex-overrides.md) when recording the round's effective settings from its diagnostics.

1. Capture the round using the original base, pinned to its full commit SHA. Require committed coverage, a nonempty literal membership containing only committed paths, and normalized and raw trees that match the HEAD tree. If the runner cannot reproduce the scope, obtain caller authorization for a committed checkpoint and recapture, or report that the selected direct reviewer could not cover the round. Use a different reviewer only when the caller selects it, in a separate run.
1. From the source worktree, run:

   ```bash
   "${runner}" --prepare
   ```

   Continue only on exit 0 with a single physical absolute directory in stdout. Use that directory as the literal value of `tmp` in later commands. Record its identity with `input_id="$("${runner}" --artifact identity "${tmp}" '')"` and require exit 0 before writing.

1. Write the external `prompt.md` with the harness's file-edit tool. Include the full HEAD, base and literal membership and request a complete prose report on the range from the runner's current checkout, with locations for findings. Hash the finished prompt with `shasum -a 256` and use the first field as `prompt_sha`. Write the scope through `"${runner}" --artifact write "${tmp}" "${input_id}" scope.json`, requiring zero exits from the producer and writer. The scope includes the full `base`, literal `paths` from round membership and `pr_body: false`.
1. Run the following from the source worktree. Record the status and keep runner diagnostics and Codex stderr and JSONL with the round.

```bash
args=(direct "${head}" "${tmp}/prompt.md" "${prompt_sha}" "${tmp}/scope.json"
  '' '' '' "${tmp}/capture")
"${runner}" "${args[@]}" > "${tmp}/receipt.out" &&
  receipt="$(cat "${tmp}/receipt.out")" &&
  [[ "${receipt}" == "${tmp}/capture/receipt.json" ]] &&
  "${runner}" --verify "${args[@]}"
```

Proceed only on exit 0. Verification checks the profile, HEAD and prompt, scope and reply digests. Recapture the original scope and reject drift under the loop's validity rules. Then use `capture/reply` as the verbatim reply for `check-completion` in text mode, raw recording and transcription. Runner stdout is the receipt path. A failed launch or receipt check is a failed round. Remove the prepared directory after retaining the required round records.

### Shell command

Run it from the repository root as a script file under `bash -e -o pipefail`, with stdin closed and both output streams captured to files **outside the working tree**. Do it in two tool calls, so the reviewer's value never passes through a shell:

1. Make the capture directory, and note the path it prints:

   ```bash
   tmp="$(mktemp -d "${TMPDIR:-/tmp}/review-until-clean.XXXXXX")"
   printf 'reviewer_tmp=%s\n' "${tmp}"
   ```

2. Write the `--reviewer` value, exactly as given, to `<reviewer_tmp>/reviewer.sh` with the harness's file-writing tool, and then run only these fixed lines, with the printed path in place of `<reviewer_tmp>`:

   ```bash
   tmp='<reviewer_tmp>'
   if bash -e -o pipefail "${tmp}/reviewer.sh" < /dev/null > "${tmp}/stdout" 2> "${tmp}/stderr"; then
     reviewer_status=0
   else
     reviewer_status=$?
   fi
   printf 'reviewer_status=%s\n' "${reviewer_status}"
   ```

Each part is there for a reason:

- **The value written to a script file by a file-writing tool.** The value usually contains quotes of its own, such as `jq -s '…'`, so it cannot go inside single quotes: its first `'` would end the string, and the rest would run in the caller's shell, outside every redirect. A heredoc fixes the quoting but needs a delimiter, and a value that holds that delimiter as a line of its own would end the heredoc early and run the remainder in the caller's shell. A file-writing tool takes the value as data, so there is no quoting rule and no delimiter to collide with, and the shell only ever runs the fixed lines above. The capture directory is made in a separate call because the file cannot be written before its path exists.
- **One script, with `pipefail`.** The value may be a pipeline, such as `tool --json | jq -s '…'`. Written out bare, the redirects attach only to its last command: the first one keeps the harness's stdin, its stderr escapes the capture, and the status is the last command's. A reviewer that exits non-zero having printed a finding then comes back as status 0 with `jq`'s empty result, which is a failed review recorded as a clean one. Running the whole value as one script puts every command under the redirects, and `pipefail` makes a failure in any stage the script's status.
- **`-e`.** `pipefail` covers one pipeline at a time, so in `tool | cat; echo done` a later command that succeeds would still set the status to 0. `-e` ends the script at the first command that fails, so that failure is the script's status. It has exceptions, such as a command tested by `if` or joined by `&&` or `||`, so a reviewer value should be the reviewer command itself, optionally piped into its output processing, and not a script that wraps it in further logic.
- **A reviewer that exits 1 to report findings.** Many CLIs, linters among them, exit 0 when clean, 1 when they found something, and higher on error, and the loop reads every non-zero exit as a failed round. Declare the findings code inside the value, as in `ruff check . || test $? -eq 1`: the `||` keeps `-e` from ending the script on the 1, and `test` passes only that code, so a real error still fails the round.
- **The `if` around it.** It records the status even when the caller runs under `set -e`, which would otherwise end the caller before the diagnostics were captured.
- **`reviewer_status`, not `status`.** The surrounding lines run in the caller's shell, which is often zsh, and zsh reserves `status` as a read-only alias for `$?`. Assigning it fails with `read-only variable: status` whatever the reviewer returned, so the exit status is lost.
- **The directory first, the status last.** An agent's shell does not keep variables from one tool call to the next, and the run itself prints nothing, since both streams go to files. The first call names the directory before the reviewer starts, so its output can still be found if the run is cut off; the last line of the second call gives the status. Read both from the output, and record the status before anything else runs; never run the reviewer again to recover them, since that is a silent retry and repeats an editing reviewer's edits.
- **A timeout to match the reviewer.** A full review can take many minutes, longer than an agent shell tool's default timeout, which is two minutes in Claude Code. Give the call the longest timeout the tool allows, or run it in the background and wait for it to finish. A call cut off by the tool's timeout is a failed round: record what the directory holds and stop, rather than running the reviewer again.
- **`< /dev/null`.** Many CLIs read stdin when it is not a terminal. An agent harness's stdin is a pipe that never reaches end of file, so without the redirect such a CLI waits forever and the round produces nothing at all.
- **Files outside the working tree.** The snapshot covers every non-ignored path in the tree, so an output file written into the repository is itself a change. It would move the snapshot, turn every round into an edit round, and hand the next round the reviewer's own output as new code. `./ledger.md` gives the same rule for the ledger. A `TMPDIR` that points inside the working tree would defeat this, so `review-scope` refuses one: step 1 fails with `TMPDIR must point outside the working tree` before any reviewer runs, and the capture directory, made under the same `TMPDIR`, is never created inside the repository.
- **The exit status, kept.** It is one of the two completion signals, so record it, from the printed line, before anything else runs.

Remove the temporary directory when the round ends, including when it fails, and only after both streams are in the ledger in full, or saved beside it as [Recording the raw reply](#recording-the-raw-reply) allows.

## Pushes, fetches and rewritten history

The loop trusts the reviewer not to push, fetch, post through an API or rewrite history. Report an observed prohibited action as `failed`. Ref inventories cannot establish who acted and are not a validity check. Follow [Review scope validity](./scope-validity.md).

When HEAD moved, check `git merge-base --is-ancestor <step 1 head> <new head>`. A nonzero result fails the workflow; record the status and retain diagnostics. Posting through an API leaves no local trace, so the reviewer's report remains part of the evidence.

## Report rounds and edit rounds

A reviewer either **reports** findings or **edits** the code itself, as `/simplify` and fix modes do. The loop does not ask which; it observes it.

Classify the before and immediately-after captures under [Review scope validity](./scope-validity.md). Record an edit round's paths and any accompanying findings, but do not queue those findings for the fixer because their line anchors may describe earlier content.

Before listing or diffing reviewed paths, source the bundled `review-git.bash` beside the resolved helper. Use `review_git` for path listings and `review_diff` for diffs; both use the shared call-local policy even when no submodule remains.

The changed paths are the union of normalized-tree and raw-tree comparisons from the two scope reads. Run the normalized comparison first, then the raw comparison when both captures have it and its input pair differs: `review_git diff-tree "${REVIEW_DIFF_OPTIONS[@]}" -r -z --name-only <raw_tree before> <raw_tree after>` lists this repository's paths whose raw content changed, added or deleted. Repeat both comparisons inside each initialized submodule, recursively, and prefix internal paths back to the parent. Union the resulting paths so normalized filter-output changes remain visible even when raw bytes hold. When either side lacks `raw_tree`, compare both normalized trees and disclose that older captures cannot recover uncaptured raw bytes. A parent tree contains only gitlinks, so it cannot report internal edits. Also report submodule paths whose initialization state changed; if the required child objects are unavailable, report incomplete edit measurement rather than an empty path list. Do not derive paths from the bucket lists. Staging, unstaging or `git add -N` can move a path between lists without changing a byte, so a path that only left a list is not an edit. Record a `HEAD` or merge-base change separately, as above. List the paths in the ledger; do not summarize them as "the reviewer made changes".

Under `--report-only`, an edit round is reported with its changed paths, and nothing is reverted. Reverting would be the loop editing code under `--report-only`, and a guess about which edits were the reviewer's.

## Coverage

The reviewer decides what it reads. The loop cannot make it read all four buckets, so it prepares the scope before the round and verifies coverage after it.

### Before the round: untracked files

Many reviewers read only `git diff`, and an untracked file is in no diff, though untracked files are usually the newest and least reviewed code in the scope. When the scope has untracked files, ask once per run whether to make them visible with `git add -N`, which records an intent to add without staging content. Use the structured-question capability where the harness has one, and a numbered list with a wait for the reply where it does not. Record only the paths this run adds, and never reset an entry that was in the index before. When no one can answer, as in a non-interactive run, do not touch the index: record the untracked bucket as not covered and go on.

Apply [Review scope validity](./scope-validity.md) after coverage preparation. For a prefixed submodule path, create and restore the entry in the corresponding child index with `git -C <submodule>`, using the path relative to that child. Track each repository's entries separately. Files already tracked inside an untracked retained or embedded checkout do not become visible in the parent diff by adding child intent-to-add entries. Have the reviewer read those captured paths directly or report partial coverage; never replace a staged parent gitlink deletion to make them appear. Prepare before the round's snapshot is captured, then run `review-scope` again and take its snapshot and buckets as the round's, so the preparation is not mistaken for the reviewer's edit. Keep the entries through the validity check and any confirming round, and prepare newly untracked paths before a later round the same way.

Restore the index once, after the final validity check, and also when the run fails or is cancelled. Reset only this run's entries, and before resetting a path check that its entry is still the intent-to-add one this run created and that no other session staged content for it since. Leave an entry that changed alone, and report the cleanup as incomplete. The ledger names the snapshot that was reviewed; the restoration is a later index change, reported separately.

Declining is a valid choice; the untracked bucket is then recorded as not covered, unless the reviewer's report shows it read those files anyway.

### After the round: what the reviewer says it read

Compare what the reviewer reports it reviewed against the four buckets from step 1, and record the round's coverage as one of:

| Coverage     | When                                                                                                |
| ------------ | --------------------------------------------------------------------------------------------------- |
| `full`       | The report names its range or files, and they include every non-empty bucket                        |
| `partial`    | The report shows a bucket was left out, such as a range that starts after the base. Name the bucket |
| `unverified` | The report does not say what it read                                                                |

Judge from what the reviewer reported, not from what it is documented to do. A reviewer's default range is often the branch's upstream rather than its merge base, and on a pushed branch that leaves every committed change out while the run still looks complete.

A clean round with `partial` coverage reports `clean at <threshold>, partial scope`, and one with `unverified` coverage reports `clean at <threshold>, coverage unverified`. Every clean result names the selected threshold, even with full coverage.

Do not split a round to reach full coverage. Running the reviewer once over one bucket, fixing, and then running it over another means no round ever saw the whole scope, and the eventual clean result is not what it claims. Reporting partial or unverified coverage is always allowed.

## An untracked symlink is not an untracked file

`git ls-files --others --exclude-standard` lists an untracked symlink exactly like an untracked regular file. A reviewer told to read that path reads the target instead of the link, and the target is chosen by whoever created the link. A link to `~/.ssh/id_ed25519` or to another checkout puts that content into the reviewer's context, from where it reaches the findings, the ledger, and any commit made from them.

Find links from the canonical captured membership through the bundled helper, not by rediscovering parent untracked files. Set `scope_file` to that round's captured JSON and `review_scope_bin` to the resolved bundled executable. Run from the captured repository root. The helper uses rooted filesystem operands, checks ancestor replacements and returns link text without following targets:

```bash
links_file="$(mktemp "${TMPDIR:-/tmp}/review-links.XXXXXX")" || exit
if ! "${review_scope_bin}" --symlinks "${scope_file}" > "${links_file}"; then
  rm "${links_file}"
  exit 1
fi
jq -c '.links[]' "${links_file}"
link_status=$?
rm "${links_file}"
if [[ "${link_status}" -ne 0 ]]; then exit "${link_status}"; fi
```

Then:

- **A symlink is in scope only as its link text.** A wrong or dangling target is reviewable, and that is all there is to review in a link. `git add -N` satisfies this on its own: git diffs a symlink as its target string, so the link text reaches the review and the target's contents do not.
- **Never hand a reviewer a symlink as a file to open**, and never resolve the target and pass that path either; the resolved path is the same content by another name. A reply that quotes a symlink's target contents is redacted before any of it is saved, in the raw reply and in every finding alike; see [Recording the raw reply](#recording-the-raw-reply).
- **A symlink is in the scope, and its target is not.** A round whose untracked bucket holds symlinks is still full coverage. The snapshot agrees: git records a symlink as its target string.

**The loop does not sandbox reviewers, and this rule does not make it one.** A skill or command runs with this session's own tools, and a shell command runs from the repository root as the user, so either can open any file the user can, an untracked symlink's target included. The rule limits what the loop itself hands a reviewer and what reaches the ledger. It does not stop a reviewer that follows a link, or reads any other file, on its own. Choose a reviewer on the understanding that it can read what you can, as with any tool you run.

The rule does not depend on where the target points. A target inside the repository is already in the scope on its own merits, so following the link would only show the reviewer the same bytes twice.

## Recording the raw reply

**Record the reviewer's reply verbatim in the round's ledger section before extracting a single finding.** For a shell command, that is its exit status, its stdout and its stderr, each in full and each in its own fence, since the decisive error is often the last line a CLI prints; for a skill or command, the report it produced. A round with no recorded raw reply is `failed`, whatever you believe you saw.

**One exception to verbatim: redact a symlink target's contents first.** If the reply, or either output stream, quotes the contents of a file an untracked symlink points to, replace that text with `[redacted: contents of the target of <symlink path>]` before anything is written, to the ledger or beside it, and say in the round's section that a redaction was made. The rule above keeps those contents out of the review; a verbatim record would put them back into the ledger and every commit made from it. Redact only that text, and record the rest exactly as it came back. Capturing it first is what keeps "the reviewer said nothing" and "the reviewer found nothing" different states.

**Record it inside a fenced code block**, never as loose prose. The ledger is handed to `address-review`, which reads unchecked list items and headings as actionable work, so a reply pasted raw can put the reviewer's own sentences into the fixer's queue.

**Size the fence to the reply.** A review of code routinely contains code blocks, so a fixed three-backtick fence can be closed early by the reply's own. Count the longest run of consecutive backticks anywhere in the reply and open with at least one more than that, never fewer than three. CommonMark closes a fence only on a run at least as long as the one that opened it, so a fence longer than anything inside it cannot be closed from within. For a reply whose longest run is a three-backtick code block, the ledger's fence takes four:

`````markdown
Reviewer reply, verbatim:

````text
F1 src/session.ts:142: token refresh races with logout.

```ts
await refresh(token);
```
````
`````

A very long reply or stderr may be stored in full beside the ledger, outside the working tree, with its file name and its first and last lines in the ledger instead. The same fence rule applies to the excerpt. Such a file travels with the ledger: step 11 moves it too, and the ledger names it by a path relative to itself.

## Transcribing findings

Turn each finding in the reply into one entry of the `review-scope --schema` shape: `file`, `line`, `severity`, `title`, `detail`, `evidence`. Transcribe what the reviewer said; do not add findings it did not raise, and do not drop ones you disagree with. Disagreement is a decline, recorded with a reason under step 7.

A finding with no location, such as a remark about the design as a whole, is recorded in the round with a `file` of the most relevant path in scope when the reply names one, and otherwise as a note in the round's section rather than an unchecked item.

### Severity

The loop uses three levels, ordered Critical > Important > Nit. Map the reviewer's labels into them, whatever words it uses:

| Reviewer label                                                               | Mapped to |
| ---------------------------------------------------------------------------- | --------- |
| Critical, blocker, P0                                                        | Critical  |
| High, major, important, error, P1, "must fix"                                | Important |
| Medium, minor, low, nit, suggestion, style, info, P2 and below, pre-existing | Nit       |
| No label                                                                     | Important |

**Map unlabelled findings to Important**, so ungraded findings block at the default threshold. Under `--severity critical`, leave them open without blocking or queueing them for fixes.

Map other labels by meaning and keep the original label in `detail`. Use Critical only for an equivalent highest blocking severity; never promote unlabelled findings or ordinary Important labels to Critical.

Pre-existing findings map to Nit rather than being dropped. They are real, and they are not what this branch is answerable for.
