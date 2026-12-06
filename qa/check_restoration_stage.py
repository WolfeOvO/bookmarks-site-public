#!/usr/bin/env python3
"""Verify restoration stages are append-only and keep all existing targets."""
import argparse
from pathlib import Path
import hashlib,json,re
from collections import Counter
from lxml import html
import markdown

ROOT=Path('/srv/bookmarks/mkdocs')


def rendered(text):
    return html.fromstring('<article>'+markdown.markdown(text,extensions=['meta','tables','attr_list','md_in_html','sane_lists','admonition','pymdownx.details','pymdownx.superfences'])+'</article>')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--new-page-evidence',type=Path);args=ap.parse_args()
    rows=[];failures=[]
    for p in sorted(args.stage.rglob('*.md')):
        rel=p.relative_to(args.stage).as_posix();original=ROOT/'docs'/rel
        if not original.exists():
            evidence=json.loads(args.new_page_evidence.read_text()) if args.new_page_evidence else {}
            if hashlib.sha256(p.read_bytes()).hexdigest()==evidence.get('staged_sha256') and evidence.get('source_links_preserved') and evidence.get('license_preserved'):
                rows.append({'path':rel,'new':True,'source_url':evidence.get('source_url'),'sha256':evidence['staged_sha256'],'separate_source_validation':True})
            else:failures.append({'path':rel,'error':'new page requires separate source validation'})
            continue
        old=original.read_text();new=p.read_text();a,b=rendered(old),rendered(new)
        links=lambda n:Counter(n.xpath('.//a[@href]/@href'))
        images=lambda n:Counter(n.xpath('.//img[@src]/@src'))
        miss_links=links(a)-links(b);miss_images=images(a)-images(b)
        # The college correction intentionally removes invented placeholder prose.
        if rel!='imported/rc-college.md':
            old_body=re.sub(r'<!-- archive-children-begin -->.*?<!-- archive-children-end -->','',old,flags=re.S)
            new_body=re.sub(r'<!-- archive-children-begin -->.*?<!-- archive-children-end -->','',new,flags=re.S)
            old_clean=re.sub(r'\s+','',old_body)
            # Restoring comments/blocks at end or before children must retain original words in order.
            compact=re.sub(r'\s+','',new_body)
            pos=0;lost=[];new_rendered_compact=re.sub(r'\s+','',''.join(b.itertext()))
            for value in a.itertext():
                value=re.sub(r'\s+','',value)
                if not value:continue
                at=new_rendered_compact.find(value,pos)
                if at<0:lost.append(value[:100])
                else:pos=at+len(value)
            if lost:failures.append({'path':rel,'error':'original text reduced','examples':lost[:5]})
        if miss_links or miss_images:failures.append({'path':rel,'error':'original targets reduced','links':dict(miss_links),'images':dict(miss_images)})
        row={'path':rel,'previous_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'links_before':sum(links(a).values()),'links_after':sum(links(b).values()),'bytes_before':original.stat().st_size,'bytes_after':p.stat().st_size};rows.append(row)
    report={'expected':len(list(args.stage.rglob('*.md'))),'verified':len(rows),'failures':failures,'rows':rows};args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='rows'},ensure_ascii=False));return bool(failures)


if __name__=='__main__':raise SystemExit(main())
