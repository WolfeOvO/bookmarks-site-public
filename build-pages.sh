#!/usr/bin/env bash
# Explicit candidate entrypoint. Builds locally on CI; never invokes a deploy hook.
set -euo pipefail
cd "$(dirname "$0")"
bash build-cloud.sh
python scripts/build_pages_adapter.py --tree zpreview-site
