#!/usr/bin/env python3
"""Read-only upstream observations. No docs/catalog replacement or remote code execution.

State is last successfully observed semantic content, NOT last imported content.
Candidate files remain available for human review even after a quiet repeat tick.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit, urlunsplit
import ast
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.parse import urljoin, urlencode


class Node:
    def __init__(self, tag='', attrs=None):
        self.tag, self.attrs, self.children = tag, dict(attrs or []), []

    def walk(self, tag=None):
        for child in self.children:
            if isinstance(child, Node):
                if tag is None or child.tag == tag:
                    yield child
                yield from child.walk(tag)

    def text(self):
        return ' '.join(' '.join(c.text() if isinstance(c, Node) else c for c in self.children).split())


class Tree(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, text):
        self.stack[-1].children.append(text)


def validate_body(text):
    if not text.strip():
        raise ValueError('empty upstream body')
    if re.search(r'cf-chl-|challenge-platform|<title>\s*(Just a moment|Attention Required|Checking your Browser|Security Verification)|UAM_CHECKING|SECURITY_VERIFICATION|verify you are human|安全验证|浏览器验证', text, re.I):
        raise ValueError('upstream challenge/interstitial; previous baseline retained')


def parse_mcnav(text):
    validate_body(text)
    root = Tree(text).root
    containers = [n for n in root.walk() if 'sites-list' in n.attrs.get('class','').split()]
    if not containers:
        raise ValueError('MCNav sites-list structure missing')
    rows, category = [], ''
    for node in containers[0].walk():
        if node.tag == 'i' and node.attrs.get('id'):
            category = node.attrs['id']
        if node.tag == 'a' and node.attrs.get('title','').startswith(('http://','https://')):
            title = next(node.walk('strong'), None)
            if title:
                desc = next(node.walk('p'), None)
                rows.append({'url':node.attrs['title'], 'title':title.text(), 'category':category,
                             'description':desc.text() if desc else ''})
    return rows


def parse_mcjpg(text):
    """Parse a literal TS data assignment with a closed grammar; never eval JS."""
    match = re.search(r'export\s+const\s+NAV_DATA[^=]*=\s*', text)
    if not match:
        raise ValueError('NAV_DATA assignment missing')
    text = text[match.end():]
    token = re.compile(r'''\s+|//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|[\[\]{},:]|[A-Za-z_$][\w$]*''', re.S)
    tokens, pos = [], 0
    while pos < len(text):
        m = token.match(text,pos)
        if not m:
            if text[pos:].strip() in ('',';'):
                break
            raise ValueError('non-literal TypeScript is not accepted')
        value=m.group();pos=m.end()
        if value.isspace() or value.startswith(('//','/*')):
            continue
        tokens.append(value)
    index=0
    def take():
        nonlocal index
        if index >= len(tokens):
            raise ValueError('truncated TS literal')
        value=tokens[index];index+=1
        return value
    def parse():
        value=take()
        if value[0] in ('\"', "'"):
            return ast.literal_eval(value)
        if value == '[':
            items=[]
            while tokens[index] != ']':
                items.append(parse())
                if tokens[index] != ',':
                    break
                take()
            if take() != ']':
                raise ValueError('invalid array')
            return items
        if value == '{':
            obj={}
            while tokens[index] != '}':
                key=take()
                if key[0] in ('\"', "'"):
                    key=ast.literal_eval(key)
                if take() != ':':
                    raise ValueError('invalid object')
                obj[key]=parse()
                if tokens[index] != ',':
                    break
                take()
            if take() != '}':
                raise ValueError('invalid object ending')
            return obj
        if value in ('true','false','null'):
            return {'true':True,'false':False,'null':None}[value]
        raise ValueError('executable TypeScript expression rejected')
    try:
        data=parse()
    except (IndexError, SyntaxError) as exc:
        raise ValueError('invalid literal data') from exc
    if index != len(tokens):
        raise ValueError('trailing TypeScript not accepted')
    return parse_json_navigation(data)


def parse_json_navigation(data, category='', base_url=None):
    """Whitelist semantic fields. Counters, capture dates and sort order are ignored."""
    rows=[]
    if isinstance(data,list):
        for item in data:
            rows.extend(parse_json_navigation(item,category,base_url))
    elif isinstance(data,dict):
        if isinstance(data.get('sites',data.get('items')),list):
            return parse_json_navigation(data.get('sites',data.get('items')),data.get('category',data.get('title',category)),base_url)
        url = data.get('url') or data.get('link') or data.get('github') or data.get('download')
        title=data.get('title') or data.get('name')
        if url and title:
            if base_url and url.startswith('#'):
                url=base_url.rstrip('/')+'/'+url
            row={'url':url,'title':title,'category':category}
            for field in ('desc','description','search','version','download','github','platforms','types'):
                if field in data:
                    row[field]=data[field]
            rows.append(row)
        else:
            for key,value in data.items():
                if isinstance(value,(list,dict)):
                    rows.extend(parse_json_navigation(value,key,base_url))
    return rows


def parse_reference(text, url):
    validate_body(text)
    tree=Tree(text).root
    regions=[n for n in tree.walk() if n.tag in ('article','main') or n.attrs.get('role')=='main']
    if not regions:
        # Some legacy official pages have no semantic main wrapper.
        regions=[n for n in tree.walk('body')]
    if not regions:
        raise ValueError('reference content region missing')
    rows=[]
    for a in regions[0].walk('a'):
        href=urljoin(url,a.attrs.get('href',''))
        if href.startswith(('http://','https://')) and urlsplit(href).netloc != urlsplit(url).netloc and a.text():
            rows.append({'url':href,'title':a.text(),'category':'official reference'})
    return rows


def parse_telegram(text):
    validate_body(text)
    rows=[]
    for node in Tree(text).root.walk():
        if 'tgme_widget_message' not in node.attrs.get('class','').split() or not node.attrs.get('data-post'):
            continue
        post=node.attrs['data-post']
        contents=[n.text() for n in node.walk() if 'tgme_widget_message_text' in n.attrs.get('class','').split()]
        attachments=sorted({urljoin('https://t.me/',n.attrs['href']) for n in node.walk('a') if 'href' in n.attrs and ('tgme_widget_message_document_wrap' in n.attrs.get('class','') or 'tgme_widget_message_text' in n.attrs.get('class',''))})
        rows.append({'url':'https://t.me/'+post,'title':post,'text':' '.join(contents),'attachments':attachments})
    if not rows:
        raise ValueError('no public channel messages; login/channel landing is not a release feed')
    return rows


def app_identity(url):
    parts=urlsplit(url)
    m=re.fullmatch(r'/([a-zA-Z]{2})/app/(?:[^/]+/)?id([0-9]+)/?',parts.path)
    if parts.netloc.lower() != 'apps.apple.com' or not m:
        raise ValueError('App Store URL must contain exact storefront and numeric ID: '+url)
    return m.group(2),m.group(1).lower()


def parse_apple(data, appid):
    if data.get('resultCount') != 1 or len(data.get('results',[])) != 1 or str(data['results'][0].get('trackId')) != appid:
        raise ValueError('App Store absent or identity mismatch')
    app=data['results'][0]
    fields=('trackId','trackName','version','description','releaseNotes','minimumOsVersion','price','currency','sellerName','bundleId','trackViewUrl','artworkUrl512','supportedDevices','features')
    return [{k:app[k] for k in fields if k in app} | {'url':app.get('trackViewUrl','https://apps.apple.com/app/id'+appid),'title':app.get('trackName',appid)}]


def hash_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def check_offline(root, source, docs):
    state=Path(root)/'offline'/ (source['id']+'.json')
    previous=json.loads(state.read_text()) if state.exists() else {}
    checks=[]
    paths=[(r if isinstance(r,dict) else {'path':r}) for r in source.get('raw_paths',[])]
    paths += [{'path':str(Path(docs)/p),'role':'local curated output'} for p in source.get('pages',[])]
    expected=dict(previous)
    for item in paths:
        path=Path(item['path'])
        if path.is_dir():
            continue
        actual=hash_file(path) if path.is_file() else None
        key=str(path)
        known=item.get('sha256') or previous.get(key)
        status='missing' if actual is None else ('local_change' if known and known != actual else 'verified' if known else 'baseline_established')
        checks.append({'path':key,'sha256':actual,'expected_sha256':known,'status':status,'bytes':path.stat().st_size if actual else None})
        if key not in expected and actual is not None:
            expected[key]=known or actual
    write_json(state,expected)
    return {'id':source['id'],'status':'offline_snapshot','files':checks,'automatic_replacement':False}


def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 bookmarks-upstream-readonly/1.0','Accept':'application/json,text/html,text/plain;q=0.9'}),timeout=25) as response:
        body=response.read(12*1024*1024+1)
        if len(body)>12*1024*1024:
            raise ValueError('upstream too large')
        text=body.decode('utf-8-sig')
        validate_body(text)
        return text, {'url':url,'final_url':response.url,'sha256':hashlib.sha256(body).hexdigest(),'bytes':len(body)}


def current_links(docs,pages,catalog=None):
    urls=set()
    for page in pages:
        path=Path(docs)/page
        if not path.is_file():
            raise ValueError('local comparison page missing: '+str(path))
        for raw in re.findall(r'https?://[^\s<>\"\)]+',path.read_text()):
            try:
                urls.add(normalize_url(raw))
            except ValueError:
                pass
    if catalog:
        for entry in catalog.get('entries',[]):
            for key in ('url','repository','source_url','app_store_url','download_url'):
                if entry.get(key):
                    try:
                        urls.add(normalize_url(entry[key]))
                    except ValueError:
                        pass
    return urls


def run(staging_root, audit, docs, catalog):
    root=Path(staging_root)
    report={'errors':[],'outputs':[],'review_required':[],'offline':[],'sources':[],
            'observed_at':datetime.now(timezone.utc).isoformat(),'mode':'read_only_candidates'}
    tasks=[]
    for source in audit['sources']:
        sid=source['id']; urls=source.get('upstream_urls',[])
        if source.get('owner')=='mc' or sid in ('mcnav','mcjpg','mcisee','launcherpk-outbound-only'):
            continue
        if source.get('classification')=='offline_snapshot':
            result=check_offline(root,source,docs);report['offline'].append(result)
            for item in result['files']:
                if item['status']=='local_change':
                    report['review_required'].append({'id':sid,'url':item['path'],'digest':item['sha256'],'details':item})
            continue
        if sid=='proxy-catalog':
            for reference in dict.fromkeys(urls):
                tasks.append((source,{'id':digest(reference)[:12],'reference_url':reference}))
        elif sid in ('mcnav','mcjpg','mcisee','wikipedia-geotemplate') or sid.startswith('proxy-telegram-'):
            tasks.append((source,None))
        elif sid=='proxy-apple-store':
            for entry in catalog.get('entries',[]):
                if entry.get('app_store_url'):
                    tasks.append((source,entry))
    def perform(task):
        source,entry=task;sid=source['id']; urls=source.get('upstream_urls',[])
        key=sid+('-'+entry['id'] if entry else '')
        try:
            known=current_links(docs,source.get('pages',[]),catalog if sid=='proxy-catalog' else None)
            metadata={'fetches':[]}
            def get(url):
                text,meta=fetch(url);metadata['fetches'].append(meta)
                # Raw bodies are evidence only; never executed or imported.
                raw=root/'raw'/key/(meta['sha256']+'.txt');raw.parent.mkdir(parents=True,exist_ok=True);raw.write_text(text)
                return text
            if sid=='mcnav':
                url=urls[0];records=parse_mcnav(get(url))
            elif sid in ('mcjpg','mcisee'):
                repo='MineJPGcraft/MCJPG' if sid=='mcjpg' else 'teaSummer/MCiSEE'
                info=json.loads(get('https://api.github.com/repos/'+repo+'/commits/main'))
                sha=info['sha']
                if not re.fullmatch('[0-9a-f]{40}',sha):
                    raise ValueError('invalid upstream commit')
                metadata['commit']=sha
                rawurls=[u for u in urls if u.startswith('https://raw.githubusercontent.com/')]
                records=[]
                for rawurl in rawurls:
                    pinned=rawurl.replace('/main/','/'+sha+'/'); text=get(pinned)
                    parsed=parse_mcjpg(text) if sid=='mcjpg' else parse_json_navigation(json.loads(text),rawurl.rsplit('/',1)[-1],base_url='https://mcisee.top/')
                    if not parsed:
                        raise ValueError('empty dataset: '+rawurl)
                    metadata.setdefault('dataset_counts',{})[rawurl]=len(parsed)
                    records.extend(parsed)
                url=urls[0]
            elif sid=='wikipedia-geotemplate':
                url='https://zh.wikipedia.org/w/api.php?'+urlencode({'action':'query','prop':'revisions','titles':'Template:GeoTemplate','rvprop':'ids|content','rvslots':'main','format':'json','formatversion':'2'})
                data=json.loads(get(url));revision=data['query']['pages'][0]['revisions'][0]
                metadata['revision']=revision['revid'];content=revision['slots']['main']['content']
                records=[{'url':u,'title':label.strip(),'category':'GeoTemplate'} for u,label in re.findall(r'\[(https?://[^\s\]]+)\s+([^\]]+)\]',content)]
                metadata['content_digest']=digest(content)
                records.append({'url':urls[0],'title':'GeoTemplate semantic content','content':re.sub(r'<!--.*?-->', '', content, flags=re.S)})
            elif sid=='proxy-catalog':
                records=[];url=entry['reference_url']
                for reference in [entry['reference_url']]:
                    text=get(reference)
                    parsed=parse_json_navigation(json.loads(text)) if reference.endswith('.json') else parse_reference(text,reference)
                    if not parsed:
                        raise ValueError('empty reference list: '+reference)
                    metadata.setdefault('dataset_counts',{})[reference]=len(parsed)
                    records.extend([r | {'reference_url':reference} for r in parsed])
            elif sid.startswith('proxy-telegram-'):
                url=urls[0];records=parse_telegram(get(url));metadata['window_only']=True
            else:
                appid,country=app_identity(entry['app_store_url'])
                url='https://itunes.apple.com/lookup?'+urlencode({'id':appid,'country':country})
                records=parse_apple(json.loads(get(url)),appid)
                metadata.update({'app_id':appid,'country':country,'catalog_id':entry['id'],'exact_store_url':entry['app_store_url']})
            # Imported audit counts are safety floors, not claims of import equality.
            minimum={'mcnav':150,'mcjpg':55,'mcisee':120,'wikipedia-geotemplate':10}.get(sid,1)
            if len(records)<minimum:
                raise ValueError('implausibly small full source set: '+str(len(records)))
            result=observe(root,key,url,records,known,metadata)
            result['metadata']=metadata
            return result,None
        except Exception as exc:
            failed_url=(entry.get('app_store_url') or entry.get('reference_url')) if entry else urls[0]
            return {'id':key,'status':'blocked','url':failed_url},{'id':key,'url':failed_url,'error':str(exc)}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for result,error in pool.map(perform,tasks):
            report['sources'].append(result)
            report['review_required'].extend(result.get('review_required',[]))
            if error:
                report['errors'].append(error)
    report['counts']={'sources':len(report['sources']),'offline':len(report['offline']),'review_required':len(report['review_required']),'errors':len(report['errors'])}
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--staging-root',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--audit',type=Path,default=Path('/srv/bookmarks/upstream/audit-extra-sources.json'))
    parser.add_argument('--docs-root',type=Path,default=Path('/srv/bookmarks/mkdocs/docs'))
    parser.add_argument('--catalog',type=Path,default=Path('/srv/wiki/scripts/proxy_catalog.json'))
    args=parser.parse_args()
    protected=[args.docs_root.resolve(),args.catalog.resolve().parent,Path('/srv/site').resolve()]
    for target in (args.staging_root.resolve(),args.report.resolve()):
        if any(target==p or p in target.parents for p in protected):
            parser.error('staging/report must not write docs, catalog or production')
    report=run(args.staging_root,json.loads(args.audit.read_text()),args.docs_root,json.loads(args.catalog.read_text()))
    write_json(args.report,report)
    print(json.dumps(report['counts'],ensure_ascii=False))
    return 1 if report['errors'] else 0


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def normalize_url(value):
    parts = urlsplit(value.strip())
    if parts.scheme not in ('http', 'https') or not parts.netloc:
        raise ValueError('invalid public URL: ' + value)
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path or '/', parts.query, parts.fragment))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    os.replace(temporary, path)


def observe(root, source_id, url, records, current_urls, metadata=None):
    """Persist validated semantic baseline and a content-addressed review candidate."""
    root = Path(root)
    state_path = root / 'last-seen' / (source_id + '.json')
    normalized = []
    for record in records:
        record = dict(record)
        record['url'] = normalize_url(record['url'])
        for field in ('title','category','description','desc','content','text'):
            if isinstance(record.get(field),str):
                record[field]=' '.join(record[field].split())
        normalized.append(record)
    records = sorted({digest(r): r for r in normalized}.values(), key=digest)
    if not records:
        raise ValueError('empty semantic result')
    previous = json.loads(state_path.read_text()) if state_path.exists() else None
    if previous and len(records) < len(previous['records']) * 0.6:
        raise ValueError('large-drop: keeping previous baseline')
    if previous:
        old_counts=previous.get('metadata',{}).get('dataset_counts',{})
        new_counts=(metadata or {}).get('dataset_counts',{})
        for dataset,count in old_counts.items():
            if new_counts.get(dataset,0)<count*0.6:
                raise ValueError('large-drop in dataset '+dataset+'; keeping previous baseline')
    checksum = digest(records)
    candidate_path = root / 'candidates' / source_id / (checksum + '.json')
    result = {'id': source_id, 'url': url, 'digest': checksum, 'count': len(records),
              'candidate_path': str(candidate_path), 'review_required': []}
    if previous and previous['digest'] == checksum:
        result['status'] = 'unchanged_since_last_observation'
        write_json(state_path, {'digest':checksum,'records':records,'metadata':metadata or {},
                                'observed_at':datetime.now(timezone.utc).isoformat()})
        return result
    old = {digest(r): r for r in previous['records']} if previous else {}
    new = {digest(r): r for r in records}
    details = {'baseline_only': previous is None,
               'historical_import_comparison_available': False,
               'novel_urls': sorted({r['url'] for r in records} - current_urls),
               'added': [new[k] for k in sorted(new.keys() - old.keys())],
               'removed': [old[k] for k in sorted(old.keys() - new.keys())]}
    candidate = {'id': source_id, 'url': url, 'digest': checksum, 'details': details,
                 'observed_at':datetime.now(timezone.utc).isoformat(),
                 'records': records, 'metadata': metadata or {}}
    write_json(candidate_path, candidate)
    write_json(state_path, {'digest': checksum, 'records': records, 'metadata': metadata or {},
                            'observed_at':candidate['observed_at']})
    result['status'] = 'baseline_established' if previous is None else 'semantic_change'
    result['review_required'] = [{k: candidate[k] for k in ('id', 'url', 'digest', 'details')} | {'candidate_path': str(candidate_path)}]
    return result


if __name__ == '__main__':
    raise SystemExit(main())
