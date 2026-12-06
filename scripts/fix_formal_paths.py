#!/usr/bin/env python3
"""Repair only proven local paths that escaped the formal bookmarks root."""
from pathlib import Path
import html,re,sys
from urllib.parse import urlsplit,urljoin,urlunsplit,unquote
PREFIX='/'
RETIRED=('/bookmarks/new','/gamelib/new')
SHARED=('/api/','/fleet-fonts/','/gamelib/','/spectrollay/')
ATTR=re.compile(r'\b(href|src)="([^"]*)"')

def page_path(rel):
 return PREFIX+(rel[:-10] if rel.endswith('index.html') else rel)

def formal_value(value,rel,root):
 parts=urlsplit(value)
 if parts.scheme or parts.netloc or not parts.path:return value
 base='https://nav.example.com'+page_path(rel)
 target=urlsplit(urljoin(base,value))
 if any(target.path==p or target.path.startswith(p+'/') for p in RETIRED):
  raise ValueError('Retired preview reference: '+rel+' '+value)
 if target.path.startswith(PREFIX) or target.path.startswith(SHARED):return value
 candidate=Path(root)/unquote(target.path.lstrip('/'))
 if not (candidate.is_file() or (candidate/'index.html').is_file()):return value
 # Preserve exact query and fragment; never touch external download identities.
 return urlunsplit(('', '',PREFIX+target.path.lstrip('/'),target.query,target.fragment))

def main(argv=None):
 root=Path((argv or sys.argv[1:])[0]);assert root.is_dir()
 count=0
 for p in sorted(root.rglob('*.html')):
  rel=p.relative_to(root).as_posix();old=p.read_text()
  def replace(m):
   nonlocal count
   value=html.unescape(m[2]);fixed=formal_value(value,rel,root)
   if fixed==value:return m[0]
   count+=1;return m[1]+'="'+html.escape(fixed,quote=True)+'"'
  new=ATTR.sub(replace,old)
  if new!=old:p.write_text(new)
 print('FORMAL_SCOPE_OK',count)
 return 0
if __name__=='__main__':raise SystemExit(main())
