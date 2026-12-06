#!/usr/bin/env python3
"""Real browser navigation checks, both builds and four viewports."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base',default='https://docs.example.com/bookmarks/')
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    cases=[('archive/xszn/software/system/',['archive/xszn/','archive/xszn/software/network/']),
           ('archive/ygpy/vpn/free/',['archive/ygpy/','archive/ygpy/vpn/paid/']),
           ('archive/ygpy/vpn/test/2026/11/',['archive/ygpy/vpn/test/2026/','archive/ygpy/vpn/free/'])]
    if not args.preview:
        cases += [('proxies/d/fagao-ai-kitty-pro/',['proxies/desktop/']),
                  ('archive/ausers/',['archive/']),
                  ('archive/chonglangbiji/clients/',['archive/chonglangbiji/'])]
    rows=[];failures=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
        for prefix in (['material/','zensical/'] if args.preview else ['','new/']):
            for width,height in [(1440,1000),(1024,900),(820,1000),(390,844)]:
                c=b.new_context(viewport={'width':width,'height':height},reduced_motion='reduce',color_scheme='dark' if width==390 else 'light')
                page=c.new_page();c.new_cdp_session(page).send('Emulation.setFocusEmulationEnabled',{'enabled':True})
                for path,must in cases:
                    errors=[]
                    def onerror(e):errors.append(str(e))
                    page.on('pageerror',onerror)
                    root=args.base.rstrip('/')+'/'+prefix;url=root+path+'?sidebar-acceptance=v1'
                    response=page.goto(url,wait_until='domcontentloaded',timeout=60000)
                    page.wait_for_selector('article.md-content__inner',timeout=20000)
                    page.wait_for_timeout(450)
                    if width<1220:
                        label=page.locator('.md-header label[for="__drawer"]').first
                        label.click(timeout=10000)
                        page.wait_for_function('document.querySelector("#__drawer").checked===true',timeout=10000)
                        page.wait_for_timeout(300)
                    facts=page.evaluate('''({root,must})=>{
                        const n=document.querySelector('.md-sidebar--primary');
                        const all=[...n.querySelectorAll('a[href]')];
                        const canon=u=>new URL(u,location.href).pathname.replace(/\\/+/g,'/').replace(/\\/$/,'');
                        const current=canon(location.href);
                        const a=all.find(a=>a.classList.contains('md-nav__link--active')&&canon(a.href)===current);
                        const links=new Set(all.map(a=>canon(a.href)));
                        const missing=must.filter(p=>!links.has(canon(root+p)));
                        const candidates=[a,...n.querySelectorAll('label.md-nav__link--active')].filter(Boolean);
                        const shown=candidates.find(el=>{const r=el.getBoundingClientRect();return r.width>0&&r.x>=0&&r.right<=innerWidth;});
                        return {active:!!a,activeText:a?.textContent.trim(),activeVisible:!!shown,activeControl:shown?.tagName,
                            missing,navLinks:all.length,drawer:document.querySelector('#__drawer')?.checked,
                            overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,
                            primaryDisplay:getComputedStyle(n).display,
                            expanded:[...n.querySelectorAll('input:checked')].length,
                            articleLength:document.querySelector('article.md-content__inner').textContent.length};
                    }''',{'root':root,'must':must})
                    if not facts['active'] or not facts['activeVisible'] or facts['missing'] or facts['overflow']>0 or errors or response.status!=200:
                        failures.append({'url':url,'width':width,'facts':facts,'errors':errors,'status':response.status})
                    row=dict(url=url,width=width,prefix=prefix,facts=facts,errors=errors,status=response.status);rows.append(row)
                    if width in (1440,390):
                        name=(prefix.strip('/') or 'main')+'-'+str(width)+'-'+path.strip('/').replace('/','-')+'.png'
                        page.screenshot(path=str(args.out/name))
                    (args.out/'report.json').write_text(json.dumps({'expected':len(cases)*8,'verified':len(rows),'rows':rows,'failures':failures},ensure_ascii=False,indent=2))
                    print(json.dumps({'prefix':prefix,'path':path,'width':width,'active':facts['active'],'visible':facts['activeVisible'],'missing':facts['missing'],'overflow':facts['overflow']},ensure_ascii=False),flush=True)
                    page.remove_listener('pageerror',onerror)
                c.close()
        b.close()
    print(json.dumps({'cases':len(rows),'failures':failures},ensure_ascii=False))
    return bool(failures) or len(rows)!=len(cases)*8


if __name__=='__main__':raise SystemExit(main())
