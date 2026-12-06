#!/usr/bin/env python3
"""Public, real-browser acceptance of refreshed bookmark pages (no mocks)."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--base', default='https://docs.example.com/bookmarks')
    parser.add_argument('--path', action='append')
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    paths = args.path or ['archive/', 'imported/xs-skyi/', 'proxies-index/']
    rows, failures = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
            args=['--no-sandbox', '--disable-background-timer-throttling',
                  '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows'])
        try:
            for prefix in ['', 'new/']:
                for width,height in [(1440,900),(1024,900),(820,1000),(390,844)]:
                    context = browser.new_context(viewport={'width':width,'height':height},
                        color_scheme='dark' if width==390 else 'light', reduced_motion='reduce')
                    page = context.new_page()
                    cdp = context.new_cdp_session(page)
                    cdp.send('Emulation.setFocusEmulationEnabled', {'enabled':True})
                    for path in paths:
                        errors=[]
                        on_error = lambda e, sink=errors: sink.append(str(e))
                        page.on('pageerror', on_error)
                        url=args.base.rstrip('/')+'/'+prefix+path+'?upstream-ui=final'
                        response=page.goto(url,wait_until='domcontentloaded',timeout=45000)
                        page.wait_for_selector('article.md-content__inner h1',timeout=10000)
                        page.wait_for_timeout(350)
                        facts=page.evaluate('''() => {
                            const a=document.querySelector('article.md-content__inner');
                            return {h1:a.querySelector('h1').textContent.trim(),
                                viewport:innerWidth,docWidth:document.documentElement.scrollWidth,
                                clientWidth:document.documentElement.clientWidth,
                                bodyLength:a.textContent.trim().length,
                                links:a.querySelectorAll('a').length,
                                nestedLists:a.querySelectorAll('li > ul').length,
                                invalidLinks:[...a.querySelectorAll('a[href]')].filter(x=>/^javascript:/i.test(x.getAttribute('href'))).length,
                                font:getComputedStyle(a).fontFamily,
                                visibleText:a.getBoundingClientRect().height>40,
                                warnings:[...a.querySelectorAll('p')].filter(x=>/^!!! /.test(x.textContent.trim())).length};
                        }''')
                        facts.update(prefix=prefix,path=path,url=url,status=response.status,errors=errors.copy())
                        if facts['status']!=200 or not facts['visibleText'] or facts['bodyLength']<100:
                            failures.append(f'{prefix}{path} {width}: invalid content/status')
                        if facts['docWidth']>facts['clientWidth']:
                            failures.append(f'{prefix}{path} {width}: overflow {facts["docWidth"]-facts["clientWidth"]}')
                        if facts['invalidLinks'] or facts['warnings'] or errors:
                            failures.append(f'{prefix}{path} {width}: invalid markup or JS error')
                        rows.append(facts)
                        if width in (1440,390):
                            filename=('new' if prefix else 'main')+'-'+str(width)+'-'+path.strip('/').replace('/','-')+'.png'
                            page.screenshot(path=str(out/filename))
                        (out/'report.json').write_text(json.dumps({'rows':rows,'failures':failures},ensure_ascii=False,indent=2))
                        print(json.dumps({'prefix':prefix,'path':path,'width':width,'overflow':facts['docWidth']-facts['clientWidth'],'status':facts['status'],'errors':errors},ensure_ascii=False),flush=True)
                        page.remove_listener('pageerror', on_error)
                    context.close()
        finally:
            browser.close()
    print(json.dumps({'cases':len(rows),'failures':failures},ensure_ascii=False))
    if failures:
        raise SystemExit(1)

if __name__=='__main__':
    main()
