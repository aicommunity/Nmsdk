"""Preserve four malformed seals and append corrected seals of unchanged Native."""
import argparse,ast,contextlib,hashlib,importlib.util,io,json,os,re,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=CTL/'qualified-control234-source-01';out=CTL/'qualified-control234-role-recovery-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import qualified_axone_runtime as q
spec=importlib.util.spec_from_file_location('recovery_role_seal',SOURCE/'Seal-Server15Attempt.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
state=dict(kind='axone_qualified_control_native_role_recovery',finished=False,complete=False,models_executed=False,cases={},tests=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
def ref(path):return dict(archive_relative=path.relative_to(DATA).as_posix(),**q.record(path))
save()
try:
    before=source_closure(SDK);manifest=q.read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw,filename=r['name'])
    for name in ('test_qualified_control_native_role.py','test_qualified_runtime_control.py','test_qualified_axone_runtime.py'):
        folder=DATA/'Reviews'/('native-role234-'+Path(name).stem+'-01')
        with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
        state['tests'].append(dict(name=name,tests_passed=int(count[1]),owned_job=job));save()
    seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
    for label in sorted(q.ROLE_RECOVERY_LABELS):
        pointer=DATA/'Seals'/label/'pointer.archive.json';raw=pointer.read_bytes();old=q.read(pointer);attempt=DATA/'NativeChecks'/label
        old_manifest=DATA/old['manifest_relative'];old_manifest_raw=old_manifest.read_bytes();m=q.read(old_manifest)
        assert q.record(old_manifest)==old['manifest']and m['status']==old['status']and old['status']['role']=='serial'
        inventory,total=seal.inventory(attempt,4*1024**3,20000)
        assert inventory==m['files']and total==m['total_bytes']==old['total_bytes']and len(inventory)==m['file_count']==old['file_count']
        desired=dict(old['status'],role='native');assert seal.terminal(attempt,'native')==desired
        args=argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=attempt,
            seal_id=label+'-native-role-v2',role='native',maximum_bytes=4*1024**3,maximum_files=20000)
        with contextlib.redirect_stdout(io.StringIO()):seal.seal(args)
        corrected=DATA/'Seals'/(label+'-native-role-v2')/'pointer.archive.json'
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=args.archive_id,verify_pointer=corrected,maximum_bytes=4*1024**3,maximum_files=20000))
        assert pointer.read_bytes()==raw and old_manifest.read_bytes()==old_manifest_raw
        state['cases'][label]=dict(original_pointer=ref(pointer),corrected_pointer=ref(corrected),original_bytes_unchanged=True,full_inventory_unchanged=True);save()
    assert source_closure(SDK)==before
    state.update(complete=True,producer_source_commit=manifest['producer_source_commit'],compiled_source_unchanged=True,
        tests_passed=sum(x['tests_passed']for x in state['tests']))
    state['finished']=True
    with (DATA/q.ROLE_RECOVERY_PROOF).open('xb')as f:f.write((json.dumps(state,indent=2)+'\n').encode())
    for label in sorted(q.ROLE_RECOVERY_LABELS):q.control_native_pointer(DATA,label)
except Exception:state.update(complete=False,error=traceback.format_exc())
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
