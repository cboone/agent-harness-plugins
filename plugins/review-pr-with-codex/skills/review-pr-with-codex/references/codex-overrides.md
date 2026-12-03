# Codex override rule

Apply this rule separately to every phase and every attempt, including retries, fallbacks and work in the current session.

For each explicit `--model`, `--effort` or `--window` supported by the calling skill, apply it through the execution path's controls or report it as not applied.
Name the option and requested value. Give the setting used when known and say it is unknown otherwise.
Leave omitted settings to the selected harness. Apply overrides to the run without editing shared configuration.

For standalone Codex, pass each supplied option through the documented CLI control. Use the run's evidence, such as its startup log, for actual settings. When evidence cannot establish that an override was applied, report that it could not be confirmed. Give the setting used when known and say it is unknown otherwise.
For a subagent, use the harness's launch controls when available and fresh context when those controls require it. Include the full task. For current-session work, use the session's effective settings. Report an override as not applied when no control applied it, even if the session setting happens to match. Never infer an effective value from the request.

The session that selects the path owns the accounting and includes it in the final report. Keep the original requested values for each phase and fallback. For a delegated copy of the workflow, consume launch overrides at the launch boundary and omit those flags from the child workflow's arguments. The child runs at its launched settings, and the launcher reports what it applied. A wrapper that delegates the entire workflow forwards the caller's options and relays the workflow's accounting.
