#!/usr/bin/env python3
"""Read actual built articles against the source-restoration evidence ledgers."""
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urlunsplit
from collections import defaultdict
import argparse,fcntl,hashlib,json,re,sys
from lxml import html
from bs4 import BeautifulSoup,Comment
sys.path.insert(0,'/srv/site-archive/tools')
from source_sidebar import ad_reason,navigation,UNSAFE
ROOT=Path('/srv/bookmarks/mkdocs');WORK=Path('/srv/bookmarks/upstream/sidebar-audit');DOCS=ROOT/'docs'


def output_route(source):
 p=Path(source)
 return (p.parent.as_posix()+'/' if p.parent!=Path('.') else '') if p.name=='index.md' else p.with_suffix('').as_posix()+'/'

def identity(url):
 # Only URL-host case is insensitive. Do not change path/query/fragment spelling.
 p=urlsplit(url);return (p.scheme.lower(),p.netloc.lower(),p.path,p.query,p.fragment)

def fragment_text_evidence(source_html,rendered_text):
 soup=BeautifulSoup(source_html,'lxml');excluded=[]
 for node in list(soup.select('*')):
  if node.parent is not None and ad_reason(node):
   excluded.append({'reason':ad_reason(node),'text':node.get_text(' ',strip=True)[:180]});node.decompose()
 for node in soup.select(UNSAFE):
  excluded.append({'reason':'unsafe or interactive source control','text':node.get_text(' ',strip=True)[:180]});node.decompose()
 for node in list(soup.select('nav,ul,ol')):
  if node.parent is not None and navigation(node):
   excluded.append({'reason':navigation(node),'text':node.get_text(' ',strip=True)[:180]});node.decompose()
 compact=lambda s:re.sub(r'\s+|\u200b','',s)
 body=compact(rendered_text)
 values=[compact(str(t)) for t in soup.find_all(string=True) if not isinstance(t,Comment) and t.parent.name not in ['svg','path','title'] and compact(str(t))]
 return {'checked_nodes':len(values),'missing':[v for v in values if v not in body],'explicit_exclusions':excluded}

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
 lock=(ROOT/'.build.lock').open('a');fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
 candidates=[]
 for name in ['chonglangbiji','vpsknow']:candidates.extend(json.loads((WORK/'legacy'/name/'candidates.json').read_text()))
 ledger=json.loads((WORK/'imported-final/url-dispositions-466.json').read_text());source_routes={}
 for p in (DOCS/'archive').rglob('*.md'):
  match=re.search(r'^source_url:\s*(.+)$',p.read_text(),re.M)
  if match:source_routes[output_route(p.relative_to(DOCS))]=match[1].strip().strip('"')
 report={'builds':{},'failures':[]}
 for prefix,tree in [('',ROOT/'site'),('new/',ROOT/'zpreview-site')]:
  base='https://docs.example.com/bookmarks/'+prefix;cached={};rows=[];fail=[];ownpath=urlsplit(base).path
  def article(source):
   source=str(source)
   if source not in cached:
    route=output_route(source);p=tree/route/'index.html';raw=p.read_bytes();doc=html.fromstring(raw.decode('utf-8'));articles=doc.xpath('//article[contains(concat(" ",normalize-space(@class)," ")," md-content__inner ")]');assert len(articles)==1,(str(p),'content article missing')
    art=articles[0];raw_links=set(art.xpath('.//a[@href]/@href'));resolved=set()
    for u in raw_links:
     absolute=urljoin(base+route,u);parts=urlsplit(absolute)
     if parts.netloc=='docs.example.com' and parts.path.startswith(ownpath):
      local=parts.path[len(ownpath):]
      if local in source_routes:
       original=urlsplit(source_routes[local]);absolute=urlunsplit((original.scheme,original.netloc,original.path,parts.query or original.query,parts.fragment))
     resolved.add(identity(absolute))
    cached[source]=(art,raw_links,resolved,hashlib.sha256(raw).hexdigest())
   return cached[source]
  for c in candidates:
   rel=Path(c['target_markdown']).relative_to(DOCS).as_posix();art,raw_links,resolved,sha=article(rel);missing=[e['url'] for e in c['missing_links'] if identity(e['url']) not in resolved]
   text_check=fragment_text_evidence(Path(c['html']).read_text(),''.join(art.itertext()))
   row={'type':'legacy_fragment','id':c['id'],'path':rel,'expected_link_occurrences':len(c['missing_links']),'missing':missing,'source_text_evidence':text_check};rows.append(row)
   if missing or text_check['missing']:fail.append(row)
  imported_sources={e['targetpage'] for e in ledger};all_imported_links=set()
  for rel in imported_sources:all_imported_links.update(article(rel)[1])
  for i,e in enumerate(ledger):
   values=all_imported_links if e['decision']=='covered_exact_or_canonical' else article(e['targetpage'])[1];missing=[] if e['renderedhref'] in values else [e['renderedhref']]
   row={'type':'imported_link','index':i,'path':e['targetpage'],'decision':e['decision'],'missing':missing};rows.append(row)
   if missing:fail.append(row)
  iconrows=[]
  for p in (DOCS/'archive/xszn').rglob('*.md'):
   if 'data-source-sidebar="vitepress"' not in p.read_text():continue
   art,*_=article(p.relative_to(DOCS));nodes=art.xpath('.//*[@data-source-sidebar="vitepress"]');svg=sum(len(n.xpath('.//svg')) for n in nodes);text=' '.join(''.join(n.itertext()) for n in nodes);wanted=['苹果操作系统','浏览器扩展','命令行界面','索引目录','网页端'];missing=[v for v in wanted if v not in text]
   row={'path':p.relative_to(DOCS).as_posix(),'svg':svg,'missing':missing};iconrows.append(row)
   if len(nodes)!=1 or svg!=5 or missing:fail.append({'type':'icon_legend',**row})
  if len(iconrows)!=10:fail.append({'type':'icon_legend_page_count','expected':10,'actual':len(iconrows)})
  art,*_=article('archive/ausers/guide/kitsunebi/index.md');text=''.join(art.itertext());missing=[v for v in ['Kitsunebi','导入节点','相同方式共享'] if v not in text]
  if missing:fail.append({'type':'new_tutorial','missing':missing})
  name=prefix.rstrip('/') or 'main';result={'expected_legacy_fragments':795,'verified_legacy_fragments':sum(r['type']=='legacy_fragment' for r in rows),'expected_imported_links':466,'verified_imported_links':sum(r['type']=='imported_link' for r in rows),'icon_pages':iconrows,'parsed_articles':len(cached),'failures':fail,'rows':rows};report['builds'][name]=result
  if fail:report['failures'].append(name)
 args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'builds':{k:{f:v for f,v in d.items() if f not in ['rows','icon_pages','failures']}|{'failure_count':len(d['failures']),'icon_pages':len(d['icon_pages'])} for k,d in report['builds'].items()},'failures':report['failures']},ensure_ascii=False));return bool(report['failures'])

if __name__=='__main__':raise SystemExit(main())
