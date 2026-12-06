"""Offline, raw-derived supplement. No audit snapshot dependency or writes.
Call supplement(relative_name, generated_markdown, source_dir).
source_dir normally import-src; more sources default to its sibling quark-bookmarks
or source_dir/more or source_dir itself (first existing exact filename).
"""
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urljoin
import hashlib,json,re
from bs4 import BeautifulSoup
from markdownify import markdownify
from functools import lru_cache
START='<!-- raw-source-supplement:start -->'
END='<!-- raw-source-supplement:end -->'
SLUGS=dict(zip('产品运营 新闻资讯 资源搜索 在线工具 在线办公 哲学心理 社会科学 英语学习 自然科学 科技数码 软件开发 平面设计 电影艺术 音乐视频 娱乐休闲 文学知识 生活频道'.split(),'product news search tools office philosophy social english science tech dev design film music fun literature life'.split()))
MORE={'axu':'阿虚同学储物间全站书签.html','itcxy':'我的书签全站书签.html','douban':'豆瓣网络资源局书签付费版.html','tuou':'图欧君的收藏夹（网站收藏）.pdf','tuostudy':'超3千TB全网资源汇总_优质云盘学习资源导航站.html'}
def valid_url(u):
 try:
  p=urlsplit(u)
  return p.scheme.lower() in ('http','https') and bool(p.hostname) and p.username is None and p.password is None and not any(c in u for c in '\r\n\x00')
 except ValueError:return False
def key(u):
 # URL spelling (including trailing slash/query/fragment) is source content.
 return u.strip()
def urls(text):
 return {m.group(1) or m.group(2) for m in re.finditer(r'\]\((?:<([^>]+)>|([^\s)]+))\)',text)}
def norm(s):return re.sub(r'\s+','',s).translate(str.maketrans('','','「」“”'))
def index_css(soup):
 for parent in [soup,*soup.find_all(True)]:
  counts={}
  for child in parent.find_all(True,recursive=False):
   counts[child.name]=counts.get(child.name,0)+1
   child.__dict__['_supp_nth']=counts[child.name]
def css(node):
 parts=[]
 while getattr(node,'name',None) and node.name!='[document]':
  parent=node.parent;idx=node.__dict__.get('_supp_nth')
  if idx is None:
   peers=parent.find_all(node.name,recursive=False) if parent else [node]
   idx=next((i for i,n in enumerate(peers,1) if n is node),1)
  parts.append(f'{node.name}:nth-of-type({idx})');node=parent
 return ' > '.join(reversed(parts))
def link(label,u):
 label=label.replace('\\','\\\\').replace('[','\\[').replace(']','\\]').replace('\n',' ')
 return '['+label+'](<'+u+'>)'
def strip_owned(text):
 return re.sub(r'\n*'+re.escape(START)+r'.*?'+re.escape(END)+r'\n?', '',text,flags=re.S)
def sources(relative_name,source_dir):
 """Return raw-derived evidence units: entries, categories, scoped blocks."""
 src=Path(source_dir);slug=Path(relative_name).stem;out=[]
 def unit(path,url,selector):
  d={'source':str(path),'sourceurl':url,'raw_selector':selector,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'entries':[],'categories':[],'blocks':[]};out.append(d);return d
 def htmlscope(path,url,raw,xs=False,topics=False):
  soup=BeautifulSoup(raw,'lxml');index_css(soup)
  root=(next((d for d in soup.select('div.content') if d.find('details')),soup.body or soup) if xs else soup.select_one('.article-content,.content_post') or soup.find('article') or soup)
  scope=(root.select_one('.tab-group') or root) if not xs else root
  d=unit(path,url,css(scope))
  for a in scope.select('a[href]'):
   href=a['href'];u=href if valid_url(href) else urljoin(url,href)
   if not valid_url(u) or href.startswith(('#','javascript:','data:','mailto:','tel:')):continue
   title=a.get_text(' ',strip=True)
   img=a.find('img')
   if not title and img:title=img.get('alt','').strip()
   if not title:title=a.get('title','').strip() or (a.parent.get_text(' ',strip=True) if a.parent else '') or href
   d['entries'].append({'title':title,'url':u,'sourcehref':href,'selector':css(a),'kind':'image' if re.search(r'\.(png|jpe?g|gif|webp|svg)(?:[?#]|$)',u,re.I) else 'link'})
  # Images are references only; never download or embed.
  for im in scope.select('img[src]'):
   u=urljoin(url,im['src'])
   if valid_url(u):d['entries'].append({'title':im.get('alt','').strip() or im.parent.get_text(' ',strip=True) or im['src'],'url':u,'sourcehref':im['src'],'selector':css(im),'kind':'image'})
  if xs:
   d['categories']=[(css(s),s.get_text(' ',strip=True)) for s in scope.select('summary .clickable-title')]
  else:
   d['categories']=[(css(s),s.get('title')) for s in scope.select('section[title]')]
   if not d['categories']:d['categories']=[(css(h),h.get_text(' ',strip=True)) for h in scope.select('h2,h3') if h.get_text(' ',strip=True) not in ('最后','目录','导读')]
  for x in scope.select('p,h2,h3,h4,blockquote,td,th'):
   if x.find_parent(['script','style','ol','blockquote','p','td','th']) or (xs and x.find_parent('summary')):continue
   if not x.get_text(' ',strip=True):continue
   if x.get_text(' ',strip=True) in ('最后','目录','导读'):continue
   if topics:
    if not scope.find('table'):continue
    if x.name=='p':
     nxt=x.find_next_sibling();hops=0
     while nxt is not None and nxt.name not in ['table','h2','h3'] and hops<3:nxt=nxt.find_next_sibling();hops+=1
     if nxt is None or (nxt.name!='table' and not nxt.find('table')):continue
   clone=BeautifulSoup(str(x),'lxml')
   for z in clone.select('script,style,img,input,button'):z.decompose()
   for a in clone.select('a[href]'):
    u=urljoin(url,a['href'])
    if valid_url(u):a['href']=u
    else:a.unwrap()
   md=markdownify(str(clone),heading_style='ATX').strip()
   if md:d['blocks'].append({'selector':css(x),'text':x.get_text(' ',strip=True),'markdown':md,'fragment_sha256':hashlib.sha256(str(x).encode()).hexdigest()})
  return d
 if slug.startswith('xs-'):
  user=slug[3:];index=src/f'xiaoshuai/pages_{user}.json'
  if not index.exists():return out
  d=unit(index,f'https://xiaoshuai.site/api/public/user/{user}/rendered-pages','$[*]')
  for i,p in enumerate(json.loads(index.read_text())):
   if not p.get('is_public',True):continue
   page_url=p.get('url')
   if page_url and valid_url(page_url):
    d['entries'].append({'title':p['title'],'url':page_url,'sourcehref':page_url,'selector':f'$[{i}]','kind':'link'})
   if p['page_type']!='bookmark':continue
   path=src/f"xiaoshuai/html/{user}__{p['page_id']}.html"
   if not path.exists():raise FileNotFoundError(path)
   htmlscope(path,page_url if page_url and valid_url(page_url) else d['sourceurl'],json.loads(path.read_text())['html_content'],xs=True)
 elif slug.startswith('rc-bm-'):
  path=src/'runningcheese/rc_tree.json'
  for i,f in enumerate(json.loads(path.read_text())[0]['children']):
   if 'rc-bm-'+SLUGS.get(f['title'],'misc-'+str(i+1))!=slug:continue
   d=unit(path,'offline:RunningCheese_Bookmarks_2026_05_06.7z',f'$[0].children[{i}]')
   def walk(items,sel,trail=()):
    for j,x in enumerate(items):
     at=f'{sel}[{j}]'
     if x['type']=='folder':
      t=trail+(x['title'],);d['categories'].append((at,' / '.join(t)));walk(x['children'],at+'.children',t)
     elif valid_url(x.get('url','')):d['entries'].append({'title':x['title'],'url':x['url'],'sourcehref':x['url'],'selector':at,'kind':'link'})
   walk(f['children'],d['raw_selector']+'.children')
 elif slug in ['rc-list','rc-resources','rc-search','rc-search-s02','rc-search-topics']:
  mapping={'rc-list':('rc_a.html','https://www.runningcheese.com/a'),'rc-resources':('rc_b_content2.js','https://www.runningcheese.com/b'),'rc-search':('rc_search-engines.html','https://www.runningcheese.com/search-engines'),'rc-search-s02':('rc_cn_s02.html','https://www.runningcheese.cn/s02')}
  jobs=[(p,'https://www.runningcheese.cn/'+p.stem) for p in sorted((src/'runningcheese/cn').glob('*.html'))] if slug=='rc-search-topics' else [(src/'runningcheese'/mapping[slug][0],mapping[slug][1])]
  for path,url in jobs:
   raw=path.read_text()
   if path.suffix=='.js':raw=raw[raw.find('`')+1:raw.rfind('`')]
   htmlscope(path,url,raw,topics=slug=='rc-search-topics')
 elif relative_name.startswith('more/') and slug in MORE:
  name=MORE[slug]
  path=next((p/name for p in [src/'more',src,src.parent.parent/'quark-bookmarks',Path('/srv/quark-bookmarks')] if (p/name).exists()),None)
  if path is None:raise FileNotFoundError(name)
  if slug in ('axu','itcxy','douban'):
   d=unit(path,'offline:'+name,'Netscape every H3/A line, full ROOT');trail=[]
   for i,line in enumerate(path.read_text(errors='replace').splitlines(),1):
    h=re.match(r'\s*<DT><H3[^>]*>(.*?)</H3>',line,re.I)
    if h:
     title=BeautifulSoup(h[1],'lxml').get_text(' ',strip=True);trail.append(title);d['categories'].append((f'line {i}',' / '.join(trail)));continue
    if re.match(r'\s*</DL>',line,re.I):
     if trail:trail.pop()
     continue
    if re.match(r'\s*<DT><A\s',line,re.I):
     a=BeautifulSoup(line,'lxml').find('a');u=a.get('href','')
     if valid_url(u):d['entries'].append({'title':a.get_text(' ',strip=True) or u,'url':u,'sourcehref':u,'selector':f'line {i}','kind':'link'})
  elif slug=='tuostudy':
   htmlscope(path,'offline:'+name,path.read_text(errors='replace'))
  else:
   import pymupdf
   d=unit(path,'offline:'+name,'PDF text lines + URI annotations')
   with pymupdf.open(path) as pdf:
    for pi,page in enumerate(pdf):
     lines=[]
     for b in page.get_text('dict')['blocks']:
      for ln in b.get('lines',[]):
       text=''.join(s['text'] for s in ln['spans']).strip();size=max([s['size'] for s in ln['spans']] or [0]);sel=f'page {pi+1} bbox={ln["bbox"]}';lines.append((ln['bbox'],text))
       if text and (size>=16.4 or (len(text)<=12 and text.endswith(('：',':')))):d['categories'].append((sel,text))
     for li,a in enumerate(page.get_links()):
      u=a.get('uri','')
      if not valid_url(u):continue
      candidates=[(abs(bb[1]-a['from'].y0),t) for bb,t in lines if t];title=min(candidates)[1] if candidates else u
      d['entries'].append({'title':title,'url':u,'sourcehref':u,'selector':f'page {pi+1} annotation {li} xref={a.get("xref")}','kind':'link'})
 # Keep reviewed auxiliary links that live outside the article selector,
 # with their exact source spelling, rather than losing them on regeneration.
 evidence_path=Path(__file__).with_name('import-supplement-evidence.json')
 if evidence_path.exists():
  ledger=json.loads(evidence_path.read_text())
  reviewed=[]
  evidence_hashes={}
  for e in ledger:
   if e['targetpage']!=relative_name:continue
   original=Path(e['source'])
   try:actual=src/original.relative_to(Path('/srv/bookmarks/mkdocs/import-src'))
   except ValueError:actual=original
   if actual not in evidence_hashes:evidence_hashes[actual]=hashlib.sha256(actual.read_bytes()).hexdigest() if actual.exists() else None
   if evidence_hashes[actual]==e['sha256']:reviewed.append(e)
  if reviewed:
   extra={'source':str(evidence_path),'sourceurl':'原始缓存补充入口（逐项来源见证据清单）','raw_selector':'reviewed raw source links','sha256':hashlib.sha256(evidence_path.read_bytes()).hexdigest(),'entries':[],'categories':[],'blocks':[]}
   for e in reviewed:
    if valid_url(e['sourcehref']):extra['entries'].append({'title':e['title'],'url':e['sourcehref'],'sourcehref':e['sourcehref'],'selector':e['selector'],'kind':'image' if e['decision']=='restore_image_reference' else 'link'})
   out.append(extra)
 return out

def public_text(text):
 """Compare rendered labels rather than Markdown escaping/URL syntax."""
 import markdown
 return BeautifulSoup(markdown.markdown(text,extensions=['extra','sane_lists']),'lxml').get_text(' ',strip=True)

def source_label(d,relative_name):
 """Human-facing source name; raw paths/selectors stay in evidence only."""
 if d.get('title'):return d['title']
 if '/xiaoshuai/' in d['source'] and '__' in Path(d['source']).stem:
  try:
   source=Path(d['source']);user=source.stem.split('__',1)[0]
   index=source.parent.parent/('pages_'+user+'.json')
   for row in json.loads(index.read_text()):
    if row.get('url')==d['sourceurl']:return row['title']
  except (OSError,ValueError,KeyError):pass
 return '相关页面' if '/api/public/' in d['sourceurl'] else '原文页面'

def supplement(relative_name,text,source_dir):
 """Preserve the original body; publish content, never audit diagnostics."""
 if Path(relative_name).stem=='rc-college':return text
 old=text[:text.index(START)] if START in text else text
 if START in text:old=old[:-1] if old.endswith('\n') else old
 baseline=norm(public_text(old));present={key(u) for u in urls(old) if valid_url(u)}
 chunks=[];seenblocks=set();seenentries=set();seencats=set()
 for d in sources(relative_name,source_dir):
  pieces=[]
  for _,title in d['categories']:
   leaf=norm(title.split(' / ')[-1])
   if leaf and leaf not in baseline and leaf not in seencats:
    pieces.append('- '+title);seencats.add(leaf)
  for b in d['blocks']:
   n=norm(b['text'])
   if n and n not in baseline and n not in seenblocks:
    pieces.append(b['markdown']);seenblocks.add(n)
    baseline+=n
    present.update(key(u) for u in urls(b['markdown']) if valid_url(u))
  for e in d['entries']:
   k=key(e['url']);label=norm(e['title']);pair=(k,label)
   if pair in seenentries or (k in present and label in baseline):continue
   pieces.append('- '+('图片：' if e['kind']=='image' else '')+link(e['title'],e['url']))
   present.add(k);seenentries.add(pair);baseline+=label
  if pieces:
   label=source_label(d,relative_name)
   # API endpoints and local cache names are maintenance evidence, not content.
   if valid_url(d['sourceurl']) and '/api/public/' not in d['sourceurl']:
    pieces.insert(0,'原文：'+link(label,d['sourceurl']))
   elif label=='相关页面':pieces.insert(0,'**其他公开页面**')
   chunks.append('\n\n'.join(pieces))
 if not chunks:return old
 # Preserve precise source provenance even for fully-covered source units.
 current=old+'\n'+'\n\n'.join(chunks)
 for d in sources(relative_name,source_dir):
  u=d['sourceurl']
  if valid_url(u) and '/api/public/' not in u and u not in urls(current):
   chunks.append('原文：'+link(source_label(d,relative_name),u));current+='\n'+chunks[-1]
 return old+'\n'+START+'\n## 相关资源\n\n'+'\n\n'.join(chunks)+'\n'+END+'\n'
supplement_md=supplement
