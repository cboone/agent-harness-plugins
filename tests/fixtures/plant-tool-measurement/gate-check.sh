#!/usr/bin/env bash
set -euo pipefail

exec uv run --no-project python tests/fixtures/plant-tool-measurement/probe.py
