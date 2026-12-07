from pathlib import Path
import sys,os,json,ctypes,traceback,shutil
sys.dont_write_bytecode=True
b=Path('C:/Projects/TimeLearnerWorker');c=b/'requests/classic-q3-full-primary-fq46';log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;actor=b/'source-windows-training-resources-fg7';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    api,k=_kernel();h=k.OpenProcess(0x101000,False,os.getpid());assert h
    try:write(c/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
    finally:k.CloseHandle(h)
    root=b/'jobs/classic-fresh-selection-q3-win-fg16';controls=b/'requests/classic-fresh-selection-q3-win-fg16';terminal=json.loads((root/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['validity']=='pending_full_primary_audit'and terminal['training_outcome']=='budget_exhausted'and terminal['job_sha256']=='4404473788adb0addc5d8b89004007a220a45373f253f4c52e601c64251c317f';assert not live(api,k,json.loads((controls/'python-controller-owner.json').read_bytes()));assert shutil.disk_usage(c).free>=2*1024**3
    sources={'producer.py':Path(__file__)};loaded=[]
    for phase in ['preflight','factor-preflight','train']:
        path=root/phase;assert not live(api,k,json.loads((path/'process/owned-process.json').read_bytes()));process=json.loads((path/'process-result.json').read_bytes())if(path/'process-result.json').is_file()else json.loads((path/'process/result.json').read_bytes());assert process['all_processes_closed']and process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured'
        for record in json.loads((path/'process/loaded-files.json').read_bytes()):
            f=Path(record['path']);assert file_record(f)==record;logical='actual-loaded-bytes/'+record['sha256'];sources[logical]=f;loaded.append(dict(phase=phase,file=record,primary_member=logical))
    for label,path in [('training-result',root),('original-controls',controls)]:
        for f in path.rglob('*'):
            if '.git'in f.relative_to(path).parts:continue
            assert not f.is_symlink()and not f.is_junction()
            if f.is_file():sources[label+'/'+f.relative_to(path).as_posix()]=f
    write(c/'loaded-files-inventory.json',loaded);sources['loaded-files-inventory.json']=c/'loaded-files-inventory.json';packed=create_native_bundle(sources,c/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);assert packed['archive_bytes']<=1024**3
    record=dict(kind='timelearner_Windows14_actual_repaired_q3_full_training_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(c/'packed'/n)for n in ['bundle.json','primary.tar.xz']},original_job_sha256=terminal['job_sha256'],original_native_execution_sha256=terminal['native_execution_sha256'],training_outcome='budget_exhausted',completed_boundary=False,all_original_processes_closed=True,all_actual_native_loaded_file_bytes_preserved=True,independent_full_primary_audit_pending=True,model_not_replaced=True,scientific_verdict=None);write(c/'producer-result.json',record);write(c/'terminal.json',dict(execution='completed',primary_collected=True,publication_and_full_audit_pending=True,members=len(packed['members'])))
except BaseException as e:
    write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
