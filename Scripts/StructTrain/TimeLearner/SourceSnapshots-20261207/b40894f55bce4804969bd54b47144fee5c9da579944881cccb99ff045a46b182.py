from pathlib import Path
import sys,os,json,time,subprocess,traceback,shutil
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-operators/primary-audit-fp37')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.runtime import file_record
base=Path('/home/user/timelearner-refactor');source=base/'readbacks/repaired-q3-recognition-jump12-fq20';out=Path('/home/user/Nmsdk-experiments/repaired-q3-recognition-primary-fq43');out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;nas=Path('/mnt/nmsdk-structtrain-archive')
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));write(out/'waiting.json',dict(source=str(source),reason='wait_for_closed_native_pipeline_then_collect_all_inputs_and_regular_glog_alias_bytes',maximum_wait_seconds=12600));begun=time.monotonic()
    while True:
        assert time.monotonic()-begun<12600,'native_pipeline_wait_timeout';assert shutil.disk_usage(out).free>=40*1024**3,'disk_admission'
        state=subprocess.run(['systemctl','--user','show','timelearner-jump12-q3-recognition-fq20.service','--property=MainPID','--value'],capture_output=True,text=True);assert state.returncode==0
        if state.stdout.strip()=='0':
            assert(source/'terminal.json').is_file(),'source_pipeline_ended_without_native_terminal';break
        time.sleep(10)
    terminal=json.loads((source/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['source_training_outcome']=='budget_exhausted'and terminal['actual_original_epoch']==61 and not terminal['training_completed'];roots=[('coordinator',source)];groups=[]
    for stage in terminal['stages']:
        phase=stage['phase'];output=Path(stage['output']);assert output.parent==base/'readbacks';assert inspect(output/'process/contained')['all_processes_closed'];groups.append((phase,output/'process'))
        roots.append(('runs/'+phase,output));controls=base/'requests'/output.name;assert controls.is_dir();roots.append(('controls/'+phase,controls));inputs=output.with_name(output.name+'-inputs')
        if inputs.exists():roots.append(('inputs/'+phase,inputs))
    files={'producer.py':Path(__file__),'native-coordinator.py':Path('/home/user/Nmsdk-experiments/timelearner-Jump12-repaired-q3-recognition-fq20.py')};aliases=[]
    for label,root in roots:
        for f in root.rglob('*'):
            if '.git'in f.relative_to(root).parts:continue
            logical=label+'/'+f.relative_to(root).as_posix()
            if f.is_symlink():
                target=f.resolve(strict=True);assert f.name=='NeuroModeler.INFO'and target.parent==f.parent and target.is_relative_to(root)and target.is_file()and not target.is_symlink();aliases.append(dict(path=logical,original_link=str(f.readlink()),resolved=file_record(target),archived_as_regular_bytes=True));files[logical]=target
            elif f.is_file():files[logical]=f
    loaded=[]
    for phase,folder in groups:
        result=json.loads((folder/'result.json').read_bytes())if(folder/'result.json').is_file()else json.loads((folder.parent/'process-result.json').read_bytes());assert result['all_processes_closed']and result['returncode']==0 and result['runtime_provenance']=='loaded_files_captured'
        for row in json.loads((folder/'loaded-files.json').read_bytes()):
            f=Path(row['path']);assert file_record(f)==row;loaded.append(dict(phase=phase,record=row,primary_member='actual-loaded-bytes/'+row['sha256']));files['actual-loaded-bytes/'+row['sha256']]=f
    write(out/'glog-aliases.json',aliases);write(out/'loaded-files-inventory.json',loaded);files['glog-aliases.json']=out/'glog-aliases.json';files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';assert sum(f.stat().st_size for f in files.values())<=8*1024**3,'source_collection_size_budget';packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);assert shutil.disk_usage(out).free>=33*1024**3;objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};catalog=nas/'experiments/2026-11-26/Classic-repaired-q3-recognition-collected-jump12-fq43.json';record=dict(kind='timelearner_actual_classic_q3_native_recognition_complete_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects=objects,all_original_native_groups_and_controller_closed=True,all_conversion_and_threshold_input_carriers_included=True,all_actual_native_loaded_file_bytes_included=True,alias_mode='retain-regular-glog-aliases-v1',native_pipeline_completed=True,original_post_native_collection_failure_retained=(source/'failure.json').exists(),stages=terminal['stages'],source_training_outcome='budget_exhausted',source_model_epoch=61,training_completed=False,independent_restoration_pending=True,scientific_verdict=None);write(catalog,record);write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),members=len(packed['members']),independent_restoration_pending=True))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
