#!/usr/bin/env python3
"""Safe promotion primitives and coordinator for externally sourced pages.

Only validated staging files may replace live sources; absent pages are retained.
Network collectors are separate CLIs so a failed upstream cannot erase good data.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
from markdown_style import normalize_page, title_text


def semantic_content(text: str) -> str:
    """Ignore build-added tags and verification dates, not substantive text."""
    if text.startswith('---\n'):
        end = text.find('\n---', 4)
        if end >= 0:
            front = text[4:end]
            front = re.sub(r'^tags:\s*\n(?:[ \t]+[^\n]*\n?)*', '', front, flags=re.M)
            front = re.sub(r'^(?:crawled_at|checked_at|updated_at):[^\n]*\n?', '', front, flags=re.M)
            text = front.strip() + '\n' + text[end+4:]
    text = re.sub(r'((?:抓取|导入|整理|核查|更新)于\s*)\d{4}-\d{2}-\d{2}', r'\1<date>', text)
    def source_time(match):
        body = re.sub(r'(<time\b[^>]*datetime=[\"\'])\d{4}-\d{2}-\d{2}([\"\'][^>]*>)\d{4}-\d{2}-\d{2}(</time>)', r'\1<date>\2<date>\3', match.group(2))
        return match.group(1) + body + match.group(3)
    text = re.sub(r'(<div\b[^>]*class=[\"\'][^\"\']*\bbmk-source\b[^\"\']*[\"\'][^>]*>)(.*?)(</div>)', source_time, text, flags=re.S)
    return text.strip() + '\n'


def plan_promotion(stage: Path, docs: Path, prefixes: list[str]) -> list[dict]:
    """Return a non-deleting, allow-listed content delta with exact digests."""
    import importlib.util
    formatting = Path(__file__).with_name('format_reading.py')
    spec = importlib.util.spec_from_file_location('upstream_reading_format', formatting)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    changes = []
    for source in sorted(stage.rglob('*.md')):
        rel = source.relative_to(stage).as_posix()
        if source.is_symlink() or not any((rel.startswith(p) if p.endswith('/') else rel == p) for p in prefixes):
            raise ValueError(f'Out-of-scope staged source: {rel}')
        target = docs / rel
        content = source.read_text('utf-8')
        sourced_heading = (bool(re.search(r'^source_url:\s+https?://\S+', content, re.M)) and
                           bool(re.search(r'^title:\s+\S', content, re.M)) and
                           bool(re.search(r'^#{2,6}\s+\S', content, re.M)))
        if not title_text(content) and not sourced_heading:
            raise ValueError(f'Staged source has no title: {rel}')
        if target.exists():
            old = target.read_text('utf-8')
            if semantic_content(normalize_page(module.format_page(old, rel), rel)) == semantic_content(normalize_page(module.format_page(content, rel), rel)):
                continue
            old_links = len(re.findall(r'\]\(<?https?://', old))
            new_links = len(re.findall(r'\]\(<?https?://', content))
            if (len(old) > 4000 and len(content) < len(old) * .35) or (old_links >= 30 and new_links < old_links * .5):
                raise ValueError(f'Suspicious content loss requires review: {rel}')
        changes.append({'path': rel, 'new': not target.exists(),
                        'previous_sha256': hashlib.sha256(target.read_bytes()).hexdigest() if target.exists() else None,
                        'sha256': hashlib.sha256(content.encode()).hexdigest(),
                        'bytes': len(content.encode())})
    return changes


def promote(changes: list[dict], stage: Path, docs: Path) -> None:
    """Validate the entire transaction before atomic per-file writes."""
    import os
    for change in changes:
        rel = change['path']
        if Path(rel).is_absolute() or '..' in Path(rel).parts:
            raise ValueError(f'Invalid promotion path: {rel}')
        target, source = docs / rel, stage / rel
        before = hashlib.sha256(target.read_bytes()).hexdigest() if target.exists() else None
        if before != change['previous_sha256']:
            raise RuntimeError(f'Live file changed during refresh: {rel}')
        if hashlib.sha256(source.read_bytes()).hexdigest() != change['sha256']:
            raise RuntimeError(f'Staged file changed during refresh: {rel}')
    for change in changes:
        target = docs / change['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        pending = target.with_name('.' + target.name + '.upstream-pending')
        pending.write_bytes((stage / change['path']).read_bytes())
        os.replace(pending, target)


def result_status(changes: list[dict], errors: list, published: bool) -> str:
    if errors:
        return 'partial' if published else 'blocked'
    if changes:
        return 'published' if published else 'staged'
    return 'unchanged'


def copy_outputs(output: Path, target: Path, filenames: list[str]) -> None:
    import shutil
    for rel in filenames:
        p = Path(rel)
        if p.is_absolute() or '..' in p.parts or p.suffix != '.md':
            raise ValueError(f'Invalid output selection: {rel}')
        source = output / p
        if source.is_symlink() or not source.is_file():
            raise ValueError(f'Invalid source file: {rel}')
        dest = target / p
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)


def pending_changes(ledger: Path, changes: list[dict]) -> list[dict]:
    import json
    prior = json.loads(ledger.read_text()) if ledger.exists() else []
    merged = {entry['path']: entry for entry in prior}
    merged.update({entry['path']: entry for entry in changes})
    return [merged[path] for path in sorted(merged)]


def article_text(raw: bytes | str) -> str | None:
    from bs4 import BeautifulSoup
    text = raw.decode('utf-8') if isinstance(raw, bytes) else raw
    article = BeautifulSoup(text, 'html.parser').select_one('article.md-content__inner')
    return re.sub(r'\s+', ' ', article.get_text(' ', strip=True)) if article else None


def published_targets() -> list[tuple[str, str]]:
    """Only the formal Zensical publication is public after single-site cutover."""
    return [('', 'zpreview-site')]


def published_path(relative: str) -> str:
    source = Path(relative)
    if source.name == 'index.md':
        return '' if source.parent == Path('.') else source.parent.as_posix()+'/'
    return source.with_suffix('').as_posix()+'/'


def selected_archive_sites(source: dict) -> list[str]:
    import json
    policy = json.loads((Path(__file__).resolve().parents[1]/'data/external-sites.json').read_text())
    sites = policy['sites']
    enabled = [name for name, row in sites.items() if row['mode'] == 'mirror']
    requested = source.get('requested_sites', enabled)
    unknown = set(requested) - set(sites)
    if unknown:
        raise ValueError(f'Unknown archive source selection: {sorted(unknown)}')
    disabled = set(requested) - set(enabled)
    if disabled:
        raise ValueError(f'Archive disabled for link-only sources: {sorted(disabled)}')
    return list(dict.fromkeys(requested))


def main() -> int:
    import argparse
    from datetime import datetime
    import fcntl
    import json
    import os
    import shutil
    import subprocess
    import sys
    import time
    from zoneinfo import ZoneInfo

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='promote validated changes and publish the formal Zensical site')
    parser.add_argument('--components', default='imported,extra', help='comma-separated collectors; archive is disabled for link-only sources')
    parser.add_argument('--archive-report', type=Path, help='reuse a validated staged fetch report')
    parser.add_argument('--imported-report', type=Path, help='reuse a validated staged fetch report')
    parser.add_argument('--extra-report', type=Path, help='reuse a staged observation report')
    parser.add_argument('--work-dir', type=Path)
    parser.add_argument('--cloud', action='store_true', help='use repository-local state on GitHub Actions')
    parser.add_argument('--source-only', action='store_true', help='promote validated sources without building or publishing')
    args = parser.parse_args()
    if args.cloud:
        if not args.source_only or os.environ.get('GITHUB_ACTIONS') != 'true':
            parser.error('--cloud requires --source-only on GitHub Actions')
    else:
        from build_host_guard import require_build_host
        require_build_host()
    root = Path(__file__).resolve().parents[1]
    state = root/'.cloud-state' if args.cloud else Path('/srv/bookmarks/upstream')
    state.mkdir(parents=True, exist_ok=True)
    now = lambda: datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(timespec='seconds')
    started = now()
    run = args.work_dir or state / 'runs' / datetime.now().strftime('%Y%m%d-%H%M%S')
    run.mkdir(parents=True, exist_ok=True)
    report = {'started_at': started, 'status': 'running', 'run_dir': str(run), 'apply': args.apply,
              'errors': [], 'sources': {}, 'changes': [], 'review_required': [], 'published': False}
    report_path = run / 'report.json'
    def save() -> None:
        payload = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
        report_path.write_text(payload)
        pending = state/'latest.pending'
        pending.write_text(payload)
        pending.replace(state/'latest.json')
    def command(argv, label, timeout=3600, env=None):
        log_path = run/(label+'.log')
        print(f'[{now()}] {label}', flush=True)
        with log_path.open('w') as log:
            result = subprocess.run(argv, cwd=root, stdout=log, stderr=subprocess.STDOUT,
                                    timeout=timeout, env=env)
        return result.returncode
    if not args.cloud and os.environ.get('SITE_HEAVY_LOCK_HELD') != '1':
        heavy = Path('/srv/build-coordinator/heavy.lock').open('a')
        fcntl.flock(heavy, fcntl.LOCK_EX)
    lock = (root/'.build.lock').open('a')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('已有储物间写入/构建，延后到下一轮。')
        return 0
    save()
    candidate = run/'candidate'
    docs = root/'docs'
    py = sys.executable if args.cloud else '/srv/site-archive/venv/bin/python'
    components = [c.strip() for c in args.components.split(',') if c.strip()]
    try:
        unknown = set(components)-{'archive', 'imported', 'extra'}
        if unknown:
            raise ValueError(f'Unknown components: {sorted(unknown)}')
        if 'archive' in components:
            raise ValueError('Full-text archive refresh is disabled for link-only sources')
        shutil.copytree(docs, candidate, dirs_exist_ok=True)
        prefixes = []
        if 'imported' in components:
            rc = 0
            source_report = args.imported_report or run/'imported-report.json'
            if not args.imported_report:
                rc = command([py, str(root/'scripts/refresh_imported_sources.py'), '--staging-root',
                              str(run/'imported-work'), '--report', str(source_report)], 'imported-fetch', timeout=2400)
            if not source_report.exists():
                report['errors'].append(f'imported: collector produced no report (exit {rc})')
            else:
                source = json.loads(source_report.read_text())
                report['sources']['imported'] = source
                report['errors'].extend(source.get('errors', []))
                names = source.get('promotable_outputs', [])
                if names:
                    copy_outputs(Path(source['output_dir']), candidate/'imported', names)
                    prefixes.append('imported/')
        if 'extra' in components:
            extra = root/'scripts/refresh_extra_sources.py'
            if not extra.exists():
                report['errors'].append('extra: additional source refresh not configured')
            else:
                rc = 0
                source_report = args.extra_report or run/'extra-report.json'
                if not args.extra_report:
                    extra_args = ['--audit', str(root/'data/upstream-source-audit.json'),
                                  '--docs-root', str(docs), '--catalog', str(root/'data/proxy_catalog.json')] if args.cloud else []
                    rc = command([py, str(extra), '--staging-root', str(state/'extra-state'), '--report', str(source_report), *extra_args], 'extra-fetch')
                if not source_report.exists():
                    report['errors'].append(f'extra: no report (exit {rc})')
                else:
                    source = json.loads(source_report.read_text())
                    report['sources']['extra'] = source
                    report['errors'].extend(source.get('errors', []))
                    for entry in source.get('review_required', []):
                        details = entry.get('details', {})
                        report['review_required'].append({k:v for k,v in entry.items() if k != 'details'} | {
                            'baseline_only': details.get('baseline_only', False),
                            'added_count':len(details.get('added', [])),
                            'removed_count':len(details.get('removed', [])),
                            'novel_count':len(details.get('novel_urls', []))})
                    for group in source.get('outputs', []):
                        prefix = group['prefix']
                        if prefix not in ('games/', 'more/', 'maps/'):
                            raise ValueError(f'Invalid extra source prefix: {prefix}')
                        copy_outputs(Path(group['output_dir']), candidate/prefix, group['files'])
                        prefixes.append(prefix)
        if command(['python3', str(root/'scripts/gen_proxy_index.py'), '--output', str(candidate/'proxies-index.md')], 'proxy-name-index', timeout=60):
            raise RuntimeError('proxy name index generation failed')
        prefixes.append('proxies-index.md')
        if command(['python3', str(root/'scripts/sync_editorial.py'), '--docs-dir', str(candidate), '--apply'], 'editorial-counts', timeout=120):
            raise RuntimeError('candidate editorial sync failed')
        if command(['python3', str(root/'scripts/mc_content_policy.py'), '--docs', str(candidate)], 'mc-content-owner', timeout=120):
            raise RuntimeError('MC content policy failed')
        if command(['python3', str(root/'scripts/sync_editorial.py'), '--docs-dir', str(candidate), '--apply'], 'editorial-counts-after-mc', timeout=120):
            raise RuntimeError('candidate editorial sync failed')
        if command(['python3', str(root/'scripts/format_reading.py'), '--docs-dir', str(candidate), '--apply'], 'reading-format', timeout=120):
            raise RuntimeError('candidate reading format failed')
        if command(['python3', str(root/'scripts/markdown_style.py'), '--docs', str(candidate), '--apply'], 'markdown-style', timeout=1200):
            raise RuntimeError('candidate Markdown typography failed')
        prefixes.extend(['index.md', 'about.md', 'xiaoshuai/'])
        if command(['python3', str(root/'scripts/check_links.py'), str(candidate)], 'candidate-links', timeout=120):
            raise RuntimeError('candidate link validation failed; live source unchanged')
        # Compare only allowed groups. Candidate includes unchanged good old files by design.
        all_prefixes = sorted(set(prefixes))
        selected = run/'selected'
        selected.mkdir(exist_ok=True)
        for prefix in all_prefixes:
            source = candidate/prefix
            if source.is_file():
                copy_outputs(candidate, selected, [prefix])
            else:
                copy_outputs(source, selected/prefix, [p.relative_to(source).as_posix() for p in source.rglob('*.md')])
        changes = plan_promotion(selected, docs, all_prefixes)
        ledger = state/'pending-publish.json'
        retry_changes = pending_changes(ledger, changes) if args.apply else changes
        report['changes'] = retry_changes
        report['validated'] = True
        save()
        if retry_changes and args.apply:
            ledger.write_text(json.dumps(retry_changes, ensure_ascii=False, indent=2))
            promote(changes, selected, docs)
            if args.source_only:
                if args.cloud and 'imported' in report['sources']:
                    raw = Path(report['sources']['imported']['raw_path'])
                    for source in raw.rglob('*'):
                        if source.is_file() and not source.is_symlink():
                            target = root/'import-src'/source.relative_to(raw)
                            target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(source, target)
                report['status'] = 'sources_updated_partial' if report['errors'] else 'sources_updated'
                report['finished_at'] = now()
                report['published'] = False
                save()
                print(json.dumps({'status': report['status'], 'changes': len(changes),
                                  'published': False, 'report': str(report_path)}, ensure_ascii=False))
                return 0
            env = dict(os.environ, BOOKMARKS_BUILD_LOCK_HELD='1', SITE_HEAVY_LOCK_HELD='1')
            rc = command(['bash', str(root/'deploy.sh')], 'deploy', timeout=7200, env=env)
            if rc:
                raise RuntimeError(f'publish failed (exit {rc}); live upstream source retained for retry')
            log = (run/'deploy.log').read_text('utf-8', errors='replace')
            if 'DEPLOY_OK' not in log or 'SINGLE_SITE_VERIFIED' not in log:
                raise RuntimeError('publish did not confirm formal single-site build and readback')
            report['builds_published'] = True
            # Exact rendered bodies are compared through public HTTP, not status alone.
            import requests
            verified = []
            sample_paths = []
            groups = set()
            for change in retry_changes:
                parts = Path(change['path']).parts
                group = '/'.join(parts[:2])
                if group not in groups:
                    groups.add(group)
                    sample_paths.append(change['path'])
            for rel in sample_paths[:16]:
                path = published_path(rel)
                for prefix, tree in published_targets():
                    local = root/tree/path/'index.html'
                    if path.endswith('/'):
                        local = root/tree/path/'index.html'
                    local_body = article_text(local.read_bytes())
                    url = 'https://nav.example.com/'+prefix+path
                    response = requests.get(url, params={'upstream_check': int(time.time())}, timeout=45)
                    response.raise_for_status()
                    body = article_text(response.content)
                    if not body or body != local_body:
                        raise RuntimeError(f'public content mismatch: {url}')
                    verified.append({'path': rel, 'url': url, 'http': response.status_code,
                                     'body_sha256': hashlib.sha256(body.encode()).hexdigest()})
            report['verified_pages'] = verified
            report['http_content_verified'] = True
            report['published'] = True
            ledger.unlink(missing_ok=True)
        report['status'] = result_status(retry_changes, report['errors'], report['published'])
    except Exception as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
        report['status'] = 'error'
    report['finished_at'] = now()
    save()
    print(json.dumps({'status':report['status'], 'changes':len(report['changes']),
                      'errors':len(report['errors']), 'report':str(report_path)}, ensure_ascii=False), flush=True)
    return 1 if report['status'] == 'error' else 0


if __name__ == '__main__':
    raise SystemExit(main())
