"""Browser regression for per-block opacity + movement on cards and table rows."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
 page=b.new_page(viewport={'width':1280,'height':900},reduced_motion='no-preference')
 c=page.context.new_cdp_session(page);c.send('Emulation.setFocusEmulationEnabled',{'enabled':True})
 page.route('**/ux.v1*.js',lambda r:r.fulfill(path='/srv/bookmarks/mkdocs/docs/javascripts/ux.v1.js',content_type='text/javascript'))
 page.route('**/assets/stylesheets/extra*.css',lambda r:r.fulfill(path='/srv/bookmarks/mkdocs/docs/assets/stylesheets/extra.css',content_type='text/css'))
 page.goto('http://127.0.0.1:4180/',wait_until='domcontentloaded')
 page.wait_for_function('!!window.__uxMotion')
 page.wait_for_timeout(250)
 result=page.evaluate('''() => {const e=document.querySelector('.grid.cards>ul>li');const cs=getComputedStyle(e);const transitions=cs.transitionProperty.split(',').map(s=>s.trim());return {transition:cs.transitionProperty,animation:cs.animationName,opacity:cs.opacity,animatingOpacity:e.getAnimations().some(a=>a.effect.getKeyframes().some(k=>'opacity' in k)),supportsOpacity:transitions.includes('opacity')||transitions.includes('all')||e.getAnimations().some(a=>a.effect.getKeyframes().some(k=>'opacity' in k))};}''')
 b.close()
print(json.dumps(result,indent=2))
assert result['supportsOpacity'], 'card hover styles override opacity reveal transition'
