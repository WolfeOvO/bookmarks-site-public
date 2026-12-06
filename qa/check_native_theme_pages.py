#!/usr/bin/env python3
"""Check native theme behavior on representative, real public documents."""
import argparse,json,re,os,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--candidate',action='store_true');p.add_argument('--prefix',default='new');p.add_argument('--widths',default='1440,1024,820,390');p.add_argument('--schemes',default='default,slate');a=p.parse_args()
R=Path(__file__).resolve().parent;O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
base='https://docs.example.com/bookmarks/'+('new/' if a.prefix=='new' else '')
pages=['','more/tuou/','proxies-index/','archive/','shelf/']
rows=json.loads((O/'report.json').read_text()) if (O/'report.json').exists() else []
completed={(r['prefix'],r['width'],r['scheme'],r['page']) for r in rows if r.get('passed')}
rows=[r for r in rows if r.get('passed')]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN') or shutil.which('google-chrome') or pw.chromium.executable_path,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
 for width in map(int,a.widths.split(',')):
  for scheme in a.schemes.split(','):
   c=b.new_context(viewport={'width':width,'height':1000},color_scheme='dark' if scheme=='slate' else 'light')
   if a.candidate:
    def handler(file,kind):return lambda route:route.fulfill(body=(R/file).read_bytes(),content_type=kind)
    for pat,file,kind in [('**/assets/stylesheets/extra*.css','native-extra.css','text/css'),('**/javascripts/dl-options*.js','native-dl-options.js','application/javascript'),('**/javascripts/proxy_realtime*.js','native-proxy_realtime.js','application/javascript')]:c.route(pat,handler(file,kind))
    c.route('**/javascripts/ux.v1*.js',lambda route:route.fulfill(body='',content_type='application/javascript'))
   page=c.new_page();c.new_cdp_session(page).send('Emulation.setFocusEmulationEnabled',{'enabled':True})
   for slug in pages:
    if (a.prefix,width,scheme,slug) in completed:continue
    row={'prefix':a.prefix,'width':width,'scheme':scheme,'page':slug,'candidate':a.candidate}
    errors=[]
    def on_error(e):errors.append(str(e))
    page.on('pageerror',on_error)
    try:
     response=page.goto(base+slug,wait_until='domcontentloaded',timeout=60000)
     page.wait_for_selector('article',timeout=30000);page.evaluate('(s)=>document.body.dataset.mdColorScheme=s',scheme);page.wait_for_timeout(250)
     row['http']=response.status;row['title']=page.locator('h1').first.inner_text();row['errors']=errors
     row['checks']={'http':response.status==200,'no_overflow':page.evaluate('document.documentElement.scrollWidth<=innerWidth'),'no_custom_motion':page.locator('.ux-pop,.ux-progress,.ux-ripple-host').count()==0,'no_errors':not errors}
     comparison=page.evaluate("""()=>{let selectors=['.md-header','.md-nav__link','.md-sidebar-button','.grid.cards>ul>li','.admonition','details','h1','h2','p','li'],props=['padding','margin','fontSize','lineHeight','backgroundColor','borderRadius','boxShadow','transform','animationName'];let nodes=selectors.map(s=>document.querySelector(s)).filter(Boolean),read=()=>nodes.map(e=>Object.fromEntries(props.map(k=>[k,getComputedStyle(e)[k]]))),before=read(),sheet=[...document.querySelectorAll('link[rel=stylesheet]')].find(e=>/extra[.]/.test(e.href));if(sheet)sheet.disabled=true;let native=read();if(sheet)sheet.disabled=false;return{equal:JSON.stringify(before)===JSON.stringify(native),nodes:nodes.map(e=>e.tagName+'.'+e.className),before,native}}""")
     row['checks']['theme_geometry_unmodified']=comparison['equal']
     if not comparison['equal']:row['differences']=comparison
     if width==390:
      menu=page.locator('label[for=__drawer]').first
      if menu.is_visible():
       menu.click();page.wait_for_timeout(150);row['checks']['native_mobile_drawer']=page.locator('#__drawer').is_checked();page.keyboard.press('Escape');page.evaluate("document.querySelector('#__drawer').checked=false")
     if slug=='more/tuou/':
      page.mouse.wheel(0,1400);page.wait_for_timeout(200);page.mouse.wheel(0,-400);page.wait_for_timeout(400)
      top=page.locator('.md-top')
      if top.count() and top.is_visible() and top.get_attribute('hidden') is None:
       top.click();page.wait_for_timeout(700);row['checks']['native_back_to_top']=page.evaluate('scrollY')<=2
     row['passed']=all(row['checks'].values())
     if slug in ('','more/tuou/') and width in (1440,390):page.screenshot(path=str(O/f'{a.prefix}-{width}-{scheme}-{slug.replace("/","-") or "home"}.png'))
    except Exception as e:row['passed']=False;row['exception']=str(e)
    finally:page.remove_listener('pageerror',on_error)
    rows.append(row);(O/'report.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in row.items() if k!='differences'},ensure_ascii=False),flush=True)
   c.close()
 b.close()
raise SystemExit(0 if all(r['passed'] for r in rows) else 1)
