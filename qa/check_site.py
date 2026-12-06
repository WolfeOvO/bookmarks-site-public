#!/usr/bin/env python3
"""Browser acceptance for the MkDocs build: layout, catalog interaction, live read."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, sys

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:4180').rstrip('/')
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else '/srv/bookmarks/mkdocs/qa')
OUT.mkdir(parents=True, exist_ok=True)
CHROME = '/home/build/.hermes/tools/chromium-1208/chrome-linux64/chrome'
VIEWPORTS = [('desktop', 1440, 900), ('tablet', 768, 1024), ('mobile', 390, 844)]

report = {'base': BASE, 'viewports': [], 'home': {}, 'catalog': {}, 'content': {}}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True, args=['--no-sandbox'])

    # home + content at each viewport
    for label, w, h in VIEWPORTS:
        page = browser.new_page(viewport={'width': w, 'height': h})
        errors, bad = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        page.on('response', lambda r: bad.append({'status': r.status, 'url': r.url}) if r.status >= 400 and r.url.startswith(BASE) else None)
        page.goto(BASE + '/', wait_until='domcontentloaded', timeout=30000)
        page.wait_for_timeout(600)
        home = {
            'h1': page.inner_text('h1').strip(),
            'cards': page.locator('.grid.cards li').count(),
            'overflow': page.evaluate('Math.max(0, document.documentElement.scrollWidth - innerWidth)'),
        }
        page.screenshot(path=str(OUT / f'home-{label}.png'), full_page=False)
        page.goto(BASE + '/maps/guide/', wait_until='domcontentloaded', timeout=30000)
        page.wait_for_timeout(400)
        content = {
            'h1': page.inner_text('h1').strip(),
            'items': page.locator('.md-typeset ul > li').count(),
            'admonition': page.locator('.admonition').count(),
            'overflow': page.evaluate('Math.max(0, document.documentElement.scrollWidth - innerWidth)'),
            'body_font': page.evaluate("getComputedStyle(document.querySelector('.md-typeset p')).fontSize"),
        }
        page.screenshot(path=str(OUT / f'content-{label}.png'), full_page=False)
        report['viewports'].append({'viewport': label, 'width': w, 'home': home, 'content': content, 'errors': errors, 'http_errors': bad[:4]})
        if label == 'desktop':
            report['home'] = home
            report['content'] = content
        page.close()

    # catalog interaction
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    errors, bad = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on('response', lambda r: bad.append({'status': r.status, 'url': r.url}) if r.status >= 400 and r.url.startswith(BASE) else None)
    page.goto(BASE + '/proxies/', wait_until='domcontentloaded', timeout=30000)
    page.wait_for_selector('.catalog-entry', timeout=20000)
    page.wait_for_timeout(400)
    total = page.locator('.catalog-entry').count()
    visible_default = page.locator('.catalog-entry:visible').count()
    # search
    page.fill('[data-filter="query"]', 'Bedlam')
    page.wait_for_timeout(250)
    search_hits = page.locator('.catalog-entry:visible').count()
    search_ids = page.eval_on_selector_all('.catalog-entry:not([hidden])', 'els => els.map(e => e.dataset.id)')
    # platform filter
    page.fill('[data-filter="query"]', '')
    page.select_option('[data-filter="platform"]', 'Android')
    page.wait_for_timeout(250)
    android_hits = page.locator('.catalog-entry:visible').count()
    page.select_option('[data-filter="platform"]', 'all')
    # expand + live read
    page.fill('[data-filter="query"]', 'Bedlam')
    page.wait_for_timeout(250)
    page.click('.catalog-entry[data-id="0xsvv-bedlam"] summary')
    try:
        page.wait_for_function("""() => {
            const el = document.querySelector('.catalog-entry[data-id="0xsvv-bedlam"] .live-source-line strong');
            return el && !/正在读取|尚未读取/.test(el.textContent);
        }""", timeout=30000)
    except Exception as exc:
        errors.append('live read timeout: ' + str(exc)[:120])
    details = {
        'source': page.inner_text('.catalog-entry[data-id="0xsvv-bedlam"] .live-source-line strong'),
        'time': page.inner_text('.catalog-entry[data-id="0xsvv-bedlam"] .live-source-line .source-meta'),
        'rows': page.locator('.catalog-entry[data-id="0xsvv-bedlam"] .details-table tr').count(),
        'packages': page.locator('.catalog-entry[data-id="0xsvv-bedlam"] .packages-table tbody tr').count(),
        'version': page.inner_text('.catalog-entry[data-id="0xsvv-bedlam"] .details-table tr:nth-child(2) strong'),
    }
    page.screenshot(path=str(OUT / 'catalog-expanded.png'), full_page=False)
    overflow = page.evaluate('Math.max(0, document.documentElement.scrollWidth - innerWidth)')
    big = page.evaluate("""() => [...document.querySelectorAll('.catalog-entry, .details-table-wrap, .packages-table-wrap, .entry-header, .entry-actions')]
        .filter(el => el.scrollWidth - el.clientWidth > 1).length""")
    report['catalog'] = {'total': total, 'visible_default': visible_default, 'search_hits': search_hits,
                         'search_ids': search_ids, 'android_hits': android_hits, 'details': details,
                         'overflow': overflow, 'clipped_nodes': big, 'errors': errors, 'http_errors': bad[:6]}
    page.close()
    browser.close()

(OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=1))
