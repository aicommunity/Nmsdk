from pathlib import Path
import sys,os,json,time,subprocess,traceback
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-operators/primary-audit-fp37')
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import store
out=Path('/home/user/Nmsdk-experiments/branch-fourth-primary-jump12-fq35');out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    suite=Path('/home/user/Nmsdk-experiments/branch-fourth-history-jump12-fq2');baseline=Path('/home/user/Nmsdk-experiments/branch-a71-baseline-jump12-fp9');begun=time.monotonic()
    write(out/'waiting.json',dict(source=str(suite),reason='wait_for_all_four_native_cases_and_original_parent_to_close',maximum_wait_seconds=9000))
    while True:
        assert not(suite/'failure.json').exists()and time.monotonic()-begun<9000
        active=subprocess.run(['systemctl','--user','show','timelearner-jump12-fourth-suite-fq2.service','--property=MainPID','--value'],capture_output=True,text=True);assert active.returncode==0
        if(suite/'terminal.json').is_file()and active.stdout.strip()=='0':break
        time.sleep(5)
    terminal=json.loads((suite/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['cases']==4 and terminal['full_observations']==32;assert json.loads((baseline/'terminal.json').read_bytes())['all_eight_waveforms_and_events_preserved'];groups=[baseline/'run/process/contained',*[suite/n/'run/process/contained'for n in ['t800-reset','t800-preserve','t880-reset','t880-preserve']]]
    for group in groups:assert inspect(group)['all_processes_closed']
    sources={'producer.py':Path(__file__),'source-long-reset-job.json':baseline/'run/native/job.json'};aliases=[]
    for role,root in [('fourth-history',suite)]:
        for p in root.rglob('*'):
            if '.git'in p.relative_to(root).parts:continue
            logical=role+'/'+p.relative_to(root).as_posix()
            if p.is_symlink():
                target=p.resolve(strict=True);assert p.name=='NeuroModeler.INFO'and target.parent==p.parent and target.is_relative_to(root)and target.is_file()and not target.is_symlink();aliases.append(dict(path=logical,original_link=str(p.readlink()),resolved=file_record(target),archived_as_regular_bytes=True));sources[logical]=target
            elif p.is_file():sources[logical]=p
    loaded={}
    for group in groups:
        for row in json.loads((group.parent/'loaded-files.json').read_bytes()):
            f=Path(row['path']);assert file_record(f)==row;key='actual-loaded-bytes/'+row['sha256'];assert key not in loaded or loaded[key]==row;loaded[key]=row;sources[key]=f
    write(out/'loaded-files-inventory.json',loaded);write(out/'glog-aliases.json',aliases);sources['loaded-files-inventory.json']=out/'loaded-files-inventory.json';sources['glog-aliases.json']=out/'glog-aliases.json'
    packed=create_native_bundle(sources,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(out/'producer-result.json',dict(kind='timelearner_Worker4_complete_baseline_and_fourth_history_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},baseline_observations=8,fourth_observations=32,all_original_process_groups_closed=True,all_actual_native_loaded_file_bytes_retained=True,alias_mode='retain-regular-glog-aliases-v1',independent_restoration_and_prefix_analysis_pending=True,new_training=False,scientific_verdict=None));nas=Path('/mnt/nmsdk-structtrain-archive');record=json.loads((out/'producer-result.json').read_bytes());record['objects']={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};record.update(kind='timelearner_Jump12_complete_fourth_history_primary',baseline_observations_in_this_bundle=0,baseline_catalog='experiments/2026-11-26/Jump12-baseline-collected-primary-fp38.json');catalog=nas/'experiments/2026-11-26/Jump12-fourth-collected-primary-fq35.json';write(catalog,record);write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),independent_analysis_pending=True))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
