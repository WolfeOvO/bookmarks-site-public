import argparse,json,time
from pathlib import Path
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--out',required=True);a=p.parse_args()
rows=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
 for prefix in ['', '/new']:
  for width in [1440,1024,820,390]:
   ctx=b.new_context(viewport={'width':width,'height':900},reduced_motion='no-preference');page=ctx.new_page();c=ctx.new_cdp_session(page);c.send('Emulation.setFocusEmulationEnabled',{'enabled':True});c.send('Page.bringToFront')
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   t=time.monotonic();response=page.goto(a.base+prefix+'/more/itcxy/?scan-performance=084e7dc0',wait_until='domcontentloaded',timeout=45000)
   page.wait_for_function('!!window.__uxMotion',timeout=20000)
   m=page.evaluate("({dclMs:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,targets:document.querySelectorAll('.ux-pop').length,script:[...document.scripts].map(s=>s.src).find(s=>s.includes('ux.v1')),sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth})")
   m.update(prefix=prefix,width=width,status=response.status,wallSeconds=round(time.monotonic()-t,3),errors=errors)
   rows.append(m);Path(a.out).write_text(json.dumps(rows,ensure_ascii=False,indent=2));print(json.dumps(m,ensure_ascii=False),flush=True)
   assert m['targets']==3783 and '084e7dc0' in m['script'] and m['dclMs']<45000 and not errors and m['status']==200
   ctx.close()
 b.close()
assert len(rows)==8
print('FIXED_PERFORMANCE_PASS',len(rows),flush=True)
