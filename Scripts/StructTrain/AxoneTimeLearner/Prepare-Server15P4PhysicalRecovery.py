"""Materialize and qualify exact published recovery sources, then bind configs.

No C++ compilation, model execution, claim release or Train occurs here.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import uuid

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
SELF=SCRIPTS+'Prepare-Server15P4PhysicalRecovery.py'
BRANCH='work/axone_timelearner/177-p4-physical-recovery'
def need(v,reason):
    if not v:raise RuntimeError(reason)
def git(repo,*args):
    q=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True,timeout=180)
    need(q.returncode==0,q.stderr.decode(errors='replace'));return q.stdout
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();need(socket.gethostname().upper()=='AQUA3060'and out.parent==CONTROL and not out.exists(),'fresh_server15_recovery_source')
    out.mkdir();result=dict(kind='axone_main_physical_recovery_source_preparation',schema_version=1,analysis_complete=False,
        root_commit=a.root_commit,models_executed=False,cpp_compiled=False,new_training=False,scientific_verdict=None,
        producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    try:
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        pins={n:git(ROOT,'ls-tree',a.root_commit,n).decode().split()[2]for n in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        source=out/'source';source.mkdir();records=[]
        def materialize(name):
            parts=name.split('/');module='Bin' if parts[0]=='Bin' else ('Libraries/Nmsdk-PulseLib'if name.startswith('Libraries/Nmsdk-PulseLib/')else None)
            repo,head,member=(ROOT/module,pins[module],name[len(module)+1:])if module else(ROOT,a.root_commit,name)
            raw=git(repo,'show',head+':'+member);target=source/name
            if target.exists():need(target.read_bytes()==raw,'duplicate_source_changed');return raw
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            if name.endswith('.py'):ast.parse(raw,filename=name)
            records.append(dict(workspace_path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()));return raw
        materialize(SCRIPTS+'main_physical_recovery.py')
        sys.path.insert(0,str(source))
        from Scripts.StructTrain.AxoneTimeLearner import main_physical_recovery as recovery
        for name in recovery.FILES:materialize(name)
        need((source/SELF).read_bytes()==Path(__file__).read_bytes(),'registered_recovery_preparer')
        names=git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines()
        for name in names:
            if name.endswith('.py'):materialize(name)
        index_name=recovery.BASE+'P4/main-axone-training-index.json';index=json.loads(materialize(index_name))
        for selected in recovery.IDS:
            record=index['configurations'][selected];config=json.loads(materialize(record['workspace_path']))
            materialize(config['source_condition_record']['workspace_path']);materialize(config['corpus_record']['workspace_path'])
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity,record as capacity_record
        pool=DiskCapacity(CONTROL/'main-capacity-v1');attempt='inputs-'+out.name
        ticket=pool.reserve(attempt,'p4_physical_recovery_source',a.root_commit,256*1024**2,str(uuid.uuid4()),purpose='analysis')
        result['analysis_capacity_ticket']=dict(path=str(ticket),**capacity_record(ticket))
        tests=subprocess.run([sys.executable,'-I','-S','-B','-c',
            'import sys,unittest;sys.path.insert(0,'+repr(str(source))+');s=unittest.defaultTestLoader.loadTestsFromName("Scripts.StructTrain.AxoneTimeLearner.test_main_physical_recovery");r=unittest.TextTestRunner(verbosity=2).run(s);raise SystemExit(not r.wasSuccessful())'],capture_output=True,timeout=120)
        (out/'tests.stdout.log').write_bytes(tests.stdout);(out/'tests.stderr.log').write_bytes(tests.stderr)
        normalized=tests.stderr.replace(b'\r\n',b'\n')
        need(tests.returncode==0 and b'Ran 10 tests' in normalized and b'\nOK\n' in normalized and b'skipped='not in normalized,'recovery_domain_tests_failed')
        recipe=recovery.generate(source,out/'generated',DATA/'Experiments'/attempt)
        for r in records:need(hashlib.sha256((source/r['workspace_path']).read_bytes()).hexdigest()==r['sha256'],'qualified_source_changed')
        result.update(analysis_complete=True,source_records=records,module_commits=pins,domain_tests=10,
            generated_conditions=len(recipe['conditions']),input_bundles=recipe['external_data_inputs'],
            generated_protocol=recovery.PROTOCOL,scope='Source/data binding only; ten real Native reconstructions and independent archive verification remain required.')
    except Exception:result['error']=traceback.format_exc()
    raw=(json.dumps(result,indent=2)+'\n').encode();(out/'result.json').write_bytes(raw)
    if 'analysis_capacity_ticket' in result:
        evidence=DATA/'Experiments'/('inputs-'+out.name);evidence.mkdir(exist_ok=True)
        (evidence/'result.json').write_bytes(raw)
        for name in ('tests.stdout.log','tests.stderr.log'):
            if (out/name).exists():(evidence/name).write_bytes((out/name).read_bytes())
    print(json.dumps({k:result.get(k)for k in ('analysis_complete','domain_tests','generated_conditions','error')}))
    return 0 if result['analysis_complete']else 1
if __name__=='__main__':raise SystemExit(main())
