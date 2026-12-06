#!/usr/bin/env python3
"""Fail-closed formal-root acceptance. Never follows retirement redirects."""
from pathlib import Path
from urllib.parse import urlsplit,urljoin
import argparse,hashlib,json,re,subprocess,time
HOST='https://nav.example.com'
PREFIX='/'
RETIRED=('/new','/bookmarks/new','/gamelib/new')

def retired_ok(status,headers):
 return status==404 and not any(k.lower()=='location' for k in headers)

def retired_reference(value):
 p=urlsplit(value)
 if p.netloc and p.netloc!='nav.example.com':return False
 return any(p.path==v or p.path.startswith(v+'/') for v in RETIRED)

def generator_ok(value):
 m=re.fullmatch(r'zensical-(\d+)\.(\d+)\.(\d+)',value or '')
 return bool(m and tuple(map(int,m.groups()))>=(0,1,0))

def retired_cases():
 return [v+s for v in RETIRED for s in ['', '/', '/proxies/d/mihomo/', '/assets/stylesheets/main.css','?cutover=1','/assets/stylesheets/main.css?cutover=1']]

def fetch(path,origin=False):
 import requests
 if not origin:
  r=requests.get(HOST+path,allow_redirects=False,headers={'User-Agent':'Mozilla/5.0'},timeout=(10,60));return r.status_code,dict(r.headers),r.content
 p=subprocess.run(['curl','--silent','--show-error','--max-time','60','--resolve','nav.example.com:443:127.0.0.1','--dump-header','-','--url',HOST+path],capture_output=True,check=True,timeout=65)
 head,sep,body=p.stdout.partition(b'\r\n\r\n');lines=head.decode('iso-8859-1').splitlines();code=int(lines[0].split()[1]);headers=dict(x.split(':',1) for x in lines[1:] if ':' in x);return code,headers,body

def tree_check(root):
 root=Path(root);pages=sorted(root.rglob('*.html'));assert pages,'No HTML pages'
 row={'pages':len(pages),'bad_references':[],'bad_generators':[],'search_entries':0}
 for p in pages:
  text=p.read_text();rel=p.relative_to(root).as_posix()
  m=re.search(r'<meta name="generator" content="([^"]+)"',text)
  if not m or not generator_ok(m[1]):row['bad_generators'].append(rel)
  refs=re.findall(r'\b(?:href|src)=["\']([^"\']+)["\']',text)
  for v in refs:
   if retired_reference(v):row['bad_references'].append({'file':rel,'url':v})
 for filename in ['sitemap.xml','robots.txt','search.json']:
  p=root/filename;assert p.is_file(),filename+' missing';text=p.read_text()
  if filename=='search.json':
   parsed=json.loads(text);values=[item.get('location','') for item in parsed.get('items',parsed.get('docs',[]))]
  elif filename=='sitemap.xml':values=re.findall(r'<loc>(.*?)</loc>',text)
  else:values=re.findall(r'https?://[^\s<>]+',text)
  assert not any(retired_reference(v) for v in values),(filename,'retired preview URL reference')
 index=json.loads((root/'search.json').read_text())
 row['search_entries']=len(index.get('items',index.get('docs',[]))) if isinstance(index,dict) else len(index)
 assert row['search_entries']>0,'Empty official search index'
 assert not row['bad_generators'],row['bad_generators'][:8]
 assert not row['bad_references'],row['bad_references'][:8]
 assert not (root/'new').exists(),'Retired public tree must not be generated'
 return row

def public_check(root):
 rows=[]
 for rel in ['','about/','proxies/','proxies/d/clash-verge-rev/','imported/xs-xiaojiwo/','games/others/']:
  status,headers,body=fetch(PREFIX+rel);assert status==200,(rel,status)
  m=re.search(rb'<meta name="generator" content="([^"]+)"',body);assert m and generator_ok(m[1].decode()),(rel,'not upgraded')
  local=Path(root)/rel/'index.html';assert local.exists()
  # Font injection can change head; article bytes are a precise content boundary.
  def article(b):return re.findall(rb'<article\b[^>]*>.*?</article>',b,re.S)
  assert article(local.read_bytes())==article(body),(rel,'public article differs')
  rows.append({'path':PREFIX+rel,'status':status,'generator':m[1].decode(),'body_sha256':hashlib.sha256(body).hexdigest()})
 return rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--tree',type=Path);p.add_argument('--public',action='store_true');p.add_argument('--retired-origin',action='store_true');p.add_argument('--out',type=Path);a=p.parse_args();d={'started':time.time(),'success':False}
 if a.tree:d['tree']=tree_check(a.tree)
 if a.retired_origin or a.public:
  rows=[]
  for path in retired_cases():
   status,headers,body=fetch(path,origin=a.retired_origin);rows.append({'path':path,'status':status,'location':next((v for k,v in headers.items() if k.lower()=='location'),None)});assert retired_ok(status,headers),rows[-1]
  d['retired']=rows
 if a.public:
  assert a.tree;d['public']=public_check(a.tree)
 d.update(success=True,finished=time.time())
 if a.out:a.out.write_text(json.dumps(d,ensure_ascii=False,indent=2))
 print(json.dumps(d,ensure_ascii=False));return 0
if __name__=='__main__':raise SystemExit(main())
