# Issue 828 historical plant records review

Base `c5b2e45118237ab3ce5b973c46567d52fda63828`, the merge base with
`origin/main`. [Issue #828](https://github.com/cboone/agent-harness-plugins/issues/828)
reports 47 patches that fail to apply at this base. The four archives preserve
their original payloads and compatibility results. Dated observations still
describe the paths and commands those reviews used.

## Structural review

One Nit round at `02a9a4ff`. Anti-patterns and the four cleanup angles
(reuse, simplification, efficiency and altitude) ran in parallel.

| Finding                                              | Reviewer labels         | Severity and disposition                                                                                                | Review again                |
| ---------------------------------------------------- | ----------------------- | ----------------------------------------------------------------------------------------------------------------------- | --------------------------- |
| Saved compatibility gate argv points to an archive   | important, Nit, P2, nit | Nit. The saved recipe has no current caller. Restored the captured argv and pinned its link to the historical revision. | No. Restored evidence only. |
| Dated inventories list the archive paths as runnable | suggestion, P2, nit     | Nit. Restored paths from the original observations and added links to the present archives.                             | No. Documentation only.     |
| Archive link inside the rendered receipt block       | suggestion              | Nit. Moved links below the marker so they survive a render.                                                             | No. Documentation only.     |
| Archives imply every patch is stale                  | nit                     | Nit. The issue reports a subset. The notes now say some patches no longer apply.                                        | No. Metadata only.          |

End state **ended: fixes changed no behavior**.

## Focused review

One Nit round at `2221d587`. Code, tests and comments ran in parallel.
There are no changed types, error paths or interfaces requiring separate
aspects.

| Finding                                        | Reviewer labels                   | Severity and disposition                                                                                                                 | Review again                                    |
| ---------------------------------------------- | --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| Round 2 link points to the later gate revision | suggestion, important, suggestion | Nit. Corrected the citation to `513f68bdee365cb1d633bee218b5f33537ea8e4e`. That gate declares the recorded 24 s, 42 s and 3 s deadlines. | No. The link repair changes documentation only. |

End state **ended: fixes changed no behavior**.

## Trim and validation

The read-only reviewers used `gpt-6.2-sol` with file-backed, hash-checked
prompts. The run directory contains their individual outputs.

Both trim passes completed at `ff71d576`. Shortened the four archive notes
and the direct-helper evidence link. Kept the phrase “current code” to state
where applicability changed. Kept “historical plant record” to identify
the file directly.

The inventory check failed with exit 1 when the archived verdict payload was
restored at the top level. Its diagnostics reported a runnable historical
record and an unlisted plant manifest. Restoring the wrapper returned exit 0.
The final plant receipt repeats this same variant at the delivered tree.

No plugin source, catalog entry or generated mirror is in the change.
