#!/usr/bin/env bash
# Cloud-only build: no host filesystem, rsync publication, or service mutation.
set -euo pipefail
cd "$(dirname "$0")"
export SITE_URL="${SITE_URL:-https://nav.example.com/}"
export RAYON_NUM_THREADS=1 CARGO_BUILD_JOBS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p build-receipts
python -m unittest discover -s qa -p test_cloud_portability.py -v
python scripts/gen_proxy_native.py
python scripts/gen_proxy_index.py
python scripts/gen_external_sites.py
python scripts/gen_archive_nav.py
python scripts/gen_detail_nav.py
python scripts/prebuild.py
# The public source edition omits private/offline source datasets. Its home and
# about pages are maintained explicitly, not counted from unavailable snapshots.
python scripts/format_reading.py --docs-dir docs --apply
python scripts/apply_tags.py
python scripts/markdown_style.py --docs docs --apply
python scripts/check_links.py
python scripts/gen_zpreview_config.py
python -m zensical build -f mkdocs.zpreview.yml
python scripts/postbuild.py zpreview-site --no-search
python scripts/fix_formal_paths.py zpreview-site
python scripts/add_gh_mirror.py zpreview-site
python scripts/cloud_postbuild.py zpreview-site
python qa/check_sidebar_tree.py zpreview-site --out build-receipts/sidebar.json
python qa/check_navigation_build.py zpreview-site --config mkdocs.zpreview.yml --out build-receipts/navigation.json
python scripts/check_single_site.py --tree zpreview-site --out build-receipts/single-site.json
printf '%s\n' 'CLOUD_BUILD_VERIFIED'
