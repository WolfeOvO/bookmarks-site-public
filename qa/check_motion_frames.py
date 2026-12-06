"""Verify actual public semantic animation frames, not only CSS classes."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--base',default='https://docs.example.com/bookmarks');p.add_argument('--out',required=True);p.add_argument('--asset',default='084e7dc0');a=p.parse_args()
out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);rows=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
 for prefix in ['', '/new']:
  for width in [1440,390]:
   c=b.new_context(viewport={'width':width,'height':900},reduced_motion='no-preference');page=c.new_page();cdp=c.new_cdp_session(page);cdp.send('Emulation.setFocusEmulationEnabled',{'enabled':True});cdp.send('Page.bringToFront')
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.add_init_script("""window.__qaFrames=[];document.addEventListener('animationstart',e=>{if(e.animationName!=='uxSemanticPop'||window.__qaFrames.length)return;const el=e.target;const read=stage=>window.__qaFrames.push({stage,name:e.animationName,tag:el.tagName,opacity:getComputedStyle(el).opacity,transform:getComputedStyle(el).transform,playing:el.getAnimations().map(a=>({state:a.playState,time:a.currentTime,duration:a.effect.getTiming().duration}))});read('start');setTimeout(()=>read('100ms'),100);setTimeout(()=>read('900ms'),900)},true)""")
   response=page.goto(a.base+prefix+'/?motion-frame-check='+a.asset,wait_until='domcontentloaded',timeout=45000)
   page.wait_for_function('window.__qaFrames.length===3',timeout=15000)
   r=page.evaluate("({frames:window.__qaFrames,script:[...document.scripts].map(s=>s.src).find(s=>s.includes('ux.v1')),game:document.body.dataset.game||null,ore:!!document.querySelector('.ore-appbar'),stardew:!!document.querySelector('.sv-reference-section')})")
   r.update(prefix=prefix,width=width,status=response.status,errors=errors);rows.append(r);out.write_text(json.dumps(rows,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False),flush=True)
   assert len(r['frames'])==3 and a.asset in r['script'] and r['status']==200 and not errors
   assert r['frames'][0]['opacity']!=r['frames'][-1]['opacity'] and r['frames'][-1]['opacity']=='1'
   assert r['frames'][0]['transform']!=r['frames'][-1]['transform']
   assert any(x['duration']==480 and x['state']=='running' for x in r['frames'][0]['playing'])
   assert not r['game'] and not r['ore'] and not r['stardew']
   c.close()
 b.close()
assert len(rows)==4
print('LIVE_ANIMATION_FRAMES_PASS',len(rows))
