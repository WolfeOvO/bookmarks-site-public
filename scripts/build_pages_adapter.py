#!/usr/bin/env python3
"""Bundle repository-owned nav code; never deploy or execute source from env."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ESBUILD_VERSION = '0.25.10'


def build(root=ROOT, tree='zpreview-site'):
    root = Path(root).resolve()
    output = root / tree
    if output.is_symlink() or not output.is_dir() or not output.resolve().is_relative_to(root):
        raise ValueError('Publication tree must be an existing directory inside the checkout')
    for name in ['_worker.js', '_routes.json']:
        path = output / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError('Unsafe publication control file: ' + name)
    receipts = root / 'build-receipts'
    receipt_path = receipts / 'pages-adapter.json'
    if (receipts.is_symlink() or (receipts.exists() and not receipts.is_dir())
            or receipt_path.is_symlink()
            or (receipt_path.exists() and not receipt_path.is_file())):
        raise ValueError('Unsafe publication receipt path')
    functions = sorted(p.relative_to(root / 'functions').as_posix()
                       for p in (root / 'functions').rglob('*') if p.is_file())
    if functions != ['_middleware.js']:
        raise ValueError('New function routes require explicit adapter review')
    pages = sorted(output.rglob('*.html'))
    if not pages:
        raise ValueError('No HTML in nav publication')
    for page in pages:
        if page.is_symlink() or not page.resolve().is_relative_to(output.resolve()):
            raise ValueError('Publication HTML must not use symlinks')
        html = page.read_text(encoding='utf-8')
        if not html.strip() or '<head>' not in html or '</body>' not in html:
            raise ValueError('Invalid complete publication HTML: ' + str(page))
        if '/__ts/download/modal.' in html:
            raise ValueError('Legacy Turnstile assets remain in publication')
    sources = ['cloud/adapter/signed-request.mjs', 'cloud/adapter/nav-app.mjs',
               'cloud/adapter/wrapper.mjs', 'cloud/router.mjs',
               'functions/_middleware.js', 'data/archive-redirects.json',
               'cloud/static-assets.json']
    source_hashes = {}
    for name in sources:
        path = root / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError('Missing or unsafe adapter source: ' + name)
        source_hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    static_assets = {}
    asset = json.loads((root / 'cloud/static-assets.json').read_text())['external_links']
    if not re.fullmatch(r'/site-assets/external-links\.[0-9a-f]{8}\.js', asset['path']):
        raise ValueError('Invalid static asset path')
    payload = output / asset['path'].lstrip('/')
    if (payload.is_symlink() or not payload.is_file()
            or not payload.resolve().is_relative_to(output.resolve())):
        raise ValueError('Missing or unsafe static asset')
    contents = payload.read_bytes()
    digest = hashlib.sha256(contents).hexdigest()
    if (digest != asset['sha256'] or len(contents) != asset['bytes']
            or payload.name != 'external-links.' + digest[:8] + '.js'):
        raise ValueError('Invalid static asset digest')
    static_assets[asset['path']] = digest
    manifest = json.loads((root / 'package.json').read_text())
    installed = json.loads((root / 'node_modules/esbuild/package.json').read_text())
    if (manifest.get('devDependencies', {}).get('esbuild') != ESBUILD_VERSION
            or installed.get('version') != ESBUILD_VERSION):
        raise ValueError('Install the pinned esbuild version with npm ci')
    bundler = root / 'node_modules/.bin/esbuild'
    with tempfile.TemporaryDirectory(prefix='.pages-adapter-', dir=root) as directory:
        worker = Path(directory) / '_worker.js'
        subprocess.run([
            str(bundler), str(root / 'cloud/adapter/wrapper.mjs'), '--bundle',
            '--format=esm', '--platform=browser', '--external:node:*',
            '--external:cloudflare:*', '--outfile=' + str(worker),
        ], cwd=root, check=True, timeout=60)
        worker_bytes = worker.read_bytes()
        if not worker_bytes:
            raise ValueError('Adapter bundle is empty')
        (output / '_worker.js').write_bytes(worker_bytes)
    routes = {'version': 1, 'include': ['/*'], 'exclude': []}
    (output / '_routes.json').write_text(json.dumps(routes) + '\n')
    receipt = {'success': True, 'phase': 'bundled-not-deployed',
               'esbuild_version': ESBUILD_VERSION,
               'worker_sha256': hashlib.sha256(worker_bytes).hexdigest(),
               'source_sha256': source_hashes, 'html_pages': len(pages), 'routes': routes,
               'static_assets': static_assets}
    receipts.mkdir(exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', default='zpreview-site')
    args = parser.parse_args()
    print(json.dumps(build(tree=args.tree)))


if __name__ == '__main__':
    main()
