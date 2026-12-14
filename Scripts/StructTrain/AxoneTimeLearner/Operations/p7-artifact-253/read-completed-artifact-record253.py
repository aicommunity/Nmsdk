"""Consume completed252 byte checks; preserve its reserved-result-name refusal."""
import hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')

def worker():
    out=Path.cwd();state=dict(kind='axone_P7_completed252_record_consumption',finished=False,complete=False,models_executed=False,
        build_repeated=False,compiler_or_probe_executed=False,source_closure_repeated=False,original252_owner_promoted=False,
        full_runtime_or_one_plus_ten_accepted=False,P7_scientific_admitted=False)
    save(out/'verification.json',state)
    try:
        owner=CTL/'p7-sdk244-completed-artifact252-owner-01/result.json';o=read(owner);job=o['owned_job']
        proof=DATA/'Reviews/p7-sdk244-completed-artifact252-01/result.json';v=read(proof)
        inventory=proof.parent/'runtime-files.json';files=read(inventory)
        assert o['finished']is True and o['complete']is False and o['models_executed']is False and o['build_repeated']is False
        assert o['producer_source_commit']=='b87322ea395d5944fa7110941be4098cdf796dda'
        assert job['execution']=='completed'and job['validity']=='invalid_or_incomplete'and job['returncode']==0
        assert job['all_processes_closed']is True and job['descendants_terminated']is False and job['job_pids_after_main_signal']==[]
        assert 'File exists'in job['reason']and 'result.json'in job['reason']and job['descendants_at_main_exit']==[]
        assert v['finished']is True and v['complete']is True and v['models_executed']is False and v['build_repeated']is False
        assert v['compiler_or_probe_executed']is False and v['original_build_owner_promoted']is False
        assert v['full_runtime_or_one_plus_ten_accepted']is False and v['P7_scientific_admitted']is False
        assert v['compiled_root_commit']=='3cafcc704788a8d29f092c2e701ffaea7d4c82a4'and v['source_and_runtime_unchanged']is True
        assert v['full_sdk_compiled']is True and v['actual_P7_translation_unit_compiled']is True and v['original_244_failure_preserved']is True
        assert record(inventory)==v['runtime_inventory_record']and len(files)==v['runtime_file_count']==32
        assert v['evidence']=={p:record(Path(p))for p in v['evidence']}
        runtime=DATA/'Runtime/3cafcc70-retained-p7-release-01'
        assert files=={p.relative_to(runtime).as_posix():record(p)for p in runtime.rglob('*')if p.is_file()}
        old=read(CTL/'p7-sdk244-build-owner-01/result.json');assert old['finished']is True and old['complete']is False
        assert old['build_owned_job']==v['original_build_owned_job']and old['build_owned_job']['descendants_terminated']is True
        refs=[dict(path=str(p),**record(p))for p in(owner,proof,inventory)]
        state.update(complete=True,compiled_root_commit=v['compiled_root_commit'],completed244_artifacts_accepted=True,
            full_sdk_compiled=True,actual_P7_translation_unit_compiled=True,runtime_file_count=32,
            original244_failure_preserved=True,original252_failure_preserved=True,
            original252_job_all_processes_closed_without_force=True,completed252_evidence_consumed_without_repeating_Git_checks=True,evidence=refs,
            scope='Accept completed244 build artifacts through actual completed252 checks; no runtime execution or current-source admission')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'verification.json',state);return 0 if state['complete']else 1

def main():
    config=read(CTL/'p7-artifact253-source-01/source.json');own=Path(__file__);assert record(own)==config['entry_record']
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    pack=CTL/config['pack']['name'];assert record(pack)=={k:config['pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner','index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    raw=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner','show',config['producer_source_commit']+':'+config['workspace_path']],creationflags=0x08000000)
    assert own.read_bytes().replace(b'\r\n',b'\n')==raw
    out=CTL/'p7-completed-artifact253-owner-01';assert not out.exists();out.mkdir()
    state=dict(kind='axone_P7_completed252_record_consumption_owner',finished=False,complete=False,models_executed=False,
        build_repeated=False,producer_source_commit=config['producer_source_commit']);save(out/'result.json',state)
    try:
        review=DATA/'Reviews/p7-completed-artifact253-01'
        with OwnedWorker(python=sys.executable,entry=own,arguments=['--worker'],output=review,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1200)as w:job=w.wait()
        state['owned_job']=job;save(out/'result.json',state)
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
        r=read(review/'verification.json');assert r['finished']is True and r['complete']is True
        state.update(complete=True,readback_record=dict(path=str(review/'verification.json'),**record(review/'verification.json')),
            full_runtime_or_one_plus_ten_accepted=False,P7_scientific_admitted=False,original_failed_owners_preserved=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
