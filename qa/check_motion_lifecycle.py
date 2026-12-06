"""Real-browser lifecycle checks using a small explicit QA fixture in the actual theme."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser()
parser.add_argument('--base',default='http://127.0.0.1:4180')
parser.add_argument('--out',default='/home/build/.hermes/cache/scratch/motion-lifecycle.json')
args=parser.parse_args()
OUT=Path(args.out);OUT.parent.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-background-timer-throttling','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding'])
 page=b.new_page(viewport={'width':1024,'height':900},reduced_motion='no-preference')
 c=page.context.new_cdp_session(page);c.send('Emulation.setFocusEmulationEnabled',{'enabled':True})
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('**/ux.v1*.js',lambda r:r.fulfill(path='/srv/bookmarks/mkdocs/docs/javascripts/ux.v1.js',content_type='text/javascript'))
 page.route('**/assets/stylesheets/extra*.css',lambda r:r.fulfill(path='/srv/bookmarks/mkdocs/docs/assets/stylesheets/extra.css',content_type='text/css'))
 page.goto(args.base.rstrip('/')+'/games/tools/',wait_until='domcontentloaded',timeout=45000)
 page.wait_for_function('!!window.__uxMotion');page.wait_for_timeout(250)
 page.evaluate('''() => {const root=document.querySelector('.md-content__inner');const box=document.createElement('section');box.id='qa-motion-fixture';box.innerHTML='<details id="qa-details"><summary id="qa-summary">QA details</summary><p id="qa-paragraph">QA paragraph</p><ul><li id="qa-item">QA item</li></ul></details><table><tbody><tr id="qa-row"><td>QA row</td></tr></tbody></table>';root.prepend(box);}''')
 page.wait_for_timeout(180)
 closed=page.evaluate("({summary:document.querySelector('#qa-summary').classList.contains('ux-pop'),bodyArmed:document.querySelector('#qa-paragraph').classList.contains('ux-pop'),row:document.querySelector('#qa-row').classList.contains('ux-pop')})")
 page.locator('#qa-summary').click();page.wait_for_timeout(850)
 opened=page.evaluate("['qa-paragraph','qa-item','qa-row'].map(id=>{const e=document.getElementById(id);return {id,armed:e.classList.contains('ux-pop'),entered:e.classList.contains('ux-pop-in'),opacity:getComputedStyle(e).opacity}})")
 page.locator('#qa-summary').click();page.wait_for_timeout(80)
 page.locator('#qa-summary').click();page.wait_for_timeout(90)
 reopened=page.evaluate("document.querySelector('#qa-paragraph').getAnimations().some(a=>a.animationName==='uxSemanticPop')")
 # A replacement article is the same boundary used by Material document$.
 page.evaluate('''() => {const old=document.querySelector('.md-content__inner');const fresh=document.createElement('article');fresh.className=old.className;fresh.innerHTML='<h1>QA replacement</h1><p id="qa-replacement">QA new document</p>';old.replaceWith(fresh);window.document$.next(document);}''')
 page.wait_for_timeout(850)
 replacement=page.evaluate("({entered:document.querySelector('#qa-replacement').classList.contains('ux-pop-in'),bars:document.querySelectorAll('.ux-progress').length})")
 result={'closed':closed,'opened':opened,'reopenedAnimating':reopened,'replacement':replacement,'errors':errors}
 OUT.write_text(json.dumps(result,indent=2));b.close()
print(json.dumps(result,indent=2))
assert closed['summary'] and not closed['bodyArmed'] and closed['row']
assert all(x['armed'] and x['entered'] and float(x['opacity'])>.99 for x in opened)
assert reopened, 'reopening details does not replay individual reveal'
assert replacement['entered'] and replacement['bars']==1
assert not errors
