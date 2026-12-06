#!/usr/bin/env python3
"""Checkpointed public UI acceptance of every restored content type."""
from pathlib import Path
import argparse,json,time
from playwright.sync_api import sync_playwright

CASES=[
 ('archive/chonglangbiji/clients/233boy-sing-box/','[data-source-sidebar="legacy"]',['code.tar.gz','版本与下载','抓取快照']),
 ('archive/chonglangbiji/clients/','[data-source-sidebar="legacy"]',['生态分类','Clash','V2Ray']),
 ('archive/vpsknow/ip-check/','[data-source-sidebar="legacy"]',['检测前的硬规则','代理前后各测一次']),
 ('archive/overoutes/protocols/traditional/','[data-source-semantics]',['原站图形与辅助说明']),
 ('archive/xszn/software/system/','[data-source-sidebar="vitepress"]',['苹果操作系统','浏览器扩展','命令行界面','索引目录','网页端']),
 ('archive/ausers/guide/kitsunebi/','article',['Kitsunebi','导入节点','相同方式共享']),
 ('imported/rc-college/','article',['000-总类','900-历史地理','驾驶证','哲学自学指南']),
 ('imported/xs-xiaojiwo/','article',['原来源遗漏补充']),
 ('more/itcxy/','article',['原来源遗漏补充']),
 ('imported/rc-list/','article',['原来源遗漏补充'])]
WIDTHS=[(1440,1000),(1024,900),(820,1000),(390,844)]


def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--width',type=int,choices=[w for w,h in WIDTHS]);ap.add_argument('--prefix',choices=['main','new']);args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
 path=args.out/'report.json';previous=json.loads(path.read_text()) if path.exists() else {'rows':[],'failures':[]};by={(r['prefix'],r['width'],r['path']):r for r in previous['rows']}
 expected={(pre,w,case[0]) for pre in ['','new/'] for w,h in WIDTHS for case in CASES}
 rows=[]
 with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows'])
  try:
   for pre in ['','new/']:
    if args.prefix and pre!=('new/' if args.prefix=='new' else ''):continue
    for width,height in WIDTHS:
     if args.width and args.width!=width:continue
     c=b.new_context(viewport={'width':width,'height':height},reduced_motion='reduce',color_scheme='dark' if width==390 else 'light');pg=c.new_page();c.new_cdp_session(pg).send('Emulation.setFocusEmulationEnabled',{'enabled':True})
     for target,selector,must in CASES:
      key=(pre,width,target)
      if key in by and not by[key].get('failures'):continue
      row={'prefix':pre,'width':width,'path':target,'failures':[]};errors=[]
      def onerror(e):errors.append(str(e))
      pg.on('pageerror',onerror)
      try:
       url='https://docs.example.com/bookmarks/'+pre+target+'?restored-full-ui=20261106';response=pg.goto(url,wait_until='domcontentloaded',timeout=60000);pg.wait_for_selector('article.md-content__inner',timeout=20000)
       pg.evaluate('()=>document.querySelectorAll("details[data-source-sidebar],details[data-source-semantics]").forEach(n=>n.open=true)');block=pg.locator(selector).first;block.wait_for(state='visible',timeout=15000)
       block.scroll_into_view_if_needed();pg.wait_for_timeout(400)
       facts=pg.evaluate('''s=>{const b=document.querySelector(s),a=document.querySelector('article.md-content__inner');return {h1:a.querySelector('h1')?.textContent.trim(),text:b.textContent,visible:b.getBoundingClientRect().height>25,svg:b.querySelectorAll('svg').length,links:b.querySelectorAll('a[href]').length,tableRows:b.querySelectorAll('tbody tr').length,overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,details:a.querySelectorAll('[data-source-sidebar],[data-source-semantics]').length,tocTargets:[...document.querySelectorAll('.md-sidebar--secondary a[href]')].map(a=>a.hash)}}''',selector)
       missing=[term for term in must if term not in facts['text']]
       if response.status!=200 or not facts['visible'] or facts['overflow']>0 or missing or errors:row['failures'].append({'status':response.status,'missing_text':missing,'overflow':facts['overflow'],'visible':facts['visible'],'errors':errors})
       row.update(url=url,status=response.status,facts={k:v for k,v in facts.items() if k!='text'},body_checked_sha256=__import__('hashlib').sha256(facts['text'].encode()).hexdigest(),errors=errors)
       if width in (1440,390):pg.screenshot(path=str(args.out/((pre.strip('/') or 'main')+'-'+str(width)+'-'+target.strip('/').replace('/','-')+'.png')))
      except Exception as exc:row['failures'].append({'error':str(exc)[:1800]})
      by[key]=row;pg.remove_listener('pageerror',onerror)
      failures=[r for r in by.values() if r.get('failures')];path.write_text(json.dumps({'expected':len(expected),'verified':len(by),'failures':failures,'rows':list(by.values())},ensure_ascii=False,indent=2)+'\n');print(json.dumps({'prefix':pre,'width':width,'path':target,'failures':row['failures']},ensure_ascii=False),flush=True)
     c.close()
  finally:b.close()
 missing=expected-set(by);failures=[r for r in by.values() if r.get('failures')]
 result={'expected':len(expected),'verified':len(by),'failures':failures,'missing':list(missing),'rows':list(by.values())};path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False),flush=True)
 return bool(failures) or (bool(missing) and not (args.prefix or args.width))


if __name__=='__main__':raise SystemExit(main())
