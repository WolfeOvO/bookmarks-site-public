#!/usr/bin/env python3
"""Read-only candidate content parity from exact current public preview."""
from pathlib import Path
from collections import Counter
from urllib.parse import urljoin,urlsplit,urlunsplit,unquote
import hashlib,json,re,sys,time,argparse,os
from lxml import html
S=Path(os.environ.get('CUTOVER_ROOT','/srv/staging/bookmarks-single-cutover-current'))
LIVE=Path(os.environ.get('CUTOVER_REFERENCE','/srv/site/docs/bookmarks/new'))
REFERENCE_PREFIX=os.environ.get('CUTOVER_REFERENCE_PREFIX','/bookmarks/new/')
NEW=S/'source/zpreview-site'
SKIP={'headerlink','md-tags','md-content__button'}
def canon(value,base):
 u=urlsplit(urljoin(base,value));p=u.path
 if u.netloc=='docs.example.com' and (p=='/bookmarks/new' or p.startswith('/bookmarks/new/')):p='/bookmarks'+p[len('/bookmarks/new'):]
 return urlunsplit((u.scheme,u.netloc,p,u.query,u.fragment))
def facts(path,prefix,tree):
 text=path.read_text();rel=path.relative_to(tree).as_posix();base='https://docs.example.com'+prefix+(rel.removesuffix('index.html'))
 parts=re.findall(r'<article\b[^>]*>.*?</article\s*>',text,re.S|re.I);out={'text':'','links':[],'images':[],'headings':[],'ids':[]};words=[]
 for part in parts:
  root=html.fromstring(part)
  for e in list(root.iterdescendants()):
   if e.getparent() is not None and (e.tag in ['script','style','svg'] or set((e.get('class') or '').split())&SKIP):e.drop_tree()
  words.extend(root.itertext())
  for e in root.iter():
   if not isinstance(e.tag,str):continue
   if e.get('id'):out['ids'].append(e.get('id'))
   if e.tag=='a' and e.get('href'):out['links'].append(canon(e.get('href'),base))
   if e.tag=='img' and e.get('src'):out['images'].append(canon(e.get('src'),base))
   if e.tag in ['h1','h2','h3','h4','h5','h6']:out['headings'].append([e.tag,e.get('id',''),' '.join(' '.join(e.itertext()).split())])
 out['text']=' '.join(' '.join(words).split())
 for k in ['ids','links','images']:out[k]=sorted(out[k])
 return out

def verify():
 oldset={str(p.relative_to(LIVE)) for p in LIVE.rglob('*.html')};newset={str(p.relative_to(NEW)) for p in NEW.rglob('*.html')}
 report={'started':time.time(),'success':False,'expected':len(oldset),'processed':0,'missing':sorted(oldset-newset),'extra':sorted(newset-oldset),'failures':[],'rows':[]}
 assert oldset==newset,{'missing':report['missing'],'extra':report['extra']}
 for rel in sorted(oldset):
  # Tags listing differs across Zensical versions; still check all original page links.
  a=facts(LIVE/rel,REFERENCE_PREFIX,LIVE);b=facts(NEW/rel,'/bookmarks/',NEW)
  # Allow only the one raw-proven title/path correction, never broad normalizing.
  repair=S/'title-link-repair.json'
  if repair.exists() and rel=='archive/ausers/guide/index.html':
   evidence=json.loads(repair.read_text());assert evidence['success']
   bad='https://docs.example.com/bookmarks/archive/ausers/guide/v2rayNG "Vmess"/'
   good='https://docs.example.com/bookmarks/archive/ausers/guide/v2rayNG/'
   assert a['links'].count(bad)==1 and bad not in b['links'] and b['links'].count(good)==a['links'].count(good)+1
   a['links']=sorted(good if x==bad else x for x in a['links'])
   report.setdefault('proven_corrections',[]).append({'page':rel,'old':bad,'new':good,'evidence':str(repair)})
  diff=[k for k in a if a[k]!=b[k]];detail={}
  for key in diff:
   left,right=a[key],b[key]
   if isinstance(left,list):detail[key]={'missing':list((Counter(map(str,left))-Counter(map(str,right))).elements())[:12],'extra':list((Counter(map(str,right))-Counter(map(str,left))).elements())[:12]}
   else:
    i=next((i for i,(x,y) in enumerate(zip(left,right)) if x!=y),min(len(left),len(right)));detail[key]={'at':i,'old':left[max(0,i-120):i+500],'new':right[max(0,i-120):i+500]}
  if diff:report['failures'].append({'page':rel,'differences':detail})
  report['rows'].append({'page':rel,'equal':not diff});report['processed']+=1
  if report['processed']%100==0:(S/'content-parity.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
 report.update(success=not report['failures'],finished=time.time());(S/'content-parity.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
 print(json.dumps({k:v for k,v in report.items() if k not in ['rows','failures']}|{'failure_count':len(report['failures']),'failures':report['failures'][:5]},ensure_ascii=False),flush=True)
 return 0 if report['success'] else 1
if __name__=='__main__':raise SystemExit(verify())
