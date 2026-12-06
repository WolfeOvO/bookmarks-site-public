"""Regression: visible tab content must reveal item by item, not as one giant parent."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
    page=b.new_page(viewport={'width':1280,'height':900},reduced_motion='no-preference')
    c=page.context.new_cdp_session(page);c.send('Emulation.setFocusEmulationEnabled',{'enabled':True})
    page.route('**/ux.v1*.js',lambda r:r.fulfill(path='/srv/bookmarks/mkdocs/docs/javascripts/ux.v1.js',content_type='text/javascript'))
    page.goto('http://127.0.0.1:4180/proxies/desktop/',wait_until='domcontentloaded')
    page.wait_for_function('!!window.__uxMotion')
    page.wait_for_timeout(400)
    results=[]
    def inspect(label):
        return page.evaluate('''(label)=>{const blocks=[...document.querySelectorAll('.tabbed-block')].filter(e=>e.getClientRects().length); const items=blocks.flatMap(b=>[...b.querySelectorAll('.grid.cards>ul>li')]).filter(e=>e.getClientRects().length);return {label,visibleCards:items.length,animatedCards:items.filter(e=>e.classList.contains('ux-pop')).length,giantTabAnimated:document.querySelectorAll('.tabbed-set.ux-pop').length};}''',label)
    results.append(inspect('first'))
    page.locator('.tabbed-labels label').nth(1).click()
    page.wait_for_timeout(500)
    results.append(inspect('second'))
    Path('/home/build/.hermes/cache/scratch/motion-tab-regression.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    b.close()
print(json.dumps(results,ensure_ascii=False,indent=2))
assert all(x['visibleCards']>0 and x['visibleCards']==x['animatedCards'] for x in results), 'tab cards missing individual reveal'
assert all(not x['giantTabAnimated'] for x in results), 'entire long tab must not be hidden as a single block'
