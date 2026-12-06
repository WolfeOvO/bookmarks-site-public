"""Refuse builds outside the verified deployment host; no override switch.

The deployment host identity (hostname, machine-id, label) is supplied by the
operator's deployment environment; this repository does not publish it.
"""
from pathlib import Path
import os,socket,sys

ENV_HOSTNAME='SITE_DEPLOY_HOSTNAME'
ENV_MACHINE_ID='SITE_DEPLOY_MACHINE_ID'
ENV_LABEL='SITE_DEPLOY_HOST_LABEL'

def expected_host():
    return os.environ.get(ENV_HOSTNAME,'').strip(),os.environ.get(ENV_MACHINE_ID,'').strip()

def deployment_label():
    return os.environ.get(ENV_LABEL,'').strip() or 'the deployment host'

def is_deployment_host():
    hostname,machine_id=expected_host()
    if not hostname or not machine_id:
        return False
    try:
        actual=Path('/etc/machine-id').read_text().strip()
    except OSError:
        return False
    return actual==machine_id and socket.gethostname()==hostname

def require_build_host():
    if not is_deployment_host():
        print('拒绝构建：储物间只允许在部署机 '+deployment_label()+' 构建；主控只协调和传源码。',file=sys.stderr)
        raise SystemExit(78)
    return expected_host()[0]
if __name__=='__main__':
    require_build_host()
    print('BUILD_HOST_OK: 部署机 '+deployment_label())
