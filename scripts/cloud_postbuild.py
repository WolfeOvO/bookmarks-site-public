#!/usr/bin/env python3
"""Preserve the current origin's publication policy in cloud-built HTML."""
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def process(tree: Path, root=ROOT) -> dict:
    pages = sorted(tree.rglob('*.html'))
    if not pages:
        raise ValueError('Cloud publication contains no HTML')
    for page in pages:
        if page.is_symlink() or not page.resolve().is_relative_to(tree.resolve()):
            raise ValueError('Unsafe publication HTML: ' + str(page))
        text = page.read_text(encoding='utf-8')
        if '<head>' not in text or '</head>' not in text or '</body>' not in text:
            raise ValueError('Invalid complete document: ' + str(page))
    root = Path(root)
    asset = json.loads((root / 'cloud/static-assets.json').read_text())['external_links']
    if not re.fullmatch(r'/site-assets/external-links\.[0-9a-f]{8}\.js', asset['path']):
        raise ValueError('Invalid external-links asset path')
    source = root / 'docs' / asset['path'].lstrip('/')
    if source.is_symlink() or not source.resolve().is_relative_to((root / 'docs').resolve()):
        raise ValueError('Unsafe external-links source')
    payload = source.read_bytes()
    if (hashlib.sha256(payload).hexdigest() != asset['sha256']
            or len(payload) != asset['bytes']
            or source.name != 'external-links.' + asset['sha256'][:8] + '.js'):
        raise ValueError('External-links asset digest mismatch')
    destination = tree / asset['path'].lstrip('/')
    if (destination.parent.is_symlink() or destination.is_symlink()
            or not destination.resolve().is_relative_to(tree.resolve())):
        raise ValueError('Unsafe external-links destination')
    destination.parent.mkdir(exist_ok=True)
    destination.write_bytes(payload)
    external = f'<script data-cfasync="false" src="{asset["path"]}" defer></script>'
    for page in pages:
        text = page.read_text(encoding='utf-8')
        # Match the current nav production overlay: no entry/download Turnstile.
        text = re.sub(
            r'<script\b[^>]*\bsrc=["\x27]/__ts/download/modal[.]js(?:[?][^"\x27]*)?["\x27][^>]*>\s*</script>',
            '', text, flags=re.I)
        text = re.sub(
            r'<link\b[^>]*\bhref=["\x27]/__ts/download/modal[.]css(?:[?][^"\x27]*)?["\x27][^>]*>',
            '', text, flags=re.I)
        if '/__ts/download/modal.' in text:
            raise ValueError('Unrecognized download gate injection: ' + str(page))
        # Replace earlier hashes rather than accumulating duplicate policy scripts.
        text = re.sub(
            r'<script\b[^>]*\bsrc=["\x27]/site-assets/external-links\.[0-9a-f]+[.]js(?:[?][^"\x27]*)?["\x27][^>]*>\s*</script>',
            '', text, flags=re.I)
        text = text.replace('</body>', external + '</body>', 1)
        page.write_text(text, encoding='utf-8')
    (tree / 'robots.txt').write_text('User-agent: *\nDisallow: /\n', encoding='utf-8')
    (tree / '_headers').write_text(
        '/*\n  Cache-Control: public, max-age=0, must-revalidate, no-transform\n'
        '  X-Content-Type-Options: nosniff\n', encoding='utf-8')
    (tree / '_routes.json').write_text(json.dumps({
        'version': 1,
        'include': ['/api/*', '/__ts/*', '/site-assets/*', '/archive/*', '/games', '/games/*',
                    '/new', '/new/*', '/bookmarks/new', '/bookmarks/new/*', '/gamelib/new', '/gamelib/new/*'],
        'exclude': [],
    }))
    report = {'html_pages': len(pages), 'turnstile': 'disabled', 'robots': 'deny-all',
              'static_assets': {asset['path']: asset['sha256']}}
    print(json.dumps(report))
    return report


if __name__ == '__main__':
    process(Path(sys.argv[1]))
