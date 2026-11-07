# Private plant phases and writable workspaces

Design only under TOOLING's gate `de902e9b`; no implementation authorized.
Recommendation: opt-in immutable phases in `checked-plant`.

## Evidence and alternatives

Baseline: **29/54** new code versions/new-code load events per run, all
subjects; trusted bundles contribute none. Wall: 32.129, 32.771 seconds. Combined
`system:security` CPU: 10.310, 11.540 seconds over 60.038, 59.994 seconds of overlapping host
intervals, including unrelated activity. Saved figures establish no causal CPU benefit.

Predicted cuts assume filled caches; loads still execute. These are models,
not measured improvements.

| Option                                              | Predicted cut                                                      | Isolation risk and proving plant                                                                                                               |
| --------------------------------------------------- | ------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| APFS `cp -c`                                        | 0/0                                                                | New file objects remain. Copy-on-write preserves private writes; plant changes clone content and mode, asserting source and sibling unchanged. |
| Clear execute bits for explicit interpreters        | 0/0                                                                | Copies/imports remain; 9 versions have execute bits. Preserve mode fingerprints; prove interpreter and required direct execution separately.   |
| Share only unpatched, byte-identical code read-only | 20/30                                                              | Path and write assumptions change. Never share writable hard links; plant a write and link swap, asserting sibling hashes and refusal.         |
| Fewer variants                                      | 18/35 if tree/codec omitted; 0/0 across a complete partitioned set | Omitting assertions loses coverage. Plant each omitted guard; require the full matrix before publishing.                                       |
| Immutable code phases, private writable state       | 29/54 conditional                                                  | Setup or checks writing code become unsupported; prove state isolation, phase carryover and restoration.                                       |

Local `cp(1)`/`clonefile(2)` document private writes and ordinary-copy fallback.
[Apple's security description](https://support.apple.com/guide/security-pdf/gatekeeper-and-runtime-protection-sec5599b66df/1/web/1)
does not promise clone scan reuse. Whether clones rescan remains unmeasured;
a matched copy/clone experiment needs approval. No per-process counters are proposed.

## Phase contract

Extend the manifest with explicit code/state declarations and a code-root argument.
Keep each variant's baseline/mutant code in separate owned cache entries keyed by
complete inputs, variant, phase, content and modes. No implicit symlinks or shared
writable inodes. Lease entries exclusively through each phase; verify before and
after. Corruption refuses reuse.

Each variant has private writable state. Baseline and patched checks share that
state, preserving baseline effects; setup still precedes each check. Restored
green selects baseline code and fresh original state, removing generated outputs.
Code-writing checks need conversion or legacy copies, without the predicted cut.
Concurrent runs never share state.

Preserve owned, verified whole helper bundles, manifest arguments and old receipts;
adopt between gates. SL-VF's preparers/item 47 retain their layout until authorized conversion.

## Acceptance before adoption

Preflight loads and unchanged baselines. Plant content/mode tampering,
directory symlink swaps, simulated key collisions and concurrent first fill;
prove unchanged reuse writes no code. Plant state contamination, baseline-effect
loss, restoration retaining output and code-write attempts. Rerun the same measured
set with raw events and combined sampler CPU, then the full local review order.

Saved output: `baseline-measurement-1/measurement.json`,
`baseline-measurement-gate-1/receipt.json` and `phase-design-predictions.json` under
mailbox evidence. Prior art: Nix verification, uv caches and pre-commit persistence
in the bundle-cache plan.
