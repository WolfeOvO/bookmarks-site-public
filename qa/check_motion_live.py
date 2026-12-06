"""Verify the deployed semantic motion on Material and Zensical, four viewports.
No route mocks: real HTML, JS, CSS, and browser layout from the public site.
"""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('--base',default='https://docs.example.com/bookmarks')
parser.add_argument('--out',default='/home/build/.hermes/cache/scratch/bookmarks-motion-live')
parser.add_argument('--prefix', choices=['both','main','new'], default='both')
parser.add_argument('--width', type=int)
args=parser.parse_args()
out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
report=[];failures=[]
VIEWPORTS=[(1440,900),(1024,900),(820,1000),(390,844)]
READ_STATE='''() => {
 const root=document.querySelector('.md-content__inner');
 const visible=e=>!!e.getClientRects().length&&!e.closest('[hidden],[aria-hidden="true"]')&&getComputedStyle(e).visibility!=='hidden';
 const pending=root?[...root.querySelectorAll('.ux-pop:not(.ux-pop-in),.ux-rev:not(.ux-rev-in)')].filter(e=>{const r=e.getBoundingClientRect();return visible(e)&&r.height>0&&r.top<innerHeight*.85&&r.bottom>70}):[];
 return {url:location.href,h1:root?.querySelector('h1')?.textContent.trim(),version:window.__uxMotion?.version||window.__uxMotion,registered:root?.querySelectorAll('.ux-pop,.ux-rev').length||0,entered:root?.querySelectorAll('.ux-pop-in,.ux-rev-in').length||0,pending:pending.map(e=>e.textContent.trim().slice(0,35)),width:innerWidth,docWidth:document.documentElement.scrollWidth,clientWidth:document.documentElement.clientWidth,y:scrollY,script:[...document.scripts].map(e=>e.src).find(s=>s.includes('ux.v1')),css:[...document.querySelectorAll('link[rel="stylesheet"]')].map(e=>e.href).find(s=>s.includes('/extra.'))};
}'''
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
 for prefix in (('','/new') if args.prefix=='both' else ('/new',) if args.prefix=='new' else ('',)):
  for width,height in [v for v in VIEWPORTS if args.width is None or v[0]==args.width]:
   ctx=b.new_context(viewport={'width':width,'height':height},reduced_motion='no-preference',color_scheme='dark' if width==390 else 'light')
   page=ctx.new_page();cdp=ctx.new_cdp_session(page);cdp.send('Emulation.setFocusEmulationEnabled',{'enabled':True});cdp.send('Page.bringToFront')
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   entry={'prefix':prefix,'viewport':width,'errors':errors,'states':[]}
   for label,path in [('home','/'),('list','/more/itcxy/'),('tabs','/proxies/desktop/')]:
    url=args.base+prefix+path+'?motion-check=semantic-final'
    response=page.goto(url,wait_until='domcontentloaded',timeout=45000)
    page.wait_for_function('!!window.__uxMotion && !!document.querySelector(".md-content__inner h1")',timeout=20000)
    page.wait_for_timeout(950)
    state=page.evaluate(READ_STATE);state.update(label=label,status=response.status)
    if state['pending']: failures.append(f'{prefix} {width} {label}: visible hidden elements')
    if state['docWidth']>state['clientWidth']: failures.append(f'{prefix} {width} {label}: page overflow')
    if not state['registered']:failures.append(f'{prefix} {width} {label}: no motion targets')
    if state['status']!=200:failures.append(f'{prefix} {width} {label}: HTTP {state["status"]}')
    entry['states'].append(state)
    if label=='list':
     entry['scroll']=[]
     for fraction in (.25,.7,.98):
      page.evaluate('(f)=>{document.documentElement.style.scrollBehavior="auto";window.scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*f,behavior:"instant"})}',fraction)
      page.mouse.wheel(0,25);page.wait_for_timeout(950)
      s=page.evaluate(READ_STATE);entry['scroll'].append(s)
      if s['pending']:failures.append(f'{prefix} {width} list scroll {fraction}: hidden visible targets')
     if width in (1440,390):page.screenshot(path=str(out/f'{"new" if prefix else "main"}-{width}-list.png'))
    if label=='tabs':
     labels=page.locator('.tabbed-set > .tabbed-labels > label')
     entry['tabs']=[]
     for idx in (0,1,0):
      if idx>=labels.count():continue
      labels.nth(idx).click();page.wait_for_timeout(1000)
      tab=page.evaluate('''() => {const cards=[...document.querySelectorAll('.tabbed-block .grid.cards>ul>li')].filter(e=>e.getClientRects().length);return {cards:cards.length,animated:cards.filter(e=>e.matches('.ux-pop,.ux-rev')).length,giantTabAnimated:document.querySelectorAll('.tabbed-set.ux-pop,.tabbed-set.ux-rev').length};}''')
      entry['tabs'].append(tab)
      if tab['cards']!=tab['animated'] or tab['giantTabAnimated']:failures.append(f'{prefix} {width}: missing card motion')
     if width in (1440,390):page.screenshot(path=str(out/f'{"new" if prefix else "main"}-{width}-tabs.png'))
   if errors:failures.append(f'{prefix} {width}: JS errors {errors}')
   report.append(entry)
   (out/'report.json').write_text(json.dumps({'results':report,'failures':failures},ensure_ascii=False,indent=2))
   print(json.dumps({'prefix':prefix,'viewport':width,'targets':[s['registered'] for s in entry['states']],'scrollHidden':[len(s['pending']) for s in entry['scroll']],'tabs':entry['tabs'],'errors':errors},ensure_ascii=False),flush=True)
   ctx.close()
 b.close()
print(json.dumps({'viewports':len(report),'failures':failures},ensure_ascii=False))
assert not failures, failures
