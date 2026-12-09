#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

# Publish only the artifacts that passed the release check in this run.
candidate=$(mktemp -d)
trap 'rm -rf -- "$candidate"' EXIT
python3 tools/check_release.py --outdir "$candidate"
mkdir -p dist
cp "$candidate"/*.whl "$candidate"/*.tar.gz dist/
if [[ -f .env ]]; then
    source .env
fi
export TWINE_USERNAME=__token__
export TWINE_PASSWORD="${TWINE_PASSWORD:-${PYPI_TOKEN:?PyPI token required}}"
python3 -m twine upload "$candidate"/*.whl "$candidate"/*.tar.gz
