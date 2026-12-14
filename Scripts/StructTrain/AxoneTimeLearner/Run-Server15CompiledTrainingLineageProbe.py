"""Run the already compiled Qt-only lineage probe in a separate owned Job.

Compilation and its auxiliary process closure remain separate evidence.
This program creates no neuron, does not compile, and does not retry Train.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess

def need(value,reason):
    if not value:raise RuntimeError(reason)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--qualification',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();q=a.qualification.resolve(strict=True);out=a.output.resolve()
    need(socket.gethostname().upper()=='AQUA3060' and out.parent==Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews')
        and not out.exists(),'fresh_server15_qt_probe_output')
    v=json.loads(q.read_bytes())
    need(v['root_commit']=='fa7a4e57a45adcdc08ee15a947b48b6fd48245c9' and v['analysis_complete'] is True
        and v['compiler_returncode']==v['probe_returncode']==0 and v['checks_passed']==31
        and v['models_executed'] is False,'exact_compiled_qualification')
    for r in v['source_records']:
        f=q.parent/'source'/r['workspace_path']
        need(f.stat().st_size==r['bytes'] and sha(f)==r['sha256'],'qualified_source_changed')
    for r in [v['executable'],*v['dependencies']]:
        f=Path(r['path']);need(f.stat().st_size==r['bytes'] and sha(f)==r['sha256'],'compiled_dependency_changed')
    out.mkdir()
    env=dict(os.environ,PATH=r'C:\Qt\5.15.2\msvc2019_64\bin;'+os.environ.get('PATH',''))
    run=subprocess.run([v['executable']['path']],capture_output=True,env=env,cwd=out,timeout=30)
    (out/'stdout.log').write_bytes(run.stdout);(out/'stderr.log').write_bytes(run.stderr)
    need(run.returncode==0 and run.stdout.strip()==b'checks=31; neuron_models=0','compiled_qt_probe_failed')
    result=dict(kind='axone_compiled_training_lineage_probe',schema_version=1,analysis_complete=True,
        checks_passed=31,models_executed=False,compiled_by_this_job=False,full_sdk_compiled=False,
        full_exporter_executed=False,qualification=dict(path=str(q),sha256=sha(q)),executable=v['executable'],
        source_root_commit=v['root_commit'],producer_sha256=sha(Path(__file__)),scientific_verdict=None)
    with (out/'result.json').open('x',encoding='utf-8',newline='\n')as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result));return 0

if __name__=='__main__':raise SystemExit(main())
