#!/usr/bin/env python3
"""Isolated formal-root Zensical upgrade, exact source gate and real browser QA."""
from pathlib import Path
from contextlib import ExitStack
import argparse,fcntl,hashlib,json,os,re,shutil,socket,subprocess,sys,time,traceback
ROOT=Path('/srv/bookmarks/mkdocs');LIVE=Path('/srv/site/docs/bookmarks')

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--target',required=True);parser.add_argument('--check',action='store_true');a=parser.parse_args()
 assert re.fullmatch(r'\d+\.\d+\.\d+',a.target),a.target
 # The deployment host is supplied by the operator, never baked in.
 assert socket.gethostname()==os.environ.get('SITE_DEPLOY_HOSTNAME','')
 version=subprocess.check_output([str(ROOT/'.venv/bin/python'),'-c','from importlib.metadata import version;print(version("zensical"))'],text=True).strip()
 if a.check:
  helpers=all((ROOT/x).is_file() for x in ['scripts/verify_upgrade_content.py','scripts/check_upgrade_browser.py','scripts/check_upgrade_incremental.py','scripts/check_single_site.py'])
  print(json.dumps({'check':True,'installed':version,'target':a.target,'helpers':helpers}));return 0 if helpers else 1
 STATE=ROOT/'data/single-upgrade-result.json';state={'target':a.target,'before':version,'started':time.time(),'published':False,'verified':False}
 def save(**kw):state.update(kw);STATE.parent.mkdir(exist_ok=True);STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2))
 save(phase='preflight')
 if version==a.target:save(phase='already-current',published=True,verified=True);return 0
 stage=Path('/srv/build-coordinator/zensical-follow')/('formal-'+a.target+'-'+str(time.time_ns()));stage.mkdir(parents=True)
 env=stage/'venv';source=stage/'source';out=source/'zpreview-site'
 e=dict(os.environ,RAYON_NUM_THREADS='1',CARGO_BUILD_JOBS='1',SITE_URL='https://docs.example.com/bookmarks/',PYTHONDONTWRITEBYTECODE='1',MALLOC_ARENA_MAX='1')
 def run(argv,label,cwd=None,extra=None):
  save(phase=label,stage=str(stage))
  with (stage/(label+'.log')).open('w') as f:r=subprocess.run(list(map(str,argv)),cwd=cwd,env=dict(e,**(extra or {})),stdout=f,stderr=subprocess.STDOUT,timeout=14400)
  assert r.returncode==0,label+' failed; '+str(stage/(label+'.log'))
 def manifest(root):
  return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for d in ['docs','scripts','hooks','overrides'] for p in (root/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}|{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.glob('mkdocs*.yml')}
 p=subprocess.run(['systemctl','is-active','bookmarks-upstream.timer'],capture_output=True,text=True)
 timer=p.stdout.strip()=='active'
 try:
  with ExitStack() as locks:
   for p in ['/srv/build-coordinator/heavy.lock',str(ROOT/'.build.lock')]:
    handle=locks.enter_context(Path(p).open('a'));fcntl.flock(handle,fcntl.LOCK_EX)
   # Capacity is checked before starting each actual heavy task.
   mem={l.split(':')[0]:int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines()};assert mem['MemAvailable']>=2*1024**3,'Insufficient host reserve'
   if timer:subprocess.run(['systemctl','stop','bookmarks-upstream.timer'],check=True)
   baseline=manifest(ROOT);(stage/'source-manifest.json').write_text(json.dumps(baseline,indent=2))
   run([ROOT/'.venv/bin/python','-m','venv',env],'create-env')
   run([env/'bin/python','-m','pip','install','--prefer-binary','mkdocs==1.6.1','mkdocs-material==9.8.0','pymdown-extensions','jieba','beautifulsoup4','lxml','PyYAML','requests','zensical=='+a.target],'install-env')
   run(['rsync','-a','--exclude=.venv','--exclude=.cache','--exclude=site','--exclude=zpreview-site','--exclude=logs','--exclude=__pycache__',str(ROOT)+'/',str(source)+'/'],'snapshot')
   run([env/'bin/python','scripts/gen_zpreview_config.py'],'config',source)
   run([env/'bin/zensical','build','-f','mkdocs.zpreview.yml'],'build',source)
   for label,argv in [('post',[env/'bin/python','scripts/postbuild.py','zpreview-site','--no-search']),('paths',[env/'bin/python','scripts/fix_formal_paths.py','zpreview-site']),('mirrors',[env/'bin/python','scripts/add_gh_mirror.py','zpreview-site'])]:run(argv,label,source)
   (out/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: https://docs.example.com/bookmarks/sitemap.xml\n')
   run([env/'bin/python','scripts/check_single_site.py','--tree','zpreview-site'],'contract',source)
   run([env/'bin/python','qa/check_navigation_build.py','zpreview-site','--config','mkdocs.zpreview.yml','--out',stage/'navigation.json'],'navigation',source)
   run(['/srv/site-archive/venv/bin/python',ROOT/'scripts/verify_upgrade_content.py'],'content',source,{'CUTOVER_ROOT':str(stage),'CUTOVER_REFERENCE':str(LIVE),'CUTOVER_REFERENCE_PREFIX':'/bookmarks/'})
   for width in [1440,1024,820,390]:
    run(['/srv/site-archive/venv/bin/python',ROOT/'scripts/check_upgrade_incremental.py','--mode','candidate','--width',width],'browser-'+str(width),source,{'CUTOVER_ROOT':str(stage),'CUTOVER_GENERATOR':'zensical-'+a.target})
   assert manifest(ROOT)==baseline,'Source changed during upgrade'
   run([ROOT/'.venv/bin/python','-m','pip','install','--only-binary=:all:','zensical=='+a.target],'runtime')
   run(['rsync','-a','--delete',str(out)+'/',str(LIVE)+'/'],'publish')
   save(phase='public-acceptance',published=True)
   run([ROOT/'.venv/bin/python','scripts/check_single_site.py','--tree',str(out),'--public'],'public-contract',ROOT)
   for width in [1440,1024,820,390]:
    run(['/srv/site-archive/venv/bin/python',ROOT/'scripts/check_upgrade_incremental.py','--mode','public','--width',width],'public-browser-'+str(width),ROOT,{'CUTOVER_ROOT':str(stage),'CUTOVER_GENERATOR':'zensical-'+a.target})
   run(['rsync','-a','--delete',str(out)+'/',str(ROOT/'zpreview-site')+'/'],'install-output')
   save(phase='complete',published=True,verified=True,finished=time.time());return 0
 except BaseException as exc:
  save(phase='blocked',error=type(exc).__name__+': '+str(exc),trace=traceback.format_exc(),finished=time.time());return 1
 finally:
  if timer:subprocess.run(['systemctl','start','bookmarks-upstream.timer'],check=True)
if __name__=='__main__':raise SystemExit(main())
