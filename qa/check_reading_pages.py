#!/usr/bin/env python3
"""Acceptance on native reading pages: desktop/phone together, no fake API data."""
import argparse,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright

PATHS=['','proxies-index/','imported/xs-skyi/','archive/chonglangbiji/scenarios/ssh-over-proxy/','about/','maps/guide/']

FACTS='''() => {
 const a=document.querySelector('article.md-content__inner');
 const source=a?.querySelector('.bmk-source');const meta=a?.querySelector('.bmk-entry-meta');
 const style=e=>{if(!e)return null;let s=getComputedStyle(e);return {size:parseFloat(s.fontSize),line:parseFloat(s.lineHeight),color:s.color,bg:s.backgroundColor,family:s.fontFamily,display:s.display}};
 let doc=document.documentElement;
 return {h1:a?.querySelector('h1')?.textContent.trim(),width:innerWidth,docWidth:doc.scrollWidth,clientWidth:doc.clientWidth,
  body:style(a),h2:style(a?.querySelector('h2')),source:style(source),meta:style(meta),
  sourceCount:a?.querySelectorAll('.bmk-source').length||0,metadataCount:a?.querySelectorAll('.bmk-entry-meta').length||0,
  sourceLinks:source?[...source.querySelectorAll('a')].map(x=>({text:x.textContent,url:x.getAttribute('href')})):[],
  rawFormatting:a?[...a.querySelectorAll('p')].filter(x=>/^(!!! |\\?\\?\\? )/.test(x.textContent.trim())).length:0,
  definitions:a?.querySelectorAll('dl>dt').length||0,details:a?.querySelectorAll('details').length||0,
  links:a?.querySelectorAll('a[href]').length||0,nestedLists:a?.querySelectorAll('li>ul').length||0,
  codeMetadata:a?[...a.querySelectorAll('li code')].filter(x=>/^<.* · .*?>$/.test(x.textContent)).length:0,
  containers:a?[...a.querySelectorAll('.bmk-source,.bmk-entry-meta')].filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>({cls:x.className,extra:x.scrollWidth-x.clientWidth})):[],
  activePanel:document.body.dataset.mdColorScheme,
  contentLength:a?.textContent.length||0,
  css:[...document.querySelectorAll('link[rel=stylesheet]')].map(x=>x.href).filter(x=>/extra/.test(x)),
  generator:document.querySelector('meta[name=generator]')?.content
 };
}'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--out',required=True,type=Path);p.add_argument('--paths',nargs='*');args=p.parse_args()
 args.out.mkdir(parents=True,exist_ok=True);rows=[];failures=[];paths=args.paths if args.paths else PATHS
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows'])
  try:
   for prefix in ['','new/']:
    for w,h in [(1440,900),(1024,900),(820,1000),(390,844)]:
     context=browser.new_context(viewport={'width':w,'height':h},color_scheme='dark' if w==390 else 'light',reduced_motion='reduce')
     page=context.new_page();cdp=context.new_cdp_session(page);cdp.send('Emulation.setFocusEmulationEnabled',{'enabled':True})
     for path in paths:
      errors=[];handler=lambda e,sink=errors:sink.append(str(e));page.on('pageerror',handler)
      url=args.base.rstrip('/')+'/'+prefix+path+'?reading-qa=final'
      r=page.goto(url,wait_until='domcontentloaded',timeout=45000);page.wait_for_selector('article.md-content__inner h1',timeout=10000)
      page.wait_for_timeout(400);row=page.evaluate(FACTS);row.update(prefix=prefix,path=path,http=r.status,errors=errors.copy())
      if r.status!=200 or row['docWidth']>row['clientWidth'] or errors or row['rawFormatting'] or row['containers']:
       failures.append({'prefix':prefix,'path':path,'width':w,'cause':'status/overflow/js/markup','facts':row})
      if row['body']['size']<15.5:failures.append({'prefix':prefix,'path':path,'width':w,'cause':'body font below 16px'})
      if path in ['imported/xs-skyi/','archive/chonglangbiji/scenarios/ssh-over-proxy/'] and not row['sourceCount']:
       failures.append({'prefix':prefix,'path':path,'width':w,'cause':'missing semantic source'})
      if path=='proxies-index/' and (row['metadataCount']!=256 or row['codeMetadata']):
       failures.append({'prefix':prefix,'path':path,'width':w,'cause':'metadata not formatted'})
      if path=='about/' and row['definitions']<3:
       failures.append({'prefix':prefix,'path':path,'width':w,'cause':'missing native definitions'})
      if w in [1440,390]:
       page.screenshot(path=str(args.out/f'{"new" if prefix else "main"}-{w}-{path.strip("/").replace("/","-") or "home"}.png'))
      rows.append(row);(args.out/'report.json').write_text(json.dumps({'rows':rows,'failures':failures},ensure_ascii=False,indent=2))
      print(json.dumps({'prefix':prefix,'path':path,'width':w,'status':r.status,'font':row['body']['size'],'overflow':max(0,row['docWidth']-row['clientWidth']),'source':row['sourceCount'],'meta':row['metadataCount'],'errors':errors},ensure_ascii=False),flush=True)
      page.remove_listener('pageerror',handler)
     context.close()
  finally:browser.close()
 print(json.dumps({'cases':len(rows),'failures':len(failures)},ensure_ascii=False));raise SystemExit(bool(failures))

if __name__=='__main__':main()
