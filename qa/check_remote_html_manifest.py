#!/usr/bin/env python3
"""Read back every remote HTML object against the two fixed local builds."""
from pathlib import Path
import argparse,fcntl,hashlib,json,os,shlex,subprocess
import sys
sys.path.insert(0,'/srv/bookmarks/mkdocs/scripts')
from build_host_guard import is_deployment_host
ROOT=Path('/srv/bookmarks/mkdocs')
REMOTE_CODE="""from pathlib import Path
import hashlib,json
root=Path('/srv/site/docs/bookmarks')
result={}
for name,base in [('main',root),('new',root/'new')]:
 entries={}
 for p in sorted(base.rglob('*.html')):
  rel=p.relative_to(base)
  if name=='main' and rel.parts[0]=='new':continue
  entries[rel.as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
 result[name]=entries
print(json.dumps(result,separators=(',',':')))
"""

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
 lock=(ROOT/'.build.lock').open('a');fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
 remote_ssh=os.environ.get('BOOKMARKS_REMOTE_SSH','').strip()
 if is_deployment_host():
  argv=[sys.executable,'-']
 elif remote_ssh:
  argv=['ssh','-o','BatchMode=yes','-o','ConnectTimeout=15',*shlex.split(remote_ssh),'python3','-']
 else:
  raise SystemExit('set BOOKMARKS_REMOTE_SSH (e.g. "-p 22 deploy@example.com") to run the remote readback')
 remote=subprocess.run(argv,input=REMOTE_CODE,capture_output=True,text=True,timeout=180,check=True)
 actual=json.loads(remote.stdout);report={'builds':{},'failures':[]}
 for name,build in [('main','site'),('new','zpreview-site')]:
  base=ROOT/build;expected={p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.rglob('*.html'))}
  changed=[p for p,h in expected.items() if actual[name].get(p)!=h];extra=sorted(set(actual[name])-set(expected))
  report['builds'][name]={'expected':len(expected),'verified':len(expected)-len(changed),'remote':len(actual[name]),'changed_or_missing':changed,'extra':extra}
  if changed or extra:report['failures'].append(name)
 args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False));return bool(report['failures'])
if __name__=='__main__':raise SystemExit(main())
