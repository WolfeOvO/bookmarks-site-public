#!/usr/bin/env python3
"""Generate the native archive nav from every actual Markdown page.

Both MkDocs and Zensical consume the same explicit YAML; no runtime JS menu.
Only the top-level 资料档案 nav block is owned by this generator.
"""
from pathlib import Path
import argparse
import json
import re

ROOT=Path(__file__).resolve().parents[1]


def title(page):
    text=page.read_text('utf-8')
    match=re.search(r'^title:\s*(.+)$',text,re.M)
    if match:
        value=match.group(1).strip()
        try:return json.loads(value)
        except ValueError:return value.strip('\"\'')
    from markdown_style import title_text
    return title_text(text) or page.parent.name


def archive_tree(docs):
    docs=Path(docs)
    root=docs/'archive'
    if not (root/'index.md').exists():raise ValueError('Archive root index is missing')
    def walk(directory):
        index=directory/'index.md'
        out=[index.relative_to(docs).as_posix()] if index.exists() else []
        entries=[]
        for path in directory.iterdir():
            if path.is_dir() and any(path.rglob('*.md')):
                children=walk(path)
                if children:
                    label=title(path/'index.md') if (path/'index.md').exists() else path.name
                    entries.append((path,{label:children} if len(children)>1 or not (path/'index.md').exists() else {label:children[0]}))
            elif path.suffix=='.md' and path.name!='index.md':
                entries.append((path,{title(path):path.relative_to(docs).as_posix()}))
        # Match index link ordering where available; newest numeric buckets first.
        body=index.read_text('utf-8') if index.exists() else ''
        def key(item):
            p=item[0]
            if p.name.isdigit():return (0,-int(p.name),'')
            stem=p.name if p.is_dir() else p.stem
            link=re.search(r'\]\((?:\./)?'+re.escape(stem)+r'(?:/|\.md\))',body)
            return (1,link.start() if link else len(body)+1,p.name)
        out.extend(item for _,item in sorted(entries,key=key))
        return out
    nodes=walk(root)
    collected=[]
    def leaves(items):
        for item in items:
            if isinstance(item,str):collected.append(item)
            else:
                for val in item.values():
                    leaves(val) if isinstance(val,list) else collected.append(val)
    leaves(nodes)
    expected={p.relative_to(docs).as_posix() for p in root.rglob('*.md')}
    if set(collected)!=expected or len(collected)!=len(expected):
        raise ValueError('Archive navigation must contain every actual page exactly once')
    return nodes


def yaml_nodes(nodes,indent):
    out=[]
    for item in nodes:
        if isinstance(item,str):out.append(' '*indent+'- '+item)
        else:
            for name,val in item.items():
                prefix=' '*indent+'- '+json.dumps(name,ensure_ascii=False)+':'
                if isinstance(val,list):out.append(prefix);out.extend(yaml_nodes(val,indent+4))
                else:out.append(prefix+' '+val)
    return out


def generate(docs,config):
    text=Path(config).read_text('utf-8')
    match=re.search(r'^  - (?:资料档案|资料推荐|"资料档案"|"资料推荐"):\s*\n(?:[ \t]+.*\n|\n)*?(?=^  - |\Z)',text,re.M)
    if not match:raise ValueError('Expected a top-level 资料推荐 nav block')
    nodes=archive_tree(docs)
    block='  - 资料推荐:\n'+'\n'.join(yaml_nodes(nodes,6))+'\n'
    updated=text[:match.start()]+block+text[match.end():]
    if updated!=text:Path(config).write_text(updated,'utf-8');return True
    return False


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--docs-dir',type=Path,default=ROOT/'docs')
    ap.add_argument('--config',type=Path,default=ROOT/'mkdocs.yml')
    args=ap.parse_args()
    changed=generate(args.docs_dir,args.config)
    count=len(list((args.docs_dir/'archive').rglob('*.md')))
    print(f'ARCHIVE_NAV_OK pages={count} changed={changed}')
    return 0


if __name__=='__main__':raise SystemExit(main())
