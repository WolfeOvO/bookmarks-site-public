#!/usr/bin/env python3
"""Live recent-release fold geometry regression; optional real local CSS preview.

No fabricated API data. --source-css replaces only the site's extra stylesheet
in this browser context to test a local CSS fix before publishing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from playwright.sync_api import sync_playwright

READ = r'''() => {
 const d=document.querySelector('.proxy-notes__history'),s=d.querySelector(':scope > summary');
 const r=s.getBoundingClientRect(),dr=d.getBoundingClientRect(),c=getComputedStyle(s);
 const range=document.createRange();range.selectNodeContents(s);const t=range.getBoundingClientRect();
 const list=d.querySelector(':scope > ul'),lr=list.getBoundingClientRect();
 return {open:d.open,detailsHeight:dr.height,summaryHeight:r.height,minHeight:c.minHeight,
   lineHeight:c.lineHeight,padding:c.padding,margin:c.margin,summary: r.toJSON(),
   textGapTop:t.top-r.top,textGapBottom:r.bottom-t.bottom,
   links:[...list.querySelectorAll('a')].map(a=>({url:a.href,text:a.textContent})),
   listHeight:lr.height,title:s.textContent,overflow:Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth),
   css:[...document.querySelectorAll('link[rel=stylesheet]')].map(e=>e.href).filter(x=>/extra\./.test(x))};
}'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',default='https://docs.example.com/bookmarks')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--source-css',type=Path)
    parser.add_argument('--prefix',choices=['main','new','both'],default='both')
    parser.add_argument('--width',type=int)
    parser.add_argument('--scheme',choices=['light','dark','both'],default='both')
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    rows=[];failures=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=[
            '--no-sandbox','--disable-background-timer-throttling','--disable-renderer-backgrounding',
            '--disable-backgrounding-occluded-windows'])
        try:
            prefixes=['','new/'] if args.prefix=='both' else ['new/' if args.prefix=='new' else '']
            for prefix in prefixes:
                for width,height in [(1440,900),(1024,900),(820,1000),(390,844)]:
                    if args.width and width!=args.width:continue
                    for scheme in ['light','dark'] if args.scheme=='both' else [args.scheme]:
                        ctx=browser.new_context(viewport={'width':width,'height':height},color_scheme=scheme,reduced_motion='reduce')
                        if args.source_css:
                            data=args.source_css.read_bytes()
                            ctx.route(re.compile(r'/assets/stylesheets/extra\.[0-9a-f]{8}\.css(?:\?.*)?$'),
                                lambda route:route.fulfill(status=200,content_type='text/css',body=data))
                        page=ctx.new_page();cdp=ctx.new_cdp_session(page)
                        cdp.send('Emulation.setFocusEmulationEnabled',{'enabled':True})
                        errors=[];page.on('pageerror',lambda e,sink=errors:sink.append(str(e)))
                        url=args.base.rstrip('/')+'/'+prefix+'proxies/d/lemonochka-keqdroid/?recent-fold=regression'
                        response=page.goto(url,wait_until='domcontentloaded',timeout=45000)
                        page.wait_for_selector('.proxy-notes__history > summary',timeout=45000)
                        fold=page.locator('.proxy-notes__history');fold.scroll_into_view_if_needed();page.wait_for_timeout(250)
                        closed=page.evaluate(READ)
                        page.locator('.proxy-notes__history > summary').click();page.wait_for_timeout(350)
                        opened=page.evaluate(READ)
                        page.locator('.proxy-notes__history > summary').click();page.wait_for_timeout(250)
                        reclosed=page.evaluate(READ)
                        row={'prefix':prefix,'width':width,'scheme':scheme,'http':response.status,
                             'closed':closed,'opened':opened,'reclosed':reclosed,'errors':errors.copy()}
                        issues=[]
                        if float(closed['minHeight'].removesuffix('px') or 0)>float(closed['lineHeight'].removesuffix('px')):issues.append('global minimum height still overrides native title')
                        if abs(closed['textGapTop']-closed['textGapBottom'])>3:issues.append('closed title has unbalanced vertical whitespace')
                        if closed['summaryHeight']>44:issues.append('one-line title is oversized')
                        if closed['open'] or not opened['open'] or reclosed['open']:issues.append('native toggle failed')
                        if opened['listHeight']<=0 or opened['detailsHeight']<=closed['detailsHeight']+30:issues.append('open release list is not visible')
                        count=re.search(r'[（(](\d+)[）)]',closed['title'])
                        if not count or int(count.group(1))!=len(closed['links']):issues.append('release count mismatch')
                        if closed['links']!=opened['links'] or opened['links']!=reclosed['links']:issues.append('release links changed during toggle')
                        if response.status!=200 or errors or any(x['overflow'] for x in [closed,opened,reclosed]):issues.append('HTTP/JS/overflow failure')
                        if issues:failures.append({'prefix':prefix,'width':width,'scheme':scheme,'issues':issues})
                        row['issues']=issues;rows.append(row)
                        (args.out/'report.json').write_text(json.dumps({'rows':rows,'failures':failures,
                            'local_css_sha256':hashlib.sha256(args.source_css.read_bytes()).hexdigest() if args.source_css else None},ensure_ascii=False,indent=2))
                        if width==390 and scheme=='dark':
                            fold.scroll_into_view_if_needed();page.screenshot(path=str(args.out/('new-closed.png' if prefix else 'main-closed.png')))
                        print(json.dumps({'prefix':prefix,'width':width,'scheme':scheme,'foldHeight':closed['detailsHeight'],
                            'titleHeight':closed['summaryHeight'],'minHeight':closed['minHeight'],
                            'gapTop':closed['textGapTop'],'gapBottom':closed['textGapBottom'],'issues':issues},ensure_ascii=False),flush=True)
                        ctx.close()
        finally:browser.close()
    print(json.dumps({'cases':len(rows),'failures':len(failures)},ensure_ascii=False))
    raise SystemExit(bool(failures))

if __name__=='__main__':main()
