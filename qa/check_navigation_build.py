#!/usr/bin/env python3
"""Assert complete native navigation, TOC and footer on every built page."""
import argparse,json,posixpath,re,time
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlparse,unquote

ROOT=Path(__file__).resolve().parents[1]
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}


def label(text):
    return ' '.join(text.split())


class NavFacts(HTMLParser):
    """Streaming facts only; no third-party parser or retained DOM needed."""
    def __init__(self):
        super().__init__();self.stack=[];self.primary=0;self.secondary=0
        self.article=0;self.details=0;self.skip=0;self.article_count=0
        self.links=[];self.active=[];self.nav=[];self.labels=[];self.toc=[]
        self.headings=[];self.ids=set();self.footer={'prev':[],'next':[]};self.captures=[]
    def updatepos(self,i,j):
        # Facts never use source positions. Avoid HTMLParser's repeated rindex
        # over minified, single-line pages (quadratic on long archive bodies).
        return j
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);classes=a.get('class','').split()
        flags=(int('md-sidebar--primary' in classes),int('md-sidebar--secondary' in classes),int(tag=='article'),int(tag=='details'),int(tag in ('svg','script','style') or 'headerlink' in classes))
        self.primary+=flags[0];self.secondary+=flags[1];self.article+=flags[2];self.details+=flags[3];self.skip+=flags[4]
        self.article_count+=flags[2]
        if self.article and a.get('id'):self.ids.add(a['id'])
        if 'headerlink' in classes:
            for rec in self.captures:
                if rec.get('kind')=='heading':rec['headerlink']=True
        rec=None
        if tag=='a' and self.primary:
            rec={'kind':'nav','href':a.get('href',''),'aria':a.get('aria-label',''),'text':[]}
            self.nav.append(rec);self.links.append(rec['href'])
            if 'md-nav__link--active' in classes:self.active.append(rec['href'])
        # md-nav__link labels can be intentionally icon-only expand controls;
        # real navigation destinations are anchors, section titles have text.
        elif self.primary and tag=='label' and 'md-nav__title' in classes:
            rec={'kind':'label','aria':a.get('aria-label',''),'text':[]};self.labels.append(rec)
        elif tag=='a' and self.secondary:
            rec={'kind':'toc','href':a.get('href',''),'aria':a.get('aria-label',''),'text':[]};self.toc.append(rec)
        elif self.article and tag in ('h2','h3','h4','h5','h6'):
            rec={'kind':'heading','id':a.get('id',''),'level':int(tag[1]),'details':bool(self.details),'headerlink':False,'text':[]};self.headings.append(rec)
        if tag=='a':
            for direction in self.footer:
                if 'md-footer__link--'+direction in classes:self.footer[direction].append(a.get('href',''))
        if rec is not None:self.captures.append(rec)
        if tag not in VOID:self.stack.append((tag,flags,rec))
        else:self._remove(flags,rec)
    def _remove(self,flags,rec):
        self.primary-=flags[0];self.secondary-=flags[1];self.article-=flags[2];self.details-=flags[3];self.skip-=flags[4]
        if rec is not None:
            rec['title']=label(''.join(rec.pop('text'))) or label(rec.get('aria',''))
            self.captures.remove(rec)
    def handle_data(self,data):
        if not self.skip:
            for rec in self.captures:rec['text'].append(data)
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID:self.handle_endtag(tag)
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                removed=self.stack[i:];del self.stack[i:]
                for _,flags,rec in reversed(removed):self._remove(flags,rec)
                break


def output_path(source):
    p=Path(source)
    return p.parent.as_posix()+'/' if p.name=='index.md' and p.parent!=Path('.') else '' if p.name=='index.md' else p.with_suffix('').as_posix()+'/'


def requirements(nav):
    result={}
    def first(item):
        if isinstance(item,str):return item
        value=next(iter(item.values()))
        return first(value[0]) if isinstance(value,list) else value
    def walk(items,ancestors):
        siblings=[first(i) for i in items]
        for item in items:
            if isinstance(item,str):result[item]=sorted(set(siblings+ancestors)-{item})
            else:
                for value in item.values():
                    if isinstance(value,list):walk(value,ancestors+[first(value[0])])
                    else:result[value]=sorted(set(siblings+ancestors)-{value})
    walk(nav,[])
    return result


# Parse the relevant regions, not scripts, tab bars or megabytes of other chrome.
REGIONS=re.compile(r'<(?:div|aside)\b[^>]*class=[\"\'][^\"\']*md-sidebar--(?:primary|secondary)[^\"\']*[\"\'][^>]*>.*?(?=<(?:div|aside)\b[^>]*class=[\"\'][^\"\']*(?:md-sidebar--secondary|md-content)[^\"\']*[\"\']|<article\b|<footer\b|$)|<article\b[^>]*>.*?</article\s*>|<footer\b[^>]*>.*?</footer\s*>',re.S)


def verify(tree,nav,site_prefix='/'):
    started=time.monotonic();tree=Path(tree);req=requirements(nav);rows=[];failures=[]
    # Dict insertion order is the explicit depth-first nav order, including indexes.
    order=list(req);prefix='/'+site_prefix.strip('/')+'/' if site_prefix.strip('/') else '/'
    files={p.relative_to(tree).as_posix() for p in tree.rglob('*') if p.is_file()}
    routes={s:prefix+output_path(s) for s in req};stats=Counter();targets={}
    def target(path):
        if path not in targets:
            rel=path[len(prefix):] if path.startswith(prefix) else None
            candidates=[] if rel is None else [rel] if not path.endswith('/') else [rel+'index.html']
            targets[path]=any(p in files for p in candidates)
        return targets[path]
    for index,(source,expected) in enumerate(req.items()):
        route=output_path(source);p=tree/route/'index.html'
        if not p.is_file():failures.append({'page':source,'error':'not built'});continue
        facts=NavFacts();raw=p.read_text('utf-8')
        for region in REGIONS.finditer(raw):facts.feed(region.group())
        facts.close();base='https://nav.test'+prefix+route;own=routes[source]
        def resolve(href):
            u=urlparse(urljoin(base,href));path=unquote(u.path)
            return path,unquote(u.fragment),u.scheme in ('http','https') and u.netloc=='nav.test' and path.startswith(prefix)
        def normalized(href):
            path,fragment,scope=resolve(href)
            return path.rstrip('/')+'/' if scope and not fragment and href.strip() else None
        active={normalized(h) for h in facts.active};links={normalized(h) for h in facts.links}
        missing=[s for s in expected if routes[s] not in links]
        def fail(error,**extra):failures.append({'page':source,'error':error,**extra})
        if route and own not in active:fail('no active current page',active=sorted(x for x in active if x))
        if missing:fail('missing context links',missing=missing[:15])
        for rec in facts.nav:
            href=rec['href'];path,fragment,scope=resolve(href)
            if not rec.get('title'):fail('nav_blank_label',href=href)
            # Zensical uses href="" for home on the homepage itself; it
            # resolves to the existing homepage, not an out-of-scope target.
            if (not href.strip() and own!=prefix) or not scope:fail('nav_out_of_scope_or_empty_href',href=href)
            elif not target(path):fail('nav_target_missing',href=href,path=path)
            elif fragment and path==own and fragment not in facts.ids:fail('nav_fragment_missing',href=href)
        for rec in facts.labels:
            if not rec.get('title'):fail('nav_blank_label')
        if not facts.article_count:fail('missing_article')
        headings=[h for h in facts.headings if h['id'] and not (h['details'] and not h['headerlink'])]
        toc=set()
        for rec in facts.toc:
            path,fragment,scope=resolve(rec['href'])
            toc.add((fragment,rec.get('title','')))
            if not scope or path!=own or not fragment or fragment not in facts.ids:fail('toc_invalid_target',href=rec['href'])
        missingtoc=[{'id':h['id'],'title':h.get('title',''),'level':h['level']} for h in headings if (h['id'],h.get('title','')) not in toc]
        if missingtoc:fail('toc_heading_missing_or_wrong_title',headings=missingtoc)
        for direction,offset in [('prev',-1),('next',1)]:
            adjacent=index+offset;want=routes[order[adjacent]] if 0<=adjacent<len(order) else None
            actual=facts.footer[direction];resolved=[resolve(h) for h in actual]
            if len(actual)!=(1 if want else 0) or (want and any(not h.strip() or not scope or fragment or path!=want or not target(path) for h,(path,fragment,scope) in zip(actual,resolved))):
                fail('footer_order_mismatch',direction=direction,expected=want,actual=actual)
        stats.update({'nav_links':len(facts.nav),'toc_expected':len(headings),'toc_actual':len(facts.toc),'toc_excluded':len(facts.headings)-len(headings)})
        rows.append({'page':source,'active':own in active,'context_expected':len(expected),'context_missing':len(missing),'toc_expected':len(headings),'toc_actual':len(facts.toc)})
    return {'tree':str(tree),'expected':len(req),'verified':len(rows),'failures':failures,'rows':rows,'stats':dict(stats),'elapsed_seconds':round(time.monotonic()-started,2)}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('tree',type=Path)
    ap.add_argument('--config',type=Path,default=ROOT/'mkdocs.yml')
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    # Run in the existing build venv so !ENV and emoji YAML tags stay real.
    from mkdocs.config import load_config
    config=load_config(str(args.config));nav=config['nav']
    result=verify(args.tree,nav,urlparse(config['site_url']).path)
    actual={p.relative_to(Path(config['docs_dir'])).as_posix() for p in Path(config['docs_dir']).rglob('*.md')}
    missing=sorted(actual-set(requirements(nav)))
    if missing:result['failures'].append({'error':'source pages omitted from navigation','missing':missing})
    result['source_pages']=len(actual);result['source_nav_missing']=len(missing)
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','failures')}|{'failure_count':len(result['failures']),'failures':result['failures'][:20]},ensure_ascii=False))
    return bool(result['failures']) or result['expected']!=result['verified']


if __name__=='__main__':raise SystemExit(main())
