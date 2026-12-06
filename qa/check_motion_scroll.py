"""Regression: Material document$ must not orphan reveal targets."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('--base', default='http://127.0.0.1:4180')
parser.add_argument('--script', default='/srv/bookmarks/mkdocs/docs/javascripts/ux.v1.js')
parser.add_argument('--out', default='/home/build/.hermes/cache/scratch/motion-scroll-regression.json')
args = parser.parse_args()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
        args=['--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding'])
    page = browser.new_page(viewport={'width':1280,'height':900}, reduced_motion='no-preference')
    client = page.context.new_cdp_session(page)
    client.send('Emulation.setFocusEmulationEnabled', {'enabled':True})
    client.send('Page.bringToFront')
    page.route('**/ux.v1*.js', lambda r: r.fulfill(path=args.script,content_type='text/javascript'))
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(args.base+'/more/itcxy/', wait_until='networkidle')
    page.wait_for_function("document.querySelectorAll('.ux-pop').length > 3000")
    page.wait_for_timeout(350)
    samples=[]
    for y in [4000,10000,30000,80000,130000]:
        page.evaluate('(y)=>{document.documentElement.style.scrollBehavior="auto";window.scrollTo({top:y,behavior:"instant"})}',y)
        page.mouse.wheel(0,30)
        page.wait_for_timeout(850)
        samples.append(page.evaluate('''() => ({y:scrollY,entered:document.querySelectorAll('.ux-pop-in').length,
          visiblePending:[...document.querySelectorAll('.ux-pop:not(.ux-pop-in)')].filter(e=>{const r=e.getBoundingClientRect();return r.height>0&&r.bottom>70&&r.top<innerHeight*.85}).map(e=>e.textContent.trim().slice(0,30))})'''))
    result={'registered':page.locator('.ux-pop').count(),'samples':samples,'errors':errors}
    Path(args.out).write_text(json.dumps(result,ensure_ascii=False,indent=2))
    browser.close()
print(json.dumps(result,ensure_ascii=False,indent=2))
assert not errors, errors
assert all(not s['visiblePending'] for s in samples), 'visible blocks remain hidden after scrolling'
