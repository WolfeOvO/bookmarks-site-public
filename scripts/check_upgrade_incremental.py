#!/usr/bin/env python3
"""Bounded browser acceptance: fresh Chromium per real page/interaction."""
from pathlib import Path
from http.server import ThreadingHTTPServer
import importlib.util,json,threading,time,subprocess,os,sys
from playwright.sync_api import sync_playwright
import os
S=Path(os.environ.get('CUTOVER_ROOT','/srv/staging/bookmarks-single-cutover-current'))
P=Path(__file__).with_name('check_upgrade_browser.py') if Path(__file__).name=='check_upgrade_incremental.py' else S/'check_browser.py'
spec=importlib.util.spec_from_file_location('helpers',P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
OUT=S/('qa-'+m.a.mode);OUT.mkdir(exist_ok=True)
TASKS=['home','content','about','archive','search','menu']
def main():
 server=None
 if m.a.mode=='candidate':
  server=ThreadingHTTPServer(('127.0.0.1',0),m.Handler);threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
 else:base='https://docs.example.com'
 path=OUT/f'{m.a.width}-incremental.json';data=json.loads(path.read_text()) if path.exists() else {'rows':[],'success':False};rows=data['rows']
 done={(r['scheme'],r['task']) for r in rows if r.get('success')}
 def save():path.write_text(json.dumps({'rows':rows,'success':len(done)==12,'count':len(done)},ensure_ascii=False,indent=2))
 with sync_playwright() as pw:
  for scheme in ['light','dark']:
   for task in TASKS:
    if (scheme,task) in done:continue
    row={'width':m.a.width,'scheme':scheme,'task':task,'success':False,'started':time.time(),'errors':[]};print('BROWSER_START',m.a.mode,m.a.width,scheme,task,flush=True)
    b=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
    c=b.new_context(viewport={'width':m.a.width,'height':900},color_scheme=scheme,reduced_motion='reduce');pg=c.new_page();pg.set_default_timeout(45000);pg.on('pageerror',lambda e:row['errors'].append(str(e)))
    try:
     if task in ['home','content','about','archive']:
      rel={'home':'','content':'imported/xs-xiaojiwo/','about':'about/','archive':'archive/'}[task];r=pg.goto(base+'/bookmarks/'+rel,wait_until='domcontentloaded',timeout=60000);pg.bring_to_front();pg.wait_for_timeout(350)
      row['geom']=m.geom(pg);assert r.status==200 and row['geom']['generator']==m.EXPECTED_GENERATOR and row['geom']['overflow']<=1 and row['geom']['article']>0 and not row['geom']['retired'],row['geom']
      if task=='content':
       text=pg.locator('article').inner_text();assert '找书笔记' in text and 'AI导航' in text and not any(x in text for x in ['原来源遗漏补充','原始索引','缓存文件名'])
      if task in ['home','content']:
       pg.screenshot(path=str(OUT/f'{task}-{m.a.width}-{scheme}.png'));row['screenshot']=str(OUT/f'{task}-{m.a.width}-{scheme}.png')
     elif task=='search':row['search']=m.check_search(pg,base)
     else:row['menu']=m.check_menu(pg,base)
     assert not row['errors'],row['errors'];row['success']=True;done.add((scheme,task))
    except Exception as e:row['error']=type(e).__name__+': '+str(e)
    finally:
     row['finished']=time.time();rows=[x for x in rows if (x['scheme'],x['task'])!=(scheme,task)];rows.append(row);save();print('BROWSER_FINISH',json.dumps({k:v for k,v in row.items() if k in ['width','scheme','task','success','error']},ensure_ascii=False),flush=True);c.close();b.close()
    if not row['success']:raise RuntimeError(row['error'])
 if server:server.shutdown()
 assert len(done)==12
 # Compatibility summary requires both schemes with full real interactions.
 summary=[]
 for scheme in ['light','dark']:
  rs=[r for r in rows if r['scheme']==scheme];assert len(rs)==6 and all(r['success'] for r in rs)
  summary.append({'width':m.a.width,'scheme':scheme,'success':True,'pages':[r['geom'] for r in rs if 'geom' in r],'search':next(r['search'] for r in rs if 'search' in r),'menu':next(r['menu'] for r in rs if 'menu' in r)})
 (OUT/f'{m.a.width}.json').write_text(json.dumps({'rows':summary,'success':True,'count':2},ensure_ascii=False,indent=2));print('VIEWPORT_VERIFIED',m.a.mode,m.a.width,flush=True)
if __name__=='__main__':main()
