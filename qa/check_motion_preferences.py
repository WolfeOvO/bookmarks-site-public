"""Live no-JS and reduced-motion compatibility for both published builds."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT=Path('/home/build/.hermes/cache/scratch/bookmarks-motion-preferences.json')
results=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
 for prefix in ('','/new'):
  for mode in ('reduced','no-js'):
   context=b.new_context(viewport={'width':390,'height':844},reduced_motion='reduce' if mode=='reduced' else 'no-preference',java_script_enabled=mode!='no-js')
   page=context.new_page();c=context.new_cdp_session(page);c.send('Emulation.setFocusEmulationEnabled',{'enabled':True})
   response=page.goto('https://docs.example.com/bookmarks'+prefix+'/more/itcxy/?motion-compat=final',wait_until='domcontentloaded')
   if mode=='reduced':page.wait_for_function('!!window.__uxMotion')
   page.wait_for_timeout(600)
   state=page.evaluate('''() => {const root=document.querySelector('.md-content__inner');const hidden=[...root.querySelectorAll('h1,h2,p,li')].filter(e=>e.getClientRects().length&&getComputedStyle(e).opacity==='0');const active=root.getAnimations({subtree:true}).filter(a=>a.playState==='running'&&/ux|ore/i.test(a.animationName||''));return {title:root.querySelector('h1').textContent.trim(),items:root.querySelectorAll('li').length,hidden:hidden.length,animated:active.length,disabled:document.body.classList.contains('ux-motion-disabled'),armed:root.querySelectorAll('.ux-pop,.ux-rev').length,docWidth:document.documentElement.scrollWidth,clientWidth:document.documentElement.clientWidth};}''')
   result={'prefix':prefix,'mode':mode,'status':response.status,**state}
   results.append(result)
   OUT.write_text(json.dumps(results,ensure_ascii=False,indent=2))
   print(json.dumps(result,ensure_ascii=False),flush=True)
   assert response.status==200 and state['items']>3000
   assert not state['hidden'] and not state['animated'] and state['docWidth']<=state['clientWidth']
   assert not state['armed']
   if mode=='reduced':assert state['disabled']
   context.close()
 b.close()
OUT.write_text(json.dumps(results,ensure_ascii=False,indent=2))
print(json.dumps(results,ensure_ascii=False,indent=2))
