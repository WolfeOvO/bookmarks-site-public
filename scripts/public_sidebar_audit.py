#!/usr/bin/env python3
"""Snapshot and compare every public content page's semantic navigation.

Each page is compared with the fixed built artifact, not with HTTP status.
Incremental JSONL checkpoints make a full audit resumable without recounting.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse
from collections import Counter
import argparse
import fcntl
import hashlib
import json
import re
import threading
import time

from lxml import html
import requests

ROOT=Path('/srv/bookmarks/mkdocs')
CL=lambda name:'contains(concat(" ",normalize-space(@class)," ")," '+name+' ")'


def route(source):
    p=Path(source)
    if p.name=='index.md':return '' if p.parent==Path('.') else p.parent.as_posix()+'/'
    return p.with_suffix('').as_posix()+'/'


def text(node):
    return re.sub(r'\s+',' ',' '.join(node.itertext())).strip()


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def href(base,value):
    if value is None:return None
    p=urlparse(urljoin(base,value))
    return urlunparse((p.scheme,p.netloc,p.path,'',p.query,p.fragment))


def signature(raw,base):
    tree=html.fromstring(raw.decode('utf-8') if isinstance(raw,bytes) else raw)
    values={}
    for key,selector in [('primary',CL('md-sidebar--primary')),('toc',CL('md-sidebar--secondary')),('footer',CL('md-footer__inner'))]:
        nodes=tree.xpath('//*['+selector+']')
        records=[]
        for node in nodes:
            for item in node.iter():
                tag=item.tag
                if tag=='a' and item.get('href') is not None:
                    records.append(('a',text(item),href(base,item.get('href')),
                                    'md-nav__link--active' in item.get('class','').split(),item.get('rel'),
                                    tuple(c for c in item.get('class','').split() if c in ('md-footer__link--prev','md-footer__link--next')),
                                    item.get('aria-label')))
                elif tag=='input' and item.get('type')=='checkbox':
                    records.append(('toggle',item.get('id'),item.get('checked') is not None))
                elif tag=='label':
                    records.append(('label',text(item),item.get('for')))
        values[key]={'hash':digest(records),'links':sum(r[0]=='a' for r in records),'records':records}
    nodes=tree.xpath('//article['+CL('md-content__inner')+']')
    if len(nodes)!=1:raise ValueError('Expected exactly one content article')
    article=nodes[0]
    body={'text':text(article),
          'links':[(text(a),href(base,a.get('href'))) for a in article.xpath('.//a[@href]')],
          'images':[(i.get('alt'),href(base,i.get('src'))) for i in article.xpath('.//img[@src]')],
          'headings':[(e.tag,e.get('id'),text(e)) for e in article.xpath('.//h1|.//h2|.//h3|.//h4|.//h5|.//h6')]}
    values['body']={'hash':digest(body),'chars':len(body['text']),'links':len(body['links']),'headings':len(body['headings'])}
    return values


def compare(expected,actual):
    return [part for part in ('primary','toc','footer','body') if expected[part]['hash']!=actual[part]['hash']]


def snapshot(out):
    pages=sorted((ROOT/'docs').rglob('*.md'))
    signatures=[]
    for prefix,build in [('','site'),('new/','zpreview-site')]:
        for page in pages:
            source=page.relative_to(ROOT/'docs').as_posix();location=route(source)
            url='https://nav.example.com/'+prefix+location
            built=ROOT/build/location/'index.html'
            raw=built.read_bytes();sig=signature(raw,url)
            # Records are useful on mismatches, not needed in every manifest row.
            for part in ('primary','toc','footer'):sig[part].pop('records')
            signatures.append({'source':source,'prefix':prefix,'url':url,'local':str(built),
                               'html_sha256':hashlib.sha256(raw).hexdigest(),'signature':sig})
    manifest={'schema_version':2,'source_count':len(pages),'expected':len(signatures),'rows':signatures,
              'config_sha256':hashlib.sha256((ROOT/'mkdocs.yml').read_bytes()).hexdigest()}
    assert len({r['url'] for r in signatures})==len(signatures)
    path=out/'manifest.json';path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'snapshot_pages':len(pages),'expected':len(signatures),'manifest':str(path)},ensure_ascii=False),flush=True)
    return manifest


_local=threading.local()

def cache_params(row):
    """A new built document must never reuse an older audit cache URL."""
    return {'sidebar_full_audit':row['html_sha256']}

def fetch(row):
    if not hasattr(_local,'session'):
        _local.session=requests.Session();_local.session.headers.update({'User-Agent':'Mozilla/5.0 BookmarksSidebarAudit','Accept-Language':'zh-CN,zh;q=0.9'})
    started=time.monotonic();error=None
    for attempt in range(3):
        try:
            response=_local.session.get(row['url'],params=cache_params(row),timeout=(15,50))
            response.raise_for_status()
            actual=signature(response.content,row['url'])
            bad=compare(row['signature'],actual)
            result={'url':row['url'],'source':row['source'],'prefix':row['prefix'],'http':response.status_code,
                    'mismatch':bad,'elapsed':round(time.monotonic()-started,3),
                    'signatures':{p:actual[p]['hash'] for p in actual}}
            if bad:
                result['differences']={p:{'expected':row['signature'][p],'actual':actual[p]} for p in bad}
            return result
        except Exception as exc:
            error=str(exc)
            if attempt<2:time.sleep(2*(attempt+1))
    return {'url':row['url'],'source':row['source'],'prefix':row['prefix'],'error':error,'mismatch':['fetch']}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--snapshot-only',action='store_true')
    ap.add_argument('--refresh-manifest',action='store_true')
    ap.add_argument('--workers',type=int,default=5)
    ap.add_argument('--limit',type=int,default=0,help='Smoke only; not a full audit')
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    lock=(ROOT/'.build.lock').open('a');fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
    path=args.out/'manifest.json'
    if args.refresh_manifest and (args.out/'public.jsonl').exists():raise ValueError('Use a fresh audit directory for changed artifacts')
    manifest=snapshot(args.out) if args.refresh_manifest or not path.exists() else json.loads(path.read_text())
    if manifest.get('schema_version')!=2:raise ValueError('Use a new audit directory for the footer-aware signature schema')
    if args.snapshot_only:return 0
    if hashlib.sha256((ROOT/'mkdocs.yml').read_bytes()).hexdigest()!=manifest['config_sha256']:raise ValueError('Navigation config changed; take a new snapshot')
    targets=manifest['rows'][:args.limit] if args.limit else manifest['rows']
    checkpoint=args.out/'public.jsonl'
    prior={}
    if checkpoint.exists():
        for line in checkpoint.read_text().splitlines():
            if line.strip():
                row=json.loads(line);prior[row['url']]=row
    pending=[row for row in targets if row['url'] not in prior or prior[row['url']].get('mismatch')]
    print(json.dumps({'expected':len(targets),'already_verified':len(targets)-len(pending),'pending':len(pending)},ensure_ascii=False),flush=True)
    with checkpoint.open('a',buffering=1) as log,ThreadPoolExecutor(max_workers=args.workers) as pool:
        future={pool.submit(fetch,row):row for row in pending}
        for n,f in enumerate(as_completed(future),1):
            result=f.result();prior[result['url']]=result;log.write(json.dumps(result,ensure_ascii=False)+'\n')
            if n%50==0 or result.get('mismatch'):print(json.dumps({'finished_batch':n,'pending_batch':len(pending),'url':result['url'],'mismatch':result.get('mismatch')},ensure_ascii=False),flush=True)
    rows=[prior[r['url']] for r in targets if r['url'] in prior]
    failures=[r for r in rows if r.get('mismatch')]
    result={'source_count':manifest['source_count'],'expected':len(targets),'verified':len(rows),
            'limited':bool(args.limit),'failure_count':len(failures),'failures':failures,
            'checks':{part:sum(not r.get('error') and 'fetch' not in r.get('mismatch',[]) and part not in r.get('mismatch',[]) for r in rows) for part in ('primary','toc','footer','body')},'rows':rows}
    (args.out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','failures')},ensure_ascii=False),flush=True)
    return bool(failures) or len(rows)!=len(targets)


if __name__=='__main__':raise SystemExit(main())
