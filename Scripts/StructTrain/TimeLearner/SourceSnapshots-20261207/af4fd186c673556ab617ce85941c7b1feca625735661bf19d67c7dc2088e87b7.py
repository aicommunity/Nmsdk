from pathlib import Path
import sys,os,json,time,datetime,threading,traceback,subprocess,shutil
sys.dont_write_bytecode=True
actor=Path('/home/user/Nmsdk-operators/primary-audit-fp37');sdk=Path('/home/user/Nmsdk');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.external_archive import materialize,store
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,prepare_threshold,run as export
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold,CRITERION,RULE
from Scripts.StructTrain.TimeLearner.condition import ConditionSpec,artifact
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
GIB=1024**3;nas=Path('/mnt/nmsdk-structtrain-archive');base=Path('/home/user/timelearner-refactor');base.mkdir()
for n in ['requests','readbacks','locks']:(base/n).mkdir()
out=base/'readbacks/repaired-q3-recognition-jump12-fq20';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
done=threading.Event();current=[None];errors=[]
def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def git(root,*args):
    r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(root),*args],capture_output=True,text=True,timeout=120);assert r.returncode==0,r.stderr;return r.stdout.strip()
def commit_controls(path):
    (path/'.gitattributes').write_text('* -text\n');git(path,'init');git(path,'config','user.name','TimeLearner worker');git(path,'config','user.email','timelearner@localhost');git(path,'add','.');git(path,'commit','-m','Pin actual q3 recognition controls before native execution');return git(path,'rev-parse','HEAD')
def guard():
    while not done.wait(2):
        try:
            free=shutil.disk_usage(base).free;size=sum(f.stat().st_size for f in base.rglob('*')if f.is_file())
            if free<33*GIB or size>6*GIB:
                if not errors:errors.append(dict(reason='disk_safety_stop',free_bytes=free,bytes=size))
            group=current[0]
            if errors and group is not None and(group/'request.json').is_file():stop(group)
        except FileNotFoundError:pass
        except BaseException as e:
            if not errors:errors.append(dict(reason='disk_guard_error',error=str(e)))
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    prior=Path('/home/user/Nmsdk-experiments/branch-fourth-history-jump12-fq2');catalog=nas/'experiments/2026-11-26/Classic-repaired-q3-actual-physical-DATA-fq16.json';write(out/'waiting.json',dict(predecessor=str(prior),source_catalog=str(catalog),reason='finish_existing_fourth_history_suite_before_new_native_work',maximum_wait_seconds=18000));begun=time.monotonic()
    while not(prior/'terminal.json').is_file()or not catalog.is_file():
        assert time.monotonic()-begun<18000 and not(prior/'failure.json').exists(),'predecessor_failed_or_wait_timeout';assert shutil.disk_usage(base).free>=38*GIB,'disk_admission';time.sleep(10)
    predecessor=load(prior/'terminal.json');assert predecessor['execution']=='completed'and predecessor['cases']==4 and predecessor['full_observations']==32
    for name in ['t800-reset','t800-preserve','t880-reset','t880-preserve']:assert inspect(prior/name/'run/process/contained')['all_processes_closed']
    assert git(actor,'rev-parse','HEAD')=='07326ccee9756f03e22de4456f0649345faef950'and not git(actor,'status','--porcelain','--untracked-files=all','--ignore-submodules=all');assert not git(sdk,'status','--porcelain','--untracked-files=all')
    closure=source_closure(sdk);runtime_path=Path('/home/user/Nmsdk-experiments/branch-a71-baseline-jump12-fp9/controls/runtime.json');runtime=load(runtime_path);assert runtime['source_closure']==closure
    src=load(catalog);assert src['actual_model_revision']=='37171255e3b48254910796f7cb40d05fa0e31aca3cccf3b328dba5ec08b71050'and src['source_model_epoch']==61 and src['source_training_outcome']=='budget_exhausted'and not src['source_completed_boundary']and not src['native_import_verified'];materialize(src['objects']['physical-model-DATA.json'],out/'actual-solo-DATA.json',nas);solo=load(out/'actual-solo-DATA.json');assert solo['source_boundary']['kind']=='timelearner_stopped_state'and solo['model_revision']==src['actual_model_revision']and not solo['configuration']['model']['branch'];del solo
    pattern_source=Path('/home/user/Nmsdk-experiments/branch-a71-baseline-jump12-fp9/run/native/job.json');original=load(pattern_source);patterns=[{k:t[k]for k in ['sample_id','label','pattern_hash','pattern_isi']}for t in original['trials']];assert len(patterns)==8 and sum(p['label']=='target'for p in patterns)==1
    write(out/'declaration.json',dict(source_catalog=file_record(catalog),actual_solo=file_record(out/'actual-solo-DATA.json'),runtime=file_record(runtime_path),pattern_source=file_record(pattern_source),patterns=patterns,calibration_protocol='historical_same_matrix',threshold_rule=RULE,actual_native_confirmation_required=True,new_training=False,training_outcome='budget_exhausted',source_model_epoch=61,prior_history_epoch=60,minimum_free_bytes=32*GIB,maximum_output_bytes=6*GIB,native_memory_bytes=8*GIB,parent_memory_bytes=2*GIB))
    registry=Reservations(base/'resource-reservations.sqlite3',capacity=dict(slots=1,memory_bytes=12*GIB,disk_bytes=6*GIB));monitor=threading.Thread(target=guard,daemon=True);monitor.start();stages=[]
    def edit(phase,data,threshold=None):
        assert not errors and closure==source_closure(sdk);name='repaired-q3-'+phase+'-jump12-fq20';controls=base/'requests'/name;output=base/'readbacks'/name
        plan=dict(kind='timelearner_prepared_physical_'+('conversion'if threshold is None else 'threshold')+'_plan',schema_version=1,source_data=file_record(data),runtime_manifest=file_record(runtime_path),sdk_source=str(sdk),python_source=str(actor),controls=str(controls),inputs=str(base/'readbacks'/(name+'-inputs')),output=str(output),job_id=name)
        if threshold is None:plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
        else:plan['threshold']=threshold
        write(out/(phase+'-plan.json'),plan);(prepare_conversion if threshold is None else prepare_threshold)(out/(phase+'-plan.json'));spec=load(controls/'specification.json');spec['disk']=dict(minimum_free_bytes=32*GIB,maximum_output_bytes=512*1024**2);(controls/'specification.json').write_text(json.dumps(spec,indent=2)+'\n');control_commit=commit_controls(controls);write(out/(phase+'-controls.json'),dict(path=str(controls),commit=control_commit));current[0]=output/'process/contained';export(controls);terminal=load(output/'terminal.json');assert terminal['physical_roundtrip_verified']and not terminal['calibration_confirmed']and not errors;stages.append(dict(phase=phase,output=str(output),terminal=terminal));return output/'native/model.json'
    def evaluate(phase,data):
        assert not errors and closure==source_closure(sdk);model=load(data);name='repaired-q3-'+phase+'-jump12-fq20';folder=base/'readbacks'/name;controls=base/'requests'/name;controls.mkdir();rows=[dict(p,run_id=name,trial_id=name+'-'+str(i),duration=2.,maximum_samples=4005,reset_policy='reset_per_trial',record_threshold_potential=True)for i,p in enumerate(patterns)]
        job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class='NNeuronTimeLearner',implementation_id=model['implementation_id'],maximum_model_ticks=32032,run_id=name,coverage_policy='per_trial_windows',criterion=CRITERION,trials=rows,source_model_data=model);job['sha256']=sha(job);write(controls/'job.json',job)
        payloads=dict(algorithm=dict(implementation_id=model['implementation_id'],native_executable_sha256=runtime['executable']['sha256']),model_spec=dict(model_revision=model['model_revision']),storage_profiles=dict(model_data_sha256=model['sha256']),initial_state=dict(source_training_job_sha256='02aa0843b2b4f116fb926d0f583853866e2455ea3ff4cb8ed8d5305c4dc26ae7'),training_plan=dict(performed=False,original_outcome='budget_exhausted'),input_data=dict(patterns=patterns),presentation_protocol=dict(frequency_hz=2000,duration_seconds=2.,reset_policy='reset_per_trial'),calibration_spec=dict(protocol='historical_same_matrix',rule=RULE,effective_threshold=model.get('threshold',100.),actual_confirmation_required=True),evaluation_spec=dict(criterion=CRITERION,coverage_policy='per_trial_windows'),execution_policy=dict(native_wall_seconds=10800,native_memory_bytes=8*GIB,automatic_retry=False),randomness_spec=dict(stochastic_source_declared=False));artifacts={k:artifact(k,v)for k,v in payloads.items()};condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',**{k:v['sha256']for k,v in artifacts.items()});condition.resolve({v['sha256']:v for v in artifacts.values()});assert ConditionSpec.loads(condition.dumps())==condition;write(controls/'condition.json',dict(condition=condition.to_object(),fingerprint=condition.fingerprint,artifacts=artifacts,descriptor_integrity_only=True));control_commit=commit_controls(controls);lease=registry.reserve(name,[dict(path=str(controls),access='read'),dict(path=str(folder),access='write'),dict(path=str(actor),access='read'),dict(path=str(sdk),access='read')],ttl_seconds=12000,demands=dict(slots=1,memory_bytes=10*GIB,disk_bytes=2*GIB));write(out/(phase+'-lease.json'),lease);current[0]=folder/'process/contained'
        try:
            result=run_job('physical-model-evaluate',controls/'job.json',data,runtime_path,folder,10800,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*GIB,tasks=64,cooperative_capture=True),job_source_transport='checked-file-source-v1');assert result['execution']=='completed'and result['validity']=='valid'and result['analysis']['frozen_model_verified']and not errors;assert len(result['analysis']['metrics']['trials'])==8;assert inspect(folder/'process/contained')['all_processes_closed'];summary=dict(phase=phase,output=str(folder),condition_fingerprint=condition.fingerprint,control_commit=control_commit,counts=result['analysis']['metrics']['pooled_counts'],model_revision=model['model_revision'],model_frozen=True,training_completed=False);write(out/(phase+'-result.json'),summary);stages.append(summary);return folder,job,model
        finally:
            if not(folder/'process/contained/request.json').exists()or inspect(folder/'process/contained')['all_processes_closed']:registry.release(lease['token'],note='Actual q3 frozen diagnostic evaluation group closed')
    recognized=edit('conversion',out/'actual-solo-DATA.json');baseline,job,model=evaluate('baseline',recognized);proposal=propose_physical_same_matrix_threshold(baseline/'native',job,model);write(out/'threshold-proposal.json',proposal)
    if proposal['status']=='candidate':
        candidate=edit('threshold',recognized,proposal['threshold']);evaluate('confirmation',candidate)
    done.set();monitor.join(timeout=5);assert closure==source_closure(sdk)and not errors;write(out/'terminal.json',dict(execution='completed',stages=stages,proposal_status=proposal['status'],actual_original_epoch=61,source_training_outcome='budget_exhausted',training_completed=False,training_certificate_present=False,calibration_protocol='historical_same_matrix',independent_evaluation=False,new_training=False,scientific_verdict=None,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    sources={}
    for root,label in [(out,'coordinator'),*[(base/'requests'/('repaired-q3-'+phase+'-jump12-fq20'),'controls/'+phase)for phase in ['conversion','baseline','threshold','confirmation']],*[(base/'readbacks'/('repaired-q3-'+phase+'-jump12-fq20'),'runs/'+phase)for phase in ['conversion','baseline','threshold','confirmation']]]:
        if not root.is_dir():continue
        for p in root.rglob('*'):
            if '.git'in p.relative_to(root).parts:continue
            assert not p.is_symlink()
            if p.is_file()and p!=out/'worker.log':sources[label+'/'+p.relative_to(root).as_posix()]=p
    sources['driver.py']=Path(__file__);bundle=create_native_bundle(sources,base/'readbacks/repaired-q3-recognition-primary-fq20',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(base/'readbacks/repaired-q3-recognition-primary-fq20'/n,nas)for n in ['bundle.json','primary.tar.xz']};destination=nas/'experiments/2026-11-26/Classic-repaired-q3-recognition-collected-jump12-fq20.json';write(destination,dict(kind='timelearner_actual_repaired_q3_frozen_recognition_collection',schema_version=1,objects=objects,members=len(bundle['members']),stages=stages,source_catalog=file_record(catalog),independent_restoration_pending=True,training_completed=False,scientific_verdict=None));write(out/'archive-result.json',dict(catalog=file_record(destination)))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),disk_guard_errors=errors));traceback.print_exc();raise
finally:done.set()
