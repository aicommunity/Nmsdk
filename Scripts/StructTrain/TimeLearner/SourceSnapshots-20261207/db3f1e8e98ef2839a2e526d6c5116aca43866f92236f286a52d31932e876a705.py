from pathlib import Path
import base64,hashlib,importlib.util,json,os,subprocess,sys
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-delay-candidate-native-win-av3';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
name='windows-branch-matched-duration-holdout-av9';output=b/'jobs'/name;controls=b/'controls'/name;inputs=b/'jobs'/(name+'-inputs')
api,k=_kernel();assert live(api,k,json.loads((controls/'owner.json').read_bytes())) is False
t=task('TimeLearner-'+name);assert t['state']==3 and t['instances']==0 and t['last_result']==0
result=json.loads((output/'terminal.json').read_bytes());assert result['execution']=='completed' and result['validity']=='valid' and result['trials']==8 and result['frozen_model_verified'] and result['complete_native_observations'] and result['new_foils_excluded_from_calibration']
assert {key:result['counts'][key]for key in ('TP','FP','FN','TN')}==dict(TP=1,FP=0,FN=0,TN=7)
assert result['model_revision']=='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970' and result['threshold']==0.0858575482028458 and result['protocol_sha256']=='510c96b0d61f5e42e8f6cc599c706fe994cebf7cd3d0eaa0f4b26e702672ef0e'
assert len(result['repeated_control_comparisons'])==1 and result['repeated_control_comparisons'][0]['response_preserved'] and result['repeated_control_comparisons'][0]['maximum_absolute_signal_difference']==0
descriptor=importlib.util.spec_from_file_location('primary_closed_handles',actor/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py');checks=importlib.util.module_from_spec(descriptor);descriptor.loader.exec_module(checks)
closure=[]
for folder,record in [(output/'process',output/'process-result.json'),(controls/'prepare-process',controls/'prepare-result.json')]:
    v=json.loads(record.read_bytes());assert v['execution']=='completed' and v['all_processes_closed'];closure.append(checks.verify_original_kernel(json.loads((folder/'owned-process.json').read_bytes())))
op=b/'git-transfers/fixed-Branch-duration-primary-av30';assert not op.exists();op.mkdir()
bundle=op/'full-study-controls.bundle';subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(controls),'bundle','create',str(bundle),'--all'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
sources={'control-history/full-study-controls.bundle':bundle,'collector/producer.py':Path(__file__)};total=0
for role,root in [('closed-study',output),('study-controls',controls),('study-inputs',inputs)]:
    assert root.is_dir() and not root.is_symlink() and not root.is_junction()
    for folder,children,names in os.walk(root,followlinks=False):
        children[:]=[n for n in children if n!='.git']
        for leaf in [*children,*names]:
            p=Path(folder)/leaf;assert not p.is_symlink() and not p.is_junction(),str(p)
        for leaf in names:
            p=Path(folder)/leaf;relative=p.relative_to(root)
            if '.git'in relative.parts:continue
            total+=p.stat().st_size;assert total<256*1024**2,'unexpected_large_frozen_DATA_namespace'
            sources[role+'/'+relative.as_posix()]=p
original=b/'jobs/windows-measured-count-recognition-physical-replay-q1'
for leaf in ('native/trial-0.json','native/evaluation.json','native/execution.json','terminal.json','audit.json'):
    p=original/leaf;assert p.is_file();sources['original-target-control/'+leaf]=p
primary=create_native_bundle(sources,op/'primary-package',dictionary_bytes=32*1024**2,deduplicate_content=True)
archive=op/'primary-package/primary.tar.xz';body=archive.read_bytes();assert len(body)<32*1024**2
receipt=dict(kind='timelearner_complete_fixed_Branch_duration_primary_transport',schema_version=1,archive=file_record(archive),archive_base64=base64.b64encode(body).decode(),bundle=json.loads((op/'primary-package/bundle.json').read_bytes()),bundle_file=file_record(op/'primary-package/bundle.json'),regular_members=len(sources),result=result,task=t,kernel_closure=closure,controls_commit=subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip(),native_SDK_root='80330fc51c4713c7bd1936be98e43ec0217b2337',actor_root='a303fbacb42e860a6298944151f0674ff447dda3',source_Train_or_Test_restarted=False,figures_prepared=False,scientific_verdict=None)
print(json.dumps(receipt,allow_nan=False))
