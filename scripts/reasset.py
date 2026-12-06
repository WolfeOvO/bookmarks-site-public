#!/usr/bin/env python3
"""Refresh one CSS/JS asset without regenerating Markdown or other assets.

Usage: python3 scripts/reasset.py javascripts/ux.v1.js site zpreview-site
Old hashes remain available for already-cached HTML during CDN propagation.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rel = Path(sys.argv[1])
if rel.is_absolute() or '..' in rel.parts or rel.suffix not in ('.css', '.js'):
    raise SystemExit('expected a relative CSS/JS path inside docs/')
data = (ROOT / 'docs' / rel).read_bytes()
digest = hashlib.sha256(data).hexdigest()[:8]
name = f'{rel.stem}.{digest}{rel.suffix}'
pattern = re.compile(re.escape(rel.parent.as_posix() + '/' + rel.stem)
                     + r'(?:\.[0-9a-f]{8})?' + re.escape(rel.suffix))
new_ref = (rel.parent / name).as_posix()
report = []
for value in sys.argv[2:] or ['site']:
    site = ROOT / value
    if not site.is_dir():
        raise SystemExit(f'missing build: {site}')
    pages = list(site.rglob('*.html'))
    changes = []
    referenced = 0
    for path in pages:
        text = path.read_text(encoding='utf-8')
        if pattern.search(text):
            referenced += 1
            updated = pattern.sub(new_ref, text)
            if updated != text:
                changes.append((path, updated))
    if not referenced:
        raise SystemExit(f'no references to {rel} in {site}')
    dest = site / rel.parent
    dest.mkdir(parents=True, exist_ok=True)
    (dest / name).write_bytes(data)
    (site / rel).write_bytes(data)
    for path, text in changes:
        path.write_text(text, encoding='utf-8')
    report.append({'site':str(site),'asset':new_ref,'sha256':hashlib.sha256(data).hexdigest(),
                   'pages':len(pages),'referenced':referenced,'rewritten':len(changes)})
print(json.dumps(report,ensure_ascii=False,indent=2))
