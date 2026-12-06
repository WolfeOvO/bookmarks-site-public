#!/usr/bin/env python3
"""Resume only missing upstream UI cases from the persisted real report."""
import fcntl,json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path('/srv/bookmarks/mkdocs')
OUT=Path('/srv/bookmarks/upstream/new-sources/publish/browser')
REPORT=OUT/'report.json'
PATHS=['','archive/','archive/ygpy/','archive/ygpy/vpn/free/','archive/ygpy/vpn/test/2026/11/','archive/xszn/','archive/xszn/software/system/','archive/xszn/software/productivity/']
WIDTHS=[(1440,900),(1024,900),(820,1000),(390,844)]


def main():
    lock=(ROOT/'.build.lock').open('a');fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
    prior=json.loads(REPORT.read_text());rows=prior['rows'];failures=prior['failures']
    keyed={(r['prefix'],r['path'],r['viewport']):r for r in rows}
    if len(keyed)!=len(rows):raise ValueError('duplicate prior UI case')
    expected={(pre,path,w) for pre in ['', 'new/'] for path in PATHS for w,h in WIDTHS}
    if not set(keyed)<=expected:raise ValueError('unexpected prior UI cases')
    missing=[(pre,path,w,h) for pre in ['', 'new/'] for w,h in WIDTHS for path in PATHS if (pre,path,w) not in keyed]
    print('RESUMING',len(missing),'MISSING_CASES',flush=True)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows'])
        for pre,path,width,height in missing:
            c=b.new_context(viewport={'width':width,'height':height},color_scheme='dark' if width==390 else 'light',reduced_motion='reduce')
            page=c.new_page();c.new_cdp_session(page).send('Emulation.setFocusEmulationEnabled',{'enabled':True});errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            url='https://docs.example.com/bookmarks/'+pre+path+'?upstream-ui=final-resume'
            response=page.goto(url,wait_until='domcontentloaded',timeout=45000);page.wait_for_selector('article.md-content__inner h1',timeout=10000);page.wait_for_timeout(350)
            facts=page.evaluate('''()=>{const a=document.querySelector('article.md-content__inner');return {h1:a.querySelector('h1').textContent.trim(),viewport:innerWidth,docWidth:document.documentElement.scrollWidth,clientWidth:document.documentElement.clientWidth,bodyLength:a.textContent.trim().length,links:a.querySelectorAll('a').length,nestedLists:a.querySelectorAll('li>ul').length,invalidLinks:[...a.querySelectorAll('a[href]')].filter(x=>/^javascript:/i.test(x.getAttribute('href'))).length,font:getComputedStyle(a).fontFamily,visibleText:a.getBoundingClientRect().height>40,warnings:[...a.querySelectorAll('p')].filter(x=>/^!!! /.test(x.textContent.trim())).length}}''')
            facts.update(prefix=pre,path=path,url=url,status=response.status,errors=errors.copy())
            if response.status!=200 or not facts['visibleText'] or facts['bodyLength']<100 or facts['docWidth']>facts['clientWidth'] or facts['invalidLinks'] or facts['warnings'] or errors:
                failures.append({'prefix':pre,'path':path,'width':width,'facts':facts})
            rows.append(facts)
            if width in (1440,390):
                filename=('new' if pre else 'main')+'-'+str(width)+'-'+path.strip('/').replace('/','-')+'.png';page.screenshot(path=str(OUT/filename))
            REPORT.write_text(json.dumps({'expected':len(expected),'verified':len(rows),'rows':rows,'failures':failures},ensure_ascii=False,indent=2)+'\n')
            print(json.dumps({'prefix':pre,'path':path,'width':width,'overflow':facts['docWidth']-facts['clientWidth'],'status':response.status,'errors':errors},ensure_ascii=False),flush=True);c.close()
        b.close()
    actual={(r['prefix'],r['path'],r['viewport']) for r in rows}
    assert actual==expected and len(rows)==len(expected),(len(rows),len(expected))
    print(json.dumps({'verified':len(rows),'expected':len(expected),'failures':failures},ensure_ascii=False))
    return bool(failures)


if __name__=='__main__':raise SystemExit(main())
