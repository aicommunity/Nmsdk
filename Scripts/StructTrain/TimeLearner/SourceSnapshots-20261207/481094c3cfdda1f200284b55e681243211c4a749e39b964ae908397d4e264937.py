from pathlib import Path
import sys,os,json,time,traceback,shutil
sys.dont_write_bytecode=True
base=Path('/media/user/Data/TimeLearnerRefactor');actor=base/'source-fourth-prefix-analysis-m40-fq9';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.external_archive import store,materialize
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_evidence import load
nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');out=base/'readbacks/repaired-q3-DATA-projection-fq16';out.mkdir()
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    catalog=nas/'experiments/2026-11-26/Classic-repaired-q3-full-audit-jump12-fq13.json';begun=time.monotonic()
    while not catalog.is_file():
        assert time.monotonic()-begun<600,'source_audit_publication_timeout';time.sleep(5)
    record=load(catalog);assert record['all2615_original_primary_members_restored']and record['auditor_all_processes_closed']and not record['completed_boundary']
    for n,r in record['objects'].items():materialize(r,out/'audit-package'/n,nas)
    reader=restore_native_bundle(out/'audit-package/bundle.json',out/'audit-restored');assert reader['archive_members_verified']==record['members'];write(out/'audit-restoration.json',reader)
    proof=load(out/'audit-restored/auditor/full-primary-audit.json');assert file_record(out/'audit-restored/auditor/full-primary-audit.json')['sha256']==record['full_primary_audit']['sha256'];assert proof['training_outcome']=='budget_exhausted'and not proof['completed_boundary']and proof['training_audit']['model_revision']==record['actual_model_revision']
    native=base/'readbacks/classic-fresh-selection-q3-m40-ez17/train/native';assert inspect(native.parent/'process/contained')['all_processes_closed'];execution=load(native/'execution.json');assert execution['sha256']=='12f41faa54c1be6a833210d101fb33f7e3404102b742df92f51f873e97dcd35f'and execution['job_sha256']==record['source_job_sha256']and execution['model_revision']==record['actual_model_revision']
    primary_catalog=load(nas/record['source_catalog']);materialize(primary_catalog['objects']['bundle.json'],out/'original-primary-bundle.json',nas);member=load(out/'original-primary-bundle.json')['members']['training-result/train/native/train_stopped_state.json'];source=native/'train_stopped_state.json';assert member['bytes']==1206455851 and source.stat().st_size==member['bytes']
    available=int(next(v.split()[1]for v in Path('/proc/meminfo').read_text().splitlines()if v.startswith('MemAvailable:')))*1024;assert available>=22*1024**3 and shutil.disk_usage(out).free>=12*1024**3
    write(out/'request.json',dict(source=str(source),expected_bytes=member['bytes'],expected_sha256=member['sha256'],prior_full_primary_audit_catalog=file_record(catalog),actual_model_revision=record['actual_model_revision'],source_training_outcome='budget_exhausted',original_training_group_closed=True,concurrent_native_training_preserved=True,admission=dict(available_memory_bytes=available,projection_process_memory_bytes=16*1024**3,controller_memory_bytes=2*1024**3,existing_native_training_maximum_bytes=16*1024**3,source_and_runtime_read_only=True)))
    runtime=dict(schema_version=2,source_closure=dict(role='audited_actual_stopped_model_physical_projection',operator_commit='cbeb2119bac0ec30a13a57896d99b2de40b48e05'),executable=file_record(Path(sys.executable)),app_ini=file_record(out/'request.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='physical_data_preparation_no_native_training_or_evaluation'));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
    arguments=['-B','-m','Scripts.StructTrain.TimeLearner.physical_data_projection',str(source),str(out/'physical-model-DATA.json'),'--expected-bytes',str(member['bytes']),'--expected-sha256',member['sha256'],'--maximum-source-bytes',str(4*1024**3),'--maximum-output-bytes',str(128*1024**2),'--receipt',str(out/'projection.json')]
    def monitor(state):assert shutil.disk_usage(out).free>=10*1024**3,'projection_disk_guard'
    result=execute(runtime,arguments,actor,out/'process',7200,memory_bytes=16*1024**3,tasks=64,cooperative_capture=False,monitor=monitor);write(out/'process-result.json',result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured'
    projection=load(out/'projection.json');assert projection['model_revision']==record['actual_model_revision']and projection['source_unchanged']and not projection['native_import_verified']and not projection['training_certificate_transferred'];objects={n:store(out/n,nas)for n in ['physical-model-DATA.json','projection.json','request.json','audit-restoration.json','process-result.json','runtime.json']}
    destination=nas/'experiments/2026-11-26/Classic-repaired-q3-actual-physical-DATA-fq16.json';write(destination,dict(kind='timelearner_actual_audited_classic_q3_solo_DATA_preparation',schema_version=1,objects=objects,source_catalog=file_record(catalog),source_primary_catalog=record['source_catalog'],actual_model_revision=projection['model_revision'],source_training_outcome='budget_exhausted',source_completed_boundary=False,source_model_epoch=61,prior_history_epoch=60,source_history_retained=True,source_unchanged=True,native_import_verified=False,training_certificate_transferred=False,classification_not_yet_measured=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',catalog=file_record(destination),native_import_and_evaluation_pending=True));print(json.dumps(dict(catalog=file_record(destination),model=projection['output'])))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
