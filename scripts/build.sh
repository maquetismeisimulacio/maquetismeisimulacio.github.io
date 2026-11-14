#!/usr/bin/env bash
# Genera el lloc estàtic a ./public
set -euo pipefail
cd "$(dirname "$0")/.."
exec hugo --minify "$@"
