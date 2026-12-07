from pathlib import Path
import sys,os,json,datetime,traceback
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/Nmsdk-operators/primary-audit-fp37')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.runtime import file_record
b=Path('/home/user/Nmsdk-experiments/repaired-q3-full-primary-audit-fp40')
out=Path('/home/user/Nmsdk-experiments/repaired-q3-audit-publication-fq13');out.mkdir()
nas=Path('/mnt/nmsdk-structtrain-archive')
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    terminal=json.loads((b/'terminal.json').read_bytes());assert terminal['full_primary_audit_complete']
    group=inspect(b/'process/contained');assert group['all_processes_closed']
    process=json.loads((b/'process-result.json').read_bytes());assert process['execution']=='completed'and process['returncode']==0 and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
    audit=json.loads((b/'full-primary-audit.json').read_bytes());assert audit['training_outcome']=='budget_exhausted'and not audit['completed_boundary']and audit['training_audit']['model_revision']=='37171255e3b48254910796f7cb40d05fa0e31aca3cccf3b328dba5ec08b71050'
    files={}
    for p in b.iterdir():
        if p.is_file():files['auditor/'+p.name]=p
    for p in (b/'process').rglob('*'):
        assert not p.is_symlink()
        if p.is_file():files['auditor/process/'+p.relative_to(b/'process').as_posix()]=p
    loaded=json.loads((b/'process/loaded-files.json').read_bytes());loaded_objects=[]
    for r in loaded:
        p=Path(r['path']);record=file_record(p);assert record['sha256']==r['sha256']and record['size']==r['size'];loaded_objects.append(dict(declared=r,object=store(p,nas)))
    write(out/'auditor-loaded-bytes.json',dict(files=loaded_objects,all_actual_auditor_loaded_file_bytes_stored=True))
    files['auditor-loaded-bytes.json']=out/'auditor-loaded-bytes.json'
    bundle=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
    objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']}
    catalog=nas/'experiments/2026-11-26/Classic-repaired-q3-full-audit-jump12-fq13.json'
    record=dict(kind='timelearner_actual_classic_repaired_q3_full_primary_audit',schema_version=1,objects=objects,members=len(bundle['members']),source_catalog='experiments/2026-11-26/Classic-repaired-q3-collected-primary-fp36.json',full_primary_audit=file_record(b/'full-primary-audit.json'),source_job_sha256='02aa0843b2b4f116fb926d0f583853866e2455ea3ff4cb8ed8d5305c4dc26ae7',actual_model_revision=audit['training_audit']['model_revision'],training_outcome=audit['training_outcome'],completed_boundary=False,certificate_present=False,all2615_original_primary_members_restored=True,source_primary_expanded_bytes=3448374835,all_actual_auditor_loaded_file_bytes_stored=True,auditor_group_binding=group['binding'],auditor_all_processes_closed=True,classification_not_yet_measured=True,independent_archive_restoration_pending=True,scientific_verdict=None)
    write(catalog,record);write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),members=len(bundle['members']),classification_not_yet_measured=True));print(json.dumps(dict(catalog=file_record(catalog),members=len(bundle['members']))))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
