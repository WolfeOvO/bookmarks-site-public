#!/usr/bin/env python3
"""从站内 GitHub 只读代理抓取项目实时信息，缓存到 data/github.json。

缓存给 gen_proxy_native.py 用（星标、最近提交、最新 release 与安装包），
页面上的「实时」区块仍由 proxy_detail_live.js 在浏览器里再拉一次。

用法：
    python3 scripts/fetch_github.py               # 缓存超过 12 小时才重抓
    python3 scripts/fetch_github.py --force       # 强制重抓
    python3 scripts/fetch_github.py --max-age 0   # 同上
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path("/srv/wiki/scripts/proxy_catalog.json")
CACHE = ROOT / "data" / "github.json"
API = "https://nav.example.com/api/github"
UA = "bmk-proxy-enrich/1.0"

GH = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")


def get_json(path: str, tries: int = 3) -> object | None:
    url = f"{API}{path}"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                time.sleep(3 * (i + 1))
                continue
            return None
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None


def slim_release(rel: dict) -> dict:
    assets = []
    for a in rel.get("assets") or []:
        if not a.get("browser_download_url"):
            continue
        assets.append({
            "name": a.get("name"),
            "url": a.get("browser_download_url"),
            "size": a.get("size"),
        })
    return {
        "tag": rel.get("tag_name"),
        "name": rel.get("name"),
        "published_at": rel.get("published_at"),
        "html_url": rel.get("html_url"),
        "prerelease": rel.get("prerelease"),
        "assets": assets,
    }


def work(entry: dict) -> tuple[str, dict | None]:
    m = GH.search(entry.get("repository") or entry.get("url") or "")
    if not m:
        return entry["id"], None
    owner, repo = m.group(1), m.group(2)
    info = get_json(f"/repos/{owner}/{repo}")
    rels = get_json(f"/repos/{owner}/{repo}/releases")
    if not info:
        return entry["id"], None
    data = {
        "repo": {
            "full_name": info.get("full_name"),
            "stars": info.get("stargazers_count"),
            "pushed_at": info.get("pushed_at"),
            "archived": info.get("archived"),
            "homepage": info.get("homepage"),
            "branch": info.get("default_branch"),
            "license": (info.get("license") or {}).get("spdx_id"),
        },
        "releases": [slim_release(r) for r in (rels or []) if isinstance(r, dict)][:5],
        "checked_at": int(time.time()),
    }
    return entry["id"], data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--max-age", type=int, default=12 * 3600)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    CACHE.parent.mkdir(parents=True, exist_ok=True)
    old = {}
    if CACHE.exists():
        try:
            old = json.loads(CACHE.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
    if old and not args.force:
        newest = max((v.get("checked_at", 0) for v in old.values()), default=0)
        if time.time() - newest < args.max_age:
            print(f"[github] 缓存仍新鲜（{len(old)} 条），跳过；--force 可强制重抓")
            return 0

    entries = json.loads(DATA.read_text(encoding="utf-8"))["entries"]
    out: dict[str, dict] = {}
    ok = fail = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(work, e): e for e in entries}
        for i, fut in enumerate(as_completed(futs), 1):
            eid, data = fut.result()
            if data:
                out[eid] = data
                ok += 1
            else:
                fail += 1
                if eid in old:
                    out[eid] = old[eid]
            if i % 40 == 0:
                print(f"[github] {i}/{len(entries)} ok={ok} fail={fail}", flush=True)
    CACHE.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"[github] 已缓存 {ok} 条（失败 {fail}，保留旧值），{CACHE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
