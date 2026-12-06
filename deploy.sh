#!/usr/bin/env bash
# 储物间：Zensical 正式根单站发布。只在已验收切换后安装此文件。
set -euo pipefail
SRC=/srv/bookmarks/mkdocs
DST=/srv/site/nav
URL=https://nav.example.com
python3 "$SRC/scripts/build_host_guard.py"
export PATH="$SRC/.venv/bin:$PATH"
export SITE_URL="$URL/"
export RAYON_NUM_THREADS=1 CARGO_BUILD_JOBS=1
# 锁序：host heavy -> project。上游协调器需在取得工程锁前持 host 锁。
if [ "${SITE_HEAVY_LOCK_HELD:-0}" != "1" ]; then
  exec 8>/srv/build-coordinator/heavy.lock
  flock -w 1800 8 || exit 75
  export SITE_HEAVY_LOCK_HELD=1
fi
if [ "${BOOKMARKS_BUILD_LOCK_HELD:-0}" != "1" ]; then
  exec 9>"$SRC/.build.lock"
  flock -w 1800 9 || exit 75
  export BOOKMARKS_BUILD_LOCK_HELD=1
fi
cd "$SRC"
# 只许正式 Zensical 路径；旧环境变量不能把公开站恢复为 MkDocs。
[ "${BUILDER:-zensical}" = zensical ] || { printf '%s\n' '已退役的公开构建器不可发布'; exit 78; }
.venv/bin/python -c 'from importlib.metadata import version; from packaging.version import Version; assert Version(version("zensical")) >= Version("0.1.0")'
rsync -a --include='*/' --include='*.webp' --include='*.svg' --exclude='*' \
 /srv/wiki/docs/public/proxy-icons-v2/ docs/assets/proxy-icons-v2/
python3 scripts/gen_proxy_native.py
python3 scripts/gen_proxy_index.py
python3 scripts/gen_external_sites.py
python3 scripts/gen_archive_nav.py
python3 scripts/gen_detail_nav.py
python3 scripts/prebuild.py
python3 scripts/sync_editorial.py --docs-dir docs --apply
python3 scripts/format_reading.py --docs-dir docs --apply
python3 scripts/apply_tags.py
python3 scripts/markdown_style.py --docs docs --apply
python3 scripts/check_links.py
python3 scripts/gen_zpreview_config.py
# 此产物是唯一发布树，名称沿用仅为兼容，不再表示公开预览。
.venv/bin/zensical build -f mkdocs.zpreview.yml
python3 scripts/postbuild.py zpreview-site --no-search
python3 scripts/fix_formal_paths.py zpreview-site
python3 scripts/add_gh_mirror.py zpreview-site
python3 /srv/operations/fleet-lang-standard-20261109/migrate_trees.py --tree zpreview-site --receipt /srv/bookmarks/upstream/language-formal.json
printf 'User-agent: *\nAllow: /\nSitemap: https://nav.example.com/sitemap.xml\n' > zpreview-site/robots.txt
.venv/bin/python -B qa/check_sidebar_tree.py zpreview-site --out /srv/bookmarks/upstream/sidebar-formal.json
.venv/bin/python -B qa/check_navigation_build.py zpreview-site --config mkdocs.zpreview.yml --out /srv/bookmarks/upstream/navigation-formal.json
python3 scripts/check_single_site.py --tree zpreview-site
# retire guard 检查源站两旧前缀已404；禁止未切换的旧环境使用此脚本。
if [ "${BOOKMARKS_BUILD_ONLY:-0}" = 1 ]; then
  printf '%s\n' 'CANDIDATE_BUILD_OK'
  exit 0
fi
python3 scripts/check_single_site.py --retired-origin
rsync -a --delete zpreview-site/ "$DST"/
python3 scripts/check_single_site.py --public --tree zpreview-site
printf '%s\n' 'SINGLE_SITE_VERIFIED' 'DEPLOY_OK'
