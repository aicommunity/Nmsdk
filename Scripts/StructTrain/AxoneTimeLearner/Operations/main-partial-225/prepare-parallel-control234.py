"""Publish corrected metadata for exactly40 never-started parallel controls."""
import ast,hashlib,importlib.util,json,os,re,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=CTL/'qualified-control234-source-02';out=CTL/'qualified-control234-parallel-preparation-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import qualified_axone_runtime as q
import qualified_runtime_control as c
from qualified_control_prestart import PARALLEL_PROOF
state=dict(kind='axone_parallel_control_metadata_preparation',finished=False,complete=False,models_executed=False,tests=[],new_claims_created=0)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def ref(path):return dict(archive_relative=path.relative_to(DATA).as_posix(),**q.record(path))
save()
try:
    before=source_closure(SDK);manifest=q.read(SOURCE/'source.json');new=manifest['producer_source_commit']
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw,filename=r['name'])
    for name in ('test_qualified_runtime_control.py','test_qualified_control_native_role.py','test_peer_main_evaluation.py','test_peer_main_publication.py'):
        folder=DATA/'Reviews'/('parallel234-'+Path(name).stem+'-01')
        with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
        state['tests'].append(dict(name=name,tests_passed=int(count[1]),owned_job=job));save()
    proof=dict(kind='axone_qualified_control_parallel_archive_prestart_recovery',complete=False,models_executed=False,
        all40_native_attempts_not_started=False,previous_source_commit='16ff659ada0b29c0827a2f1b73fa68210b45b6c9',new_source_commit=new,
        primary_claims_released=False,execution_limits_modified=False,cases=[],preflight_failures=[])
    for node,tag in c.NODES.items():
        report=CTL/('parallel-prestart234-'+tag+'-01.json');v=q.read(report)
        assert v['execution_node']==node and v['complete']and not v['models_executed']
        assert len(v['tasks'])==(2 if tag=='n15'else 1)
        for r in v['tasks']:assert r['state']==3 and r['last_result']==1 and r['group_stage_absent']and r['group_registry_absent']and 'qualified_axone_runtime_control_group_serial_all_samples'in r['stderr']
        proof['preflight_failures'].append(dict(execution_node=node,report=dict(path=str(report),**q.record(report))))
    for root,tag in [('b80d969b','n15'),('63e99adf','n15'),('b80d969b','n08'),('b80d969b','n14')]:
        olddir=EXCHANGE/'Control/qualified-runtime-controls-v2'/root/tag
        for i in range(10):
            v=q.read(olddir/('p'+str(i).zfill(2)+'.json'));claim=q.reference(DATA,v['primary_claim']);q.reference(DATA,v['capacity_ticket'])
            assert not claim.with_suffix('.started.json').exists()and not(DATA/'NativeChecks'/v['attempt_id']).exists()
            proof['cases'].append(dict(attempt_id=v['attempt_id'],primary_claim=v['primary_claim'],capacity_ticket=v['capacity_ticket'],original_contract=dict(path=str(olddir/('p'+str(i).zfill(2)+'.json')),**q.record(olddir/('p'+str(i).zfill(2)+'.json')))))
    assert len(proof['cases'])==40
    proof.update(complete=True,all40_native_attempts_not_started=True);path=DATA/PARALLEL_PROOF;c.write(path,proof)
    records=[]
    for name in c.PRODUCERS:
        raw=(SOURCE/name).read_bytes().replace(b'\r\n',b'\n');records.append(dict(workspace_path=c.SCRIPTS+name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    for root,tag in [('b80d969b','n15'),('63e99adf','n15'),('b80d969b','n08'),('b80d969b','n14')]:
        olddir=EXCHANGE/'Control/qualified-runtime-controls-v2'/root/tag;directory=EXCHANGE/'Control/qualified-runtime-controls-v3'/root/tag;directory.mkdir(parents=True)
        generated=out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/qualified-runtime-controls-v3'/root/tag;generated.mkdir(parents=True)
        index=q.read(olddir/'index.json');index.update(producer_root_commit=new,metadata_revision='archive-role-v3',contracts={})
        for role in ['serial']+['p'+str(i).zfill(2)for i in range(10)]:
            raw=(olddir/(role+'.json')).read_bytes()
            if role!='serial':
                v=json.loads(raw);v.update(producer_root_commit=new,producer_records=records,metadata_revision='archive-role-v3',parallel_prestart_recovery=ref(path));c.validate(v,v['execution_node']);raw=(json.dumps(v,indent=2)+'\n').encode()
            (directory/(role+'.json')).write_bytes(raw);(generated/(role+'.json')).write_bytes(raw);index['contracts'][role]=q.record(directory/(role+'.json'))
        c.write(directory/'index.json',index);(generated/'index.json').write_bytes((directory/'index.json').read_bytes())
    assert source_closure(SDK)==before
    state.update(complete=True,producer_source_commit=new,tests_passed=sum(x['tests_passed']for x in state['tests']),compiled_source_unchanged=True,parallel_attempts_never_started=40)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
