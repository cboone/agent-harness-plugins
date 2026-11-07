# Capture actual claim artifacts immediately before the helper publishes them.
: "${CLAIM_ARTIFACT_LOG:?set the artifact log path}"

function mv() {
  find .claude -type f > "${CLAIM_ARTIFACT_LOG}" || return 1
  command mv "$@"
}

[[ "$(type -t mv)" == function ]] || exit 1
