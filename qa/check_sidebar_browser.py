#!/usr/bin/env python3
"""Exercise native sidebar toggles without navigating to section pages."""
import argparse
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from playwright.sync_api import sync_playwright


def toggler(page, label):
    item = page.locator('.md-nav__item--nested').filter(
        has=page.locator(':scope > label.md-nav__link > .md-ellipsis')
    )
    # Direct titles distinguish a section from a parent containing that section.
    matches = page.locator('.md-sidebar--primary li.md-nav__item--nested').evaluate_all(
        '''(items, name) => items.map((e,i)=>({e,i})).filter(({e})=>{
          const link=e.querySelector(':scope > label.md-nav__link, :scope > .md-nav__container > a.md-nav__link, :scope > a.md-nav__link');
          return link?.querySelector('.md-ellipsis')?.textContent.trim()===name;
        }).map(({i})=>i)''', label)
    assert len(matches) == 1, (label, matches)
    branch = page.locator('.md-sidebar--primary li.md-nav__item--nested').nth(matches[0])
    inputs = branch.locator(':scope > input.md-nav__toggle')
    assert inputs.count() == 1, f'{label}: inactive branch has no native toggle (pruned)'
    input_id = inputs.get_attribute('id')
    control = branch.locator(f':scope > label.md-nav__link[for="{input_id}"], :scope > .md-nav__container > label[for="{input_id}"]')
    assert control.count() == 1, f'{label}: no matching native label'
    return branch, inputs, control


def toggle_roundtrip(page, name, touch=False, keyboard=False):
    branch, check, control = toggler(page, name)
    original = page.url
    before = check.is_checked()
    control.scroll_into_view_if_needed()
    control.wait_for(state='visible')
    page.set_default_timeout(8000)
    if keyboard:
        control.focus()
        page.keyboard.press('Enter')
    elif touch:
        control.tap()
    else:
        control.click()
    page.wait_for_function('(o)=>document.getElementById(o.id).checked===o.want',
                           arg={'id': check.get_attribute('id'), 'want': not before}, timeout=10000)
    page.wait_for_timeout(180)
    assert page.url == original, (name, 'arrow navigated', page.url, original)
    if keyboard:
        control.focus()
        page.keyboard.press('Enter')
    elif touch:
        control.tap()
    else:
        control.click()
    page.wait_for_function('(o)=>document.getElementById(o.id).checked===o.want',
                           arg={'id': check.get_attribute('id'), 'want': before}, timeout=10000)
    assert page.url == original
    return {'name': name, 'before': before, 'after': check.is_checked(),
            'url_unchanged': True, 'mode': 'keyboard' if keyboard else 'touch' if touch else 'mouse'}


def expand(page, name, touch):
    branch, check, control = toggler(page, name)
    if not check.is_checked():
        control.scroll_into_view_if_needed()
        control.tap() if touch else control.click()
        page.wait_for_function('(id)=>document.getElementById(id).checked', arg=check.get_attribute('id'))
    return branch


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base', default='https://nav.example.com/')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--width', type=int)
    ap.add_argument('--resume', action='store_true')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows, failures = [], []
    widths = [390] if args.quick else ([args.width] if args.width else [1440, 1024, 820, 390])
    if args.resume and (args.out / 'report.json').exists():
        saved = json.loads((args.out / 'report.json').read_text())
        rows = [r for r in saved['rows'] if r['success']]
    done = {r['key'] for r in rows}
    themes = ['slate'] if args.quick else ['default', 'slate']
    routes = [''] if args.quick else ['', 'storage/', 'proxies/']
    expected = len(widths) * len(themes) * len(routes)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                              args=['--no-sandbox', '--disable-dev-shm-usage'])
        try:
            for width in widths:
                touch = width <= 820
                for theme in themes:
                    context = b.new_context(viewport={'width': width, 'height': 980 if width > 390 else 844},
                                            is_mobile=touch, has_touch=touch,
                                            color_scheme='dark' if theme == 'slate' else 'light', reduced_motion='reduce')
                    page = context.new_page()
                    page.set_default_navigation_timeout(60000)
                    for route in routes:
                        key = f'{width}-{theme}-{route.strip("/") or "home"}'
                        if key in done:
                            continue
                        row = {'key': key, 'width': width, 'theme': theme, 'route': route, 'success': False}
                        try:
                            response = page.goto(urljoin(args.base, route) + '?sidebar-native=20261109',
                                                 wait_until='domcontentloaded', timeout=60000)
                            assert response.status == 200, response.status
                            page.wait_for_selector('article.md-content__inner')
                            page.wait_for_timeout(400)
                            html = response.body()
                            row['html_sha256'] = hashlib.sha256(html).hexdigest()
                            # Operate the actual palette control rather than only OS media.
                            actual = page.locator('body').get_attribute('data-md-color-scheme')
                            if actual != theme:
                                page.locator('.md-header [data-md-component="palette"] label').filter(visible=True).first.click()
                            page.wait_for_function('(theme)=>document.body.dataset.mdColorScheme===theme', arg=theme)
                            row['actual_theme'] = page.locator('body').get_attribute('data-md-color-scheme')
                            if width < 1220:
                                page.locator('.md-header label[for="__drawer"]').click()
                                page.wait_for_function('document.getElementById("__drawer").checked')
                                page.wait_for_timeout(220)
                            # Desktop native tabs show the current top-level branch;
                            # home intentionally hides its desktop sidebar.
                            if width >= 1220 and route != 'proxies/':
                                assert page.locator('.md-tabs__link').count() > 0
                                page.locator('.md-tabs__link').filter(has_text='代理工具').click(no_wait_after=True)
                                page.wait_for_url('**/proxies/', wait_until='domcontentloaded')
                                page.wait_for_selector('article.md-content__inner')
                            row['roundtrips'] = []
                            if width < 1220:
                                row['roundtrips'].append(toggle_roundtrip(page, '代理工具', touch))
                                expand(page, '代理工具', touch)
                            if width < 1220:
                                row['roundtrips'].append(toggle_roundtrip(page, '客户端', touch))
                                expand(page, '客户端', touch)
                            else:
                                # navigation.sections renders this title as an always-open heading.
                                heading = toggler(page, '客户端')[2]
                                assert heading.evaluate('(e)=>getComputedStyle(e).pointerEvents') == 'none'
                            row['roundtrips'].append(toggle_roundtrip(page, '桌面客户端', touch))
                            expand(page, '桌面客户端', touch)
                            assert page.locator('.md-sidebar--primary a[href]').evaluate_all(
                                '(aa)=>aa.some(a=>new URL(a.href).pathname==="/proxies/d/clash-verge-rev/")')
                            if width < 1220:
                                row['roundtrips'].append(toggle_roundtrip(page, '地图导航', touch))
                            if width == 1440:
                                row['roundtrips'].append(toggle_roundtrip(page, 'Android', keyboard=True))
                            row['layout'] = page.evaluate('''()=>{
                              const s=document.querySelector('.md-sidebar--primary');
                              const r=s.getBoundingClientRect();
                              return {overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,
                                sidebarLeft:r.left,sidebarRight:r.right,sidebarWidth:r.width,
                                pruned:s.querySelectorAll('.md-nav__item--pruned').length,
                                active:[...s.querySelectorAll('a.md-nav__link--active')].map(a=>new URL(a.href).pathname),
                                generator:document.querySelector('meta[name="generator"]')?.content,
                                assets:[...document.querySelectorAll('script[src],link[rel="stylesheet"]')].map(e=>e.src||e.href)};
                            }''')
                            assert row['layout']['overflow'] <= 0, row['layout']
                            assert row['layout']['pruned'] == 0, row['layout']
                            assert row['layout']['sidebarLeft'] >= -1 and row['layout']['sidebarRight'] <= width + 1
                            # Keep the repaired arrow and its nested branches in frame.
                            shot_control = toggler(page, '代理工具' if width < 1220 else '桌面客户端')[2]
                            shot_control.scroll_into_view_if_needed()
                            page.wait_for_timeout(120)
                            row['screenshot'] = str(args.out / f'{key}.png')
                            page.screenshot(path=row['screenshot'])
                            if route == 'storage/':
                                target = page.locator('.md-sidebar--primary a[href]').filter(has_text='Clash Verge Rev').first
                                target.scroll_into_view_if_needed()
                                target.tap(no_wait_after=True) if touch else target.click(no_wait_after=True)
                                page.wait_for_url('**/proxies/d/clash-verge-rev/', wait_until='domcontentloaded', timeout=30000)
                                page.wait_for_selector('article h1')
                                assert 'Clash Verge Rev' in page.locator('article h1').inner_text()
                                if width < 1220:
                                    assert not page.locator('#__drawer').is_checked()
                                page.reload(wait_until='domcontentloaded')
                                page.wait_for_selector('article h1')
                                if width < 1220:
                                    page.locator('.md-header label[for="__drawer"]').click()
                                    page.wait_for_function('document.getElementById("__drawer").checked')
                                row['refresh_roundtrip'] = toggle_roundtrip(page, '地图导航' if width < 1220 else 'Android', touch)
                                row['navigation_verified'] = page.url
                            row['success'] = True
                        except Exception as e:
                            import traceback
                            row['error'] = repr(e)
                            row['failure_url'] = page.url
                            row['traceback'] = traceback.format_exc()
                            failures.append({'key': key, 'error': repr(e), 'url': page.url})
                        rows.append(row)
                        report = {'expected': expected, 'verified': len(rows), 'unique': len({r['key'] for r in rows}),
                                  'success': len(rows) == expected and not failures,
                                  'rows': rows, 'failures': failures, 'finished': time.time()}
                        (args.out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
                        print(json.dumps({k: row[k] for k in ('key', 'success', 'error') if k in row}, ensure_ascii=False), flush=True)
                    context.close()
        finally:
            b.close()
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
