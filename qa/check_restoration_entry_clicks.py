#!/usr/bin/env python3
"""Exercise homepage archive entries and native restored details on live sites."""
from pathlib import Path
from urllib.parse import urlparse
import argparse,fcntl,json,time
from playwright.sync_api import sync_playwright
ROOT=Path('/srv/bookmarks/mkdocs')

def click_article_target(page,path):
 links=page.locator('article a[href]');index=links.evaluate_all('(links,path)=>links.findIndex(a=>new URL(a.href,location.href).pathname===path)',path)
 assert index>=0,('Missing homepage direct entry',path)
 links.nth(index).click(timeout=15000);page.wait_for_url('**'+path+'*',timeout=30000);page.wait_for_selector('article.md-content__inner',timeout=15000)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--prefix',choices=['main','new']);args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
 lock=(ROOT/'.build.lock').open('a');fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
 saved=args.out/'report.json';previous=json.loads(saved.read_text()) if saved.exists() else {'rows':[]};completed={(r['prefix'],r['width']):r for r in previous['rows']};rows=list(completed.values());fail=[r for r in rows if r['errors']]
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows'])
  try:
   for prefix in ['','new/']:
    if args.prefix and prefix!=('new/' if args.prefix=='new' else ''):continue
    base='https://docs.example.com/bookmarks/'+prefix;stem='/bookmarks/'+prefix
    for width,height in [(1440,1000),(1024,900),(820,1000),(390,844)]:
     if (prefix,width) in completed and not completed[(prefix,width)]['errors']:continue
     ctx=browser.new_context(viewport={'width':width,'height':height},reduced_motion='reduce',color_scheme='dark' if width==390 else 'light');page=ctx.new_page();ctx.new_cdp_session(page).send('Emulation.setFocusEmulationEnabled',{'enabled':True});row={'prefix':prefix,'width':width,'errors':[]};errors=[]
     def onerror(e):errors.append(str(e))
     page.on('pageerror',onerror)
     try:
      seen=[]
      for slug in ['ygpy','xszn']:
       response=page.goto(base+'?final-entry='+str(time.time_ns()),wait_until='domcontentloaded',timeout=60000);assert response.status==200
       page.wait_for_selector('article.md-content__inner',timeout=15000);click_article_target(page,stem+'archive/'+slug+'/');seen.append(page.url)
      response=page.goto(base+'archive/xszn/software/system/?final-entry='+str(time.time_ns()),wait_until='domcontentloaded',timeout=60000);assert response.status==200
      if width<1220:
       page.locator('.md-header label[for="__drawer"]').first.click();page.wait_for_function('document.querySelector("#__drawer").checked===true')
      nav=page.locator('.md-sidebar--primary a[href]');idx=nav.evaluate_all('(items,path)=>items.findIndex(a=>new URL(a.href,location.href).pathname===path)',stem+'archive/xszn/software/network/');assert idx>=0,'network sibling missing';nav.nth(idx).click(timeout=15000);page.wait_for_url('**'+stem+'archive/xszn/software/network/*',timeout=30000);page.wait_for_selector('[data-source-sidebar="vitepress"]',timeout=15000)
      if width<1220:page.wait_for_function('document.querySelector("#__drawer").checked===false',timeout=10000)
      block=page.locator('[data-source-sidebar="vitepress"]').first;block.scroll_into_view_if_needed();page.wait_for_timeout(300)
      facts=block.evaluate('el=>({text:el.textContent,svg:[...el.querySelectorAll("svg")].map(s=>{const r=s.getBoundingClientRect();return {width:r.width,height:r.height}}),overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth})');assert len(facts['svg'])==5 and all(x['width']>0 and x['height']>0 for x in facts['svg']);assert facts['overflow']<=0
      if width in (1440,390):page.screenshot(path=str(args.out/((prefix.strip('/') or 'main')+'-'+str(width)+'.png')))
      sibling_url=page.url;drawer_closed=page.locator('#__drawer').evaluate('n=>!n.checked')
      response=page.goto(base+'archive/vpsknow/ip-check/?final-click='+str(time.time_ns()),wait_until='domcontentloaded',timeout=60000);assert response.status==200
      details=page.locator('details[data-source-sidebar="legacy"]').first;summary=details.locator('summary').first;summary.wait_for(state='visible',timeout=15000)
      if details.get_attribute('open') is not None:summary.click();page.wait_for_function('el=>!el.open',arg=details.element_handle())
      summary.click();page.wait_for_function('el=>el.open',arg=details.element_handle());assert '检测前的硬规则' in details.text_content();summary.click();page.wait_for_function('el=>!el.open',arg=details.element_handle());assert not errors,errors
      row.update(homepage_entries_clicked=seen,sibling_clicked=sibling_url,drawer_closed=drawer_closed,details_opened_and_closed=True,svg=facts['svg'],overflow=facts['overflow'])
     except Exception as exc:row['errors'].append(str(exc)[:2000]);fail.append(row)
     completed[(prefix,width)]=row;rows=list(completed.values());fail=[r for r in rows if r['errors']];saved.write_text(json.dumps({'expected':8,'verified':len(rows),'failures':fail,'rows':rows},ensure_ascii=False,indent=2)+'\n');print(json.dumps(row,ensure_ascii=False),flush=True);ctx.close()
  finally:browser.close()
 print(json.dumps({'expected':8,'verified':len(rows),'failure_count':len(fail)},ensure_ascii=False));return (bool(fail) or len(rows)!=8) if not args.prefix else any(r['errors'] for r in rows if r['prefix']==('new/' if args.prefix=='new' else ''))
if __name__=='__main__':raise SystemExit(main())
