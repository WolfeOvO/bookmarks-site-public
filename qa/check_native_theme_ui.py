#!/usr/bin/env python3
"""Exercise real public pages, optionally route candidate assets locally."""
import argparse, json, re, time, os, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

P = argparse.ArgumentParser()
P.add_argument('--out', required=True)
P.add_argument('--candidate', action='store_true')
P.add_argument('--prefix', choices=['main', 'new'], default='new')
P.add_argument('--widths', default='1440')
P.add_argument('--schemes', default='slate')
a = P.parse_args()
ROOT = Path(__file__).resolve().parent
OUT = Path(a.out); OUT.mkdir(parents=True, exist_ok=True)
BASE = 'https://docs.example.com/bookmarks/' + ('new/' if a.prefix == 'new' else '')
ROWS = []
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROME_BIN') or shutil.which('google-chrome') or p.chromium.executable_path, headless=True,
        args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-background-timer-throttling',
              '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding'])
    for width in map(int, a.widths.split(',')):
      for scheme in a.schemes.split(','):
        context = browser.new_context(viewport={'width':width, 'height':1000},
            color_scheme='dark' if scheme == 'slate' else 'light', reduced_motion='no-preference')
        context.add_init_script("try { localStorage.removeItem('__palette'); } catch {}")
        if a.candidate:
            assets = [(r'**/assets/stylesheets/extra*.css', 'native-extra.css', 'text/css'),
                      (r'**/javascripts/dl-options*.js', 'native-dl-options.js', 'application/javascript'),
                      (r'**/javascripts/proxy_realtime*.js', 'native-proxy_realtime.js', 'application/javascript')]
            def handler(path, content_type):
                return lambda route: route.fulfill(body=(ROOT/path).read_bytes(), content_type=content_type)
            for pattern, path, kind in assets:
                context.route(pattern, handler(path,kind))
            context.route('**/javascripts/ux.v1*.js', lambda route: route.fulfill(body=b'/* native theme: no custom motion */', content_type='application/javascript'))
        page = context.new_page()
        session = context.new_cdp_session(page)
        session.send('Emulation.setFocusEmulationEnabled', {'enabled':True})
        errors=[]; page.on('pageerror', lambda e: errors.append(str(e)))
        row={'prefix':a.prefix,'width':width,'scheme':scheme,'candidate':a.candidate,'checks':{},'errors':errors}
        try:
            page.goto(BASE+'proxies/d/clashoo/', wait_until='domcontentloaded', timeout=60000)
            page.wait_for_selector('.proxy-pkgs .dl-opts',timeout=45000)
            page.evaluate('(scheme)=>{document.body.dataset.mdColorScheme=scheme}', scheme)
            page.wait_for_timeout(500)
            row['packages']=page.locator('.proxy-pkgs tbody tr').count()
            row['generator']=page.locator('meta[name=generator]').get_attribute('content')
            first=page.locator('.proxy-pkgs .dl-opts').first
            row['checks']['native_download_disclosure']=first.evaluate("e=>e.tagName==='DETAILS' && !!e.querySelector(':scope > summary')")
            if row['checks']['native_download_disclosure']:
                first.locator(':scope > summary').click()
                page.wait_for_timeout(300)
                row['download']=first.evaluate("e=>({open:e.open,links:[...e.querySelectorAll('a')].map(a=>({url:a.href,text:a.textContent})),style:getComputedStyle(e).position})")
                row['checks']['download_open']=row['download']['open']
                row['checks']['both_real_download_sources']=len(row['download']['links'])==2 and row['download']['links'][0]['url'].startswith('https://github.com/') and row['download']['links'][1]['url']=='https://ghfast.top/'+row['download']['links'][0]['url']
                row['checks']['no_floating_layer']=row['download']['style'] not in ['absolute','fixed']
                first.locator(':scope > summary').focus()
                page.keyboard.press('Enter'); page.wait_for_timeout(200)
                row['checks']['keyboard_closes']=not first.evaluate('e=>e.open')
                page.keyboard.press('Space'); page.wait_for_timeout(200)
                row['checks']['keyboard_opens']=first.evaluate('e=>e.open')
            else:
                btn=first.locator('button').first;btn.scroll_into_view_if_needed();btn.click();page.wait_for_timeout(600)
                row['legacy_menu']=first.evaluate("e=>{let m=e.querySelector('.dl-opts__menu'),b=e.querySelector('button'),r=m.getBoundingClientRect();return{button:b.getBoundingClientRect().toJSON(),menu:r.toJSON(),open:e.classList.contains('is-open'),hit:!!document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('.dl-opts__menu')}}")
                row['checks']['download_open']=row['legacy_menu']['hit']
            row['checks']['native_package_tabs']=page.locator('.proxy-pkgs .tabbed-set').count()>0
            if row['checks']['native_package_tabs']:
                tabs=page.locator('.proxy-pkgs .tabbed-set').first
                labels=tabs.locator('.tabbed-labels > label')
                row['pkg_groups']=labels.all_text_contents()
                if labels.count()>1:
                    labels.nth(1).click();page.wait_for_timeout(300)
                    row['checks']['package_tab_switch']=tabs.locator('input').nth(1).is_checked() and tabs.locator('.tabbed-content > .tabbed-block').nth(1).is_visible() and not tabs.locator('.tabbed-content > .tabbed-block').nth(0).is_visible()
                    labels.nth(0).click()
            row['checks']['detail_no_page_overflow']=page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if row['checks']['native_download_disclosure']:
                summary=first.locator(':scope > summary')
                summary.scroll_into_view_if_needed()
                row['summary_geometry']=summary.evaluate("e=>{let r=document.createRange();r.selectNodeContents(e);let s=getComputedStyle(e),box=r.getBoundingClientRect();return{height:box.height,lineHeight:parseFloat(s.lineHeight),width:box.width}}")
                row['checks']['download_summary_readable']=row['summary_geometry']['height']<=row['summary_geometry']['lineHeight']*1.5
                row['native_style_comparison']=first.evaluate("e=>{let props=['backgroundColor','borderRadius','boxShadow','padding','fontSize','lineHeight'],read=()=>Object.fromEntries(props.map(k=>[k,getComputedStyle(e)[k]])),before=read(),sheet=[...document.querySelectorAll('link[rel=stylesheet]')].find(e=>/extra[.]/.test(e.href));if(sheet)sheet.disabled=true;let native=read();if(sheet)sheet.disabled=false;return{before,native}}")
                row['checks']['disclosure_style_is_theme_native']=row['native_style_comparison']['before']==row['native_style_comparison']['native']
            page.screenshot(path=str(OUT/f'{a.prefix}-{width}-{scheme}-download.png'))
            page.goto(BASE+'proxies/router/',wait_until='domcontentloaded',timeout=60000)
            page.wait_for_selector('.tabbed-labels > label',timeout=30000)
            page.evaluate('(scheme)=>{document.body.dataset.mdColorScheme=scheme}',scheme)
            page.wait_for_timeout(600)
            row['checks']['no_custom_motion']=page.locator('.ux-pop,.ux-progress,.ux-ripple-host').count()==0
            tabs=page.locator('.tabbed-set').first
            labels=tabs.locator(':scope > .tabbed-labels > label')
            labels.nth(1).click();page.wait_for_timeout(300)
            row['checks']['category_tab_switch']=tabs.locator(':scope > input').nth(1).is_checked()
            row['checks']['router_no_page_overflow']=page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            row['indicator']=labels.first.evaluate("e=>{let s=getComputedStyle(e.parentElement,'::before');return{color:s.backgroundColor,height:s.height}}")
            row['checks']['native_indicator_visible']=row['indicator']['color'] not in ['rgba(0, 0, 0, 0)','transparent']
            page.screenshot(path=str(OUT/f'{a.prefix}-{width}-{scheme}-router.png'))
            row['checks']['no_js_errors']=not errors
        except Exception as e:
            row['exception']=str(e);row['checks']['run_complete']=False
        row['passed']=all(row['checks'].values())
        ROWS.append(row)
        (OUT/'report.json').write_text(json.dumps(ROWS,ensure_ascii=False,indent=2))
        print(json.dumps(row,ensure_ascii=False),flush=True)
        context.close()
    browser.close()
raise SystemExit(0 if all(r['passed'] for r in ROWS) else 1)
