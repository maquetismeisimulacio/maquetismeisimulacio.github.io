#!/usr/bin/env bash
# Arrenca el servidor local de desenvolupament: http://localhost:1313
# El CMS estarà disponible a http://localhost:1313/admin/
set -euo pipefail
cd "$(dirname "$0")/.."
exec hugo server --buildDrafts --bind 0.0.0.0 "$@"
