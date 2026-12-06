#!/usr/bin/env python3
"""Formal-prefix candidate/public browser regression; incremental evidence."""
from pathlib import Path
from urllib.parse import urlsplit,urljoin,unquote
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import argparse,json,subprocess,time,threading,urllib.request,sys,hashlib,os
S=Path(os.environ.get('CUTOVER_ROOT','/srv/staging/bookmarks-single-cutover-current'));TREE=S/'source/zpreview-site'
EXPECTED_GENERATOR=os.environ.get('CUTOVER_GENERATOR','zensical-0.1.0')
P=argparse.ArgumentParser();P.add_argument('--mode',choices=['candidate','public'],required=True);P.add_argument('--width',type=int,required=True);a=P.parse_args()
OUT=S/('qa-'+a.mode);OUT.mkdir(exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
 def translate_path(self,path):
  path=unquote(urlsplit(path).path)
  if path.startswith('/bookmarks/'):
   target=(TREE/path[len('/bookmarks/'):]).resolve()
   if target.is_relative_to(TREE.resolve()):return str(target)
  return str(S/'absent-path')
 def do_GET(self):
  if self.path.startswith('/fleet-fonts/'):
   target=(Path('/srv/site/fleet-fonts')/unquote(urlsplit(self.path).path[len('/fleet-fonts/'):])).resolve()
   if not target.is_relative_to(Path('/srv/site/fleet-fonts').resolve()) or not target.is_file():self.send_error(404);return
   data=target.read_bytes();self.send_response(200);self.send_header('Content-Type',self.guess_type(str(target)));self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
  elif self.path.startswith('/api/'):
   try:
    req=urllib.request.Request('https://docs.example.com'+self.path,headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req,timeout=45) as r:
     data=r.read();self.send_response(r.status);self.send_header('Content-Type',r.headers.get('Content-Type','application/octet-stream'));self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
   except Exception:self.send_error(502)
  elif urlsplit(self.path).path.startswith('/bookmarks/') and (urlsplit(self.path).path.endswith('/') or urlsplit(self.path).path.endswith('.html')):
   target=Path(self.translate_path(self.path))
   if target.is_dir():target=target/'index.html'
   if not target.is_file():self.send_error(404);return
   text=target.read_text().replace('</head>','<link rel="stylesheet" href="/fleet-fonts/plex.css?v=20261102d"><script src="/fleet-fonts/plex-lang.js?v=20261102d" defer></script></head>')
   data=text.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
  else:super().do_GET()
 def log_message(self,*args):pass

def geom(page):
 return page.evaluate('''() => ({url:location.href,width:innerWidth,overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth,generator:document.querySelector('meta[name=generator]')?.content,article:document.querySelector('article')?.innerText.trim().length||0,active:[...document.querySelectorAll('.md-nav__link--active')].map(e=>e.href),retired:[...document.querySelectorAll('a[href],script[src],link[href]')].map(e=>e.href||e.src).filter(u=>/^https?:/.test(u)&&new URL(u).host===location.host&&/^\\/(bookmarks|gamelib)\\/new(?:\\/|$)/.test(new URL(u).pathname)),font:getComputedStyle(document.body).fontFamily})''')

def search_state(page):
 return page.evaluate('''() => {const s=[...document.querySelectorAll('*')].map(e=>e.shadowRoot).find(r=>r?.querySelector('dialog'));return {open:!!s?.querySelector('dialog')?.open,query:s?.querySelector('input')?.value,links:[...(s?.querySelectorAll('a[href]')||[])].slice(0,6).map(e=>({text:e.textContent,href:e.href}))}}''')

def check_search(page,base):
 page.goto(base+'/bookmarks/',wait_until='domcontentloaded',timeout=90000)
 button=page.locator('.md-search__button');label=page.locator('label[for=__search]')
 (button if button.is_visible() else label).click()
 inp=page.get_by_role('combobox',name='Search',exact=True);inp.wait_for(state='visible')
 result=[];old=''
 for query in ['Shadowrocket','代理']:
  inp.fill(query)
  page.wait_for_function('''v=>{const s=[...document.querySelectorAll('*')].map(e=>e.shadowRoot).find(r=>r?.querySelector('dialog'));const x=s?.querySelector('a[href]');return !!x&&s.querySelector('input')?.value===v.q&&x.textContent.toLowerCase().includes(v.q.toLowerCase())&&x.textContent!==v.old}''',arg={'q':query,'old':old},timeout=90000)
  state=search_state(page);assert state['links'],state;assert all('/bookmarks/new' not in x['href'] for x in state['links']);old=state['links'][0]['text'];result.append(state)
 page.screenshot(path=str(OUT/f'search-{a.width}-{page.locator("body").get_attribute("data-md-color-scheme")}.png'))
 target=search_state(page)['links'][0]['href'];page.locator('dialog[open] a[href]').first.click()
 page.wait_for_url(lambda u:urlsplit(u).path==urlsplit(target).path,timeout=60000)
 assert geom(page)['article']>0
 return {'queries':result,'clicked':target,'actual':page.url}

def check_menu(page,base):
 page.goto(base+'/bookmarks/proxies/d/clash-verge-rev/',wait_until='domcontentloaded',timeout=90000)
 # API response may legitimately rate-limit; record it rather than fabricate packages.
 page.wait_for_function("document.querySelector('.dl-opts__btn') || /(?:GitHub.*额度|额度.*GitHub|前往 GitHub 官网)/.test(document.querySelector('article')?.textContent||'')",timeout=90000)
 buttons=page.locator('.dl-opts__btn')
 if not buttons.count():
  text=page.locator('article').inner_text();assert 'GitHub' in text and ('额度' in text or '官网' in text),text[:800]
  return {'rate_limited':True,'text':text[:800]}
 button=buttons.first;button.scroll_into_view_if_needed();button.click();page.wait_for_timeout(250)
 data=button.evaluate('''e=>{const host=e.closest('.dl-opts'),m=host.querySelector('[popover],.dl-opts__menu'),r=m.getBoundingClientRect();return {expanded:e.getAttribute('aria-expanded'),popover:m.matches(':popover-open'),rect:{x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height},items:[...m.querySelectorAll('a[href]')].map(a=>({href:a.href,text:a.textContent})),html:host.outerHTML.slice(0,1500)}}''')
 assert data['popover'] or data['expanded']=='true',data
 assert data['rect']['x']>=0 and data['rect']['right']<=a.width+1,data
 assert len(data['items'])==2,data
 assert any(x['href'].startswith('https://github.com/') for x in data['items']) and any(x['href'].startswith('https://ghfast.top/') for x in data['items']),data
 button.click();page.wait_for_timeout(180)
 assert button.get_attribute('aria-expanded')=='false'
 return data

def main():
 server=None
 if a.mode=='candidate':
  server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
 else:base='https://docs.example.com'
 rows=[]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--renderer-process-limit=1','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
  try:
   for scheme in ['light','dark']:
    context=browser.new_context(viewport={'width':a.width,'height':900},color_scheme=scheme,reduced_motion='reduce')
    page=context.new_page();page.set_default_timeout(60000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    row={'mode':a.mode,'width':a.width,'scheme':scheme,'success':False,'pages':[]}
    try:
     for path in ['/bookmarks/','/bookmarks/imported/xs-xiaojiwo/','/bookmarks/about/','/bookmarks/archive/']:
      r=page.goto(base+path,wait_until='domcontentloaded',timeout=90000);assert r.status==200,(path,r.status)
      page.bring_to_front();page.evaluate('(s)=>document.body.dataset.mdColorScheme=s','slate' if scheme=='dark' else 'default')
      page.wait_for_timeout(350);data=geom(page)
      assert data['width']==a.width and data['overflow']<=1 and data['article']>0,data
      assert data['generator']==EXPECTED_GENERATOR and not data['retired'],data
      if path.endswith('xs-xiaojiwo/'):
       text=page.locator('article').inner_text();assert '找书笔记' in text and 'AI导航' in text
       assert not any(x in text for x in ['原来源遗漏补充','原始索引','缓存文件名'])
      row['pages'].append(data)
      if path=='/bookmarks/':page.screenshot(path=str(OUT/f'home-{a.width}-{scheme}.png'))
     row['search']=check_search(page,base)
     row['menu']=check_menu(page,base)
     row['errors']=errors;assert not errors,errors
     row['success']=True
    except Exception as e:row['error']=str(e);row['errors']=errors
    finally:
     rows.append(row);(OUT/f'{a.width}.json').write_text(json.dumps({'rows':rows,'success':all(x['success'] for x in rows),'count':len(rows)},ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in row.items() if k in ['mode','width','scheme','success','error']},ensure_ascii=False),flush=True);context.close()
  finally:browser.close()
 if server:server.shutdown()
 assert len(rows)==2 and all(x['success'] for x in rows),[x.get('error') for x in rows if not x['success']]
if __name__=='__main__':main()
