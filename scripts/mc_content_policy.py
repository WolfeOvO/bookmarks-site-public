"""Publish Minecraft-specific bookmarks only in the MC repository.

Raw inputs remain intact. Match real host boundaries, never bare 'mc'.
"""
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import hashlib
import json
import re

LINK=re.compile(r'!?\[([^\]\n]*)\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+"[^"\n]*")?\s*\)')
MC_HOSTS=('minecraft.net','minecraft.wiki','mcnav.net','mcjpg.org','mcisee.top','modrinth.com','minebbs.com','mcbbs.net','mcbbs.space','hmcl.huangyuhui.net')


def is_mc_url(value: str, policy: dict) -> bool:
    parsed=urlsplit(value.replace('\u200b',''))
    host=(parsed.hostname or '').lower()
    exact=policy.get('exact_urls',[])
    hosts=(*MC_HOSTS,*policy.get('host_suffixes',[]))
    if value in exact or any(host==h or host.endswith('.'+h) for h in hosts):
        return True
    for prefix in policy.get('url_prefixes',[]):
        wanted=urlsplit(prefix);path=wanted.path.rstrip('/')
        if host==(wanted.hostname or '').lower() and (parsed.path==path or parsed.path.startswith(path+'/')):
            return True
    return False


def apply_mc_policy(text: str, relative_path: str, policy: dict) -> tuple[str,list[dict]]:
    if not relative_path.endswith('.md') or relative_path.startswith(('games/','import-src/','data/')):
        return text,[]
    lines=text.splitlines(keepends=True);out=[];removed=[];fence=None;skip_indent=None
    for line in lines:
        marker=re.match(r'^\s*(`{3,}|~{3,})',line)
        if marker:
            token=marker[1][0]
            fence=None if fence==token else token if fence is None else fence
            out.append(line);continue
        if fence:out.append(line);continue
        hits=[m for m in LINK.finditer(line) if is_mc_url(m[2] or m[3],policy)]
        indent=len(line)-len(line.lstrip())
        if skip_indent is not None and line.strip() and indent<=skip_indent:
            skip_indent=None
        if skip_indent is not None:
            for m in LINK.finditer(line):
                removed.append({'source_page':relative_path,'original_url':m[2] or m[3],'original_text':line.rstrip(),'disposition':'moved','destination':'guide/wiki/'})
            continue
        if not hits:out.append(line);continue
        for m in hits:
            removed.append({'source_page':relative_path,'original_url':m[2] or m[3],'original_text':line.rstrip(),'disposition':'moved','destination':'guide/wiki/' if 'minecraft.wiki' in (m[2] or m[3]) else 'guide/tools/'})
        all_links=list(LINK.finditer(line))
        if len(hits)==len(all_links):
            if re.match(r'^\s*[-*+]\s',line):skip_indent=indent
            continue
        # Imported grids join independent records with an em dash. Retain each
        # unaffected segment verbatim rather than stripping a whole list row.
        prefix=re.match(r'^\s*[-*+]\s+',line)
        lead=prefix[0] if prefix else ''
        body=line[len(lead):].rstrip('\r\n')
        parts=re.split(r'\s+—\s+',body)
        kept=[part for part in parts if not any(is_mc_url(m[2] or m[3],policy) for m in LINK.finditer(part))]
        if len(parts)>1:
            if kept:out.append(lead+' — '.join(kept)+'\n')
        else:
            # Mixed inline prose without a record separator: remove only exact
            # link tokens, preserving unrelated text and links for review.
            updated=line
            for m in reversed(hits):updated=updated[:m.start()]+updated[m.end():]
            out.append(updated)
    updated=''.join(out)
    if removed and relative_path.startswith(('imported/','more/')):
        n=len(removed)
        # Preserve the existing page's documented counting convention; subtract
        # exactly the records filtered in this pass and remain idempotent.
        def count(m):
            return m[1]+str(max(0,int(m[2].replace(',',''))-n))+m[3]
        updated=re.sub(r'(去重后 )([\d,]+)( 条)',count,updated)
        if '去重后 ' not in text:
            front_end=updated.find('---',3) if updated.startswith('---') else -1
            source_end=updated.find('</div>')
            bound=max(front_end,source_end)
            if bound>0:
                head=updated[:bound]
                head=re.sub(r'([··] )([\d,]+)( 条)',count,head)
                updated=head+updated[bound:]
    return updated,removed


def filter_tree(docs: Path, policy_path: Path) -> dict:
    docs=Path(docs);policy=json.loads(Path(policy_path).read_text());rows=[];changed=[]
    for path in sorted(docs.rglob('*.md')):
        rel=path.relative_to(docs).as_posix();old=path.read_text();new,removed=apply_mc_policy(old,rel,policy)
        if new!=old:
            path.write_text(new);changed.append(rel)
        rows.extend(removed)
    return {'success':True,'changed':changed,'occurrences':rows,'count':len(rows)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--docs',type=Path,required=True);p.add_argument('--policy',type=Path,default=Path(__file__).resolve().parents[1]/'data/mc-content-policy.json');a=p.parse_args()
    print(json.dumps(filter_tree(a.docs,a.policy),ensure_ascii=False))
