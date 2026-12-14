"""Retain the bounded P6 recovery Job independently of an SSH observation."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
PREFLIGHT = DATA/'Reviews/p6-frozen-matrix-recovery-preflight-02'


def git(*args):
    p = subprocess.run([GIT,'-c','gc.auto=0','-C',str(CACHE),*args],capture_output=True,timeout=120)
    if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-1000:])
    return p.stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--producer-commit', required=True)
    p.add_argument('--check-only', action='store_true')
    args = p.parse_args()
    job = json.loads((PREFLIGHT/'result.json').read_bytes())
    proof = json.loads((PREFLIGHT/'stdout.log').read_bytes())
    if not (job['all_processes_closed'] and job['returncode'] == 0 and not job['descendants_terminated'] and
            proof['analysis_complete'] and proof['models_executed_by_preflight'] is False):
        raise RuntimeError('P6 real closed preflight required')
    for name in ['p6_frozen_reader_bootstrap.py','Resume-Server15P6FrozenMatrix.py',Path(__file__).name]:
        raw = git('show',args.producer_commit+':'+SCRIPTS+name)
        if raw != Path(__file__).with_name(name).read_bytes():raise RuntimeError('Unpublished owner package: '+name)
        if name != Path(__file__).name and raw != git('show',proof['producer_commit']+':'+SCRIPTS+name):
            raise RuntimeError('Recovery implementation differs from the real preflight: '+name)
    source = CONTROL/'p7-engineering-pipeline-source-01/source'
    worker = source/SCRIPTS/'windows_owned_worker.py'
    if worker.read_bytes() != git('show','d85617e44f8f343ed4266306393785b5d61bf0f5:'+SCRIPTS+'windows_owned_worker.py'):
        raise RuntimeError('Qualified Windows Job implementation changed')
    if args.check_only:
        print(json.dumps({'owner_package_verified':True,'models_executed':False}));return 0
    sys.path.insert(0,str(source))
    spec = importlib.util.spec_from_file_location('P6_recovery_owned_worker',worker)
    module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    with module.OwnedWorker(python=sys.executable,
        entry=Path(__file__).with_name('Resume-Server15P6FrozenMatrix.py'),
        arguments=['--producer-commit',args.producer_commit],
        output=DATA/'Reviews/p6-frozen-matrix-recovery-owner-01',
        memory_bytes=22*1024**3,maximum_processes=64,maximum_wall_seconds=604800) as owned:
        result = owned.wait()
    print(json.dumps(result),flush=True)
    return 0 if result['returncode'] == 0 and result['all_processes_closed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
