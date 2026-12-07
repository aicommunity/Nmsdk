"""Measure one or two actually audited states, with bounded parallel Test.

Native DATA import/threshold edits use the production prepared exporter.
Baseline, real threshold confirmation and the separate frozen Test each run
as a two-worker cohort under the ordinary host lock. No Train is repeated.
"""
from pathlib import Path
import ctypes
import gc
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback


ROLES=('asymrm_c1nf','tau_h0_cquarter')

def case_roles(q):
    """Keep the original schema1 pair; schema2 declares one or two cases.

    Names never select a model or topology. Aggregate and child memory limits
    stay within the accepted two-case worker's resource envelope.
    """
    require(type(q.get('schema_version')) is int and type(q.get('cases')) is dict,
        'audited_pair_recognition_cases')
    if q.get('schema_version')==1:
        require(set(q['cases'])==set(ROLES),'audited_pair_recognition_legacy_pair')
        return ROLES
    require(type(q.get('schema_version')) is int and q['schema_version']==2
        and 1<=len(q['cases'])<=2 and all(type(r) is str and
        re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}',r) for r in q['cases']),
        'audited_pair_recognition_declared_cases')
    return tuple(q['cases'])


def declared_memory(q):
    """Retain the original 16 GiB admission and admit one state at 10 GiB.

    One evaluation child retains its 7 GiB job, including the 4 GiB Native
    process. Serialized DATA edits use the production 8 GiB Native limit;
    2 GiB for their Python owner therefore makes 10 GiB the single-case
    floor. Two children retain the original 2 + 2*7 = 16 GiB envelope.
    """
    roles = case_roles(q)
    minimum = max(2 + 7*len(roles), 2 + 8)*1024**3
    require(type(q.get('memory_bytes')) is int and
        q['memory_bytes'] in {minimum, 16*1024**3} and
        type(q.get('child_memory_bytes')) is int and
        q['child_memory_bytes'] == 7*1024**3 and
        type(q.get('native_memory_bytes')) is int and
        q['native_memory_bytes'] == 4*1024**3,
        'audited_pair_recognition_declared_memory')
    return q['memory_bytes']
def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
    if not value:raise ValueError(reason)
def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:
        json.dump(v,f,indent=2,allow_nan=False);f.write('\n')


def context(C):
    C=Path(C).resolve(strict=True);q=load(C/'request.json');B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id']
    require(os.name=='nt' and B in (Path('C:/Projects/TimeLearnerWorker'),
        Path('D:/Projects/TimeLearnerWorker')) and C==B/'controls'/q['job_id']
        and A.is_relative_to(B),'audited_pair_recognition_worker_scope')
    declared_memory(q)
    require(q['kind']=='timelearner_windows_audited_pair_recognition' and q['schema_version'] in (1,2)
        and q['maximum_output_bytes']==16*1024**3 and q['minimum_free_bytes']==32*1024**3
        and q['maximum_wall_seconds']==43200 and q['native_wall_seconds']==7200,
        'audited_pair_recognition_declared_limits')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    def record(path):
        # JSON references carry strings; the production provenance API takes
        # Path. Normalize at this adapter boundary for all referenced roles.
        return file_record(Path(path))
    require(record(C/'worker.py')['sha256']==q['worker_sha256'] and
        record(C/'patterns.json')['sha256']==q['patterns_sha256'],'audited_pair_recognition_control_changed')
    return q,B,A,C,O,_kernel,record


def own_job(api,k,name,memory,processes):
    h=api.create_job(None,name);api.check(h);v=api.Limits();v.basic.flags=0x2000|0x200|0x8|0x20
    v.basic.priority=0x4000;v.basic.processes=processes;v.job_memory=memory
    api.check(api.set_job(h,9,ctypes.byref(v),ctypes.sizeof(v)));api.check(api.assign(h,k.GetCurrentProcess()))
    return h


def evaluation_case(C,role,phase):
    q,B,A,C,O,kernel_api,record=context(C);require(role in case_roles(q) and phase in ('baseline','confirmation','Test'),
        'audited_pair_recognition_case_scope')
    api,k=kernel_api();h=own_job(api,k,'Local\\TimeLearnerRecognition-'+q['job_id']+'-'+role+'-'+phase,q['child_memory_bytes'],32)
    P=O/(role+'-'+phase);require(P.is_dir(),'audited_pair_recognition_missing_case_output')
    try:
        from Scripts.StructTrain.TimeLearner.windows_process import execute
        from Scripts.StructTrain.TimeLearner.native_gate import _environment
        from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
        from Scripts.StructTrain.TimeLearner.job_source_transport import verify_envelope
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
        rt=load(q['runtime']['path']);source=load(P/'evaluation-source.json');S=Path(source['path'])
        require(record(S)==source,'audited_pair_recognition_frozen_DATA_changed')
        model=load(S);job=load(P/'job.json');I=P/'inputs';carrier=I/'model-DATA.json'
        verify_envelope(load(I/'native-job-source.json'),job,carrier,I)
        require(job['source_model_data']==model,'audited_pair_recognition_wrong_model')
        def guard(_):
            require(not(C/'cancel.request').exists() and shutil.disk_usage(B).free>=q['minimum_free_bytes'],
                'audited_pair_recognition_cancel_or_disk_floor')
        with _environment({key:rt['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
            result=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-physical-model-evaluate',
                str(I/'native-job-source.json'),'--timelearner-output',str(P/'native')],
                Path(rt['executable']['path']).parent,P/'process',memory_bytes=q['native_memory_bytes'],
                maximum_processes=64,maximum_wall_seconds=q['native_wall_seconds'],lock_file=O/('inner-'+role+'.lock'),
                cooperative_capture=True,cancel_file=C/'cancel.request',monitor=guard)
        write(P/'process-result.json',result)
        require(result['execution']=='completed' and result['all_processes_closed'] and
            result.get('runtime_provenance')=='loaded_files_captured','audited_pair_recognition_incomplete_Native')
        audit=audit_execution('physical-model-evaluate',P/'native',job,(model,));write(P/'full-primary-audit.json',audit)
        require(audit['frozen_model_verified'] and audit['metrics']['validity']=='valid' and record(S)==source,
            'audited_pair_recognition_incomplete_frozen_audit')
        write(P/'terminal.json',dict(execution='completed',validity='valid',counts=audit['metrics']['pooled_counts'],
            model_revision=model['model_revision'],effective_threshold=audit['metrics']['effective_threshold'],
            native_execution=record(P/'native/execution.json'),source_DATA=source,
            source_training_outcome=q['cases'][role]['training_outcome'],frozen_model_verified=True,
            native_groups_closed=True,new_Train=False,scientific_verdict=None))
    except BaseException as e:
        write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise


def run(C):
    q,B,A,C,O,kernel_api,record=context(C);require(not O.exists(),'audited_pair_recognition_fresh_output')
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
    from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
    from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_conversion,prepare_threshold,run as export
    from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold,CRITERION
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.job_source_transport import make_envelope
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    import msvcrt
    api,k=kernel_api();h=own_job(api,k,'Local\\TimeLearnerRecognition-'+q['job_id'],q['memory_bytes'],128)
    log=(C/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    children=[];streams=[];lock=None;owned_outputs=[C,O];begun=time.monotonic()
    def progress(**v):
        p=C/'progress.pending.json';write(p,dict(wall_seconds=time.monotonic()-begun,**v));os.replace(p,C/'progress.json')
    def guard():
        require(time.monotonic()-begun<q['maximum_wall_seconds'] and not(C/'cancel.request').exists(),
            'audited_pair_recognition_whole_timeout_or_cancel')
        require(shutil.disk_usage(B).free>=q['minimum_free_bytes'] and
            sum(live_output_bytes(p)for p in owned_outputs if p.exists())<=q['maximum_output_bytes'],
            'audited_pair_recognition_output_bound')
    def exports(role,phase,source,threshold=None):
        name=q['job_id']+'-'+role+'-'+phase;control=B/'controls'/name;inputs=B/'jobs'/(name+'-inputs');out=B/'jobs'/name
        owned_outputs.extend([control,inputs,out]);path=O/(role+'-'+phase+'-plan.json')
        plan=dict(kind='timelearner_prepared_physical_conversion_plan' if phase=='conversion'else
            'timelearner_prepared_physical_threshold_plan',schema_version=2,worker_root=str(B),source_data=record(source),
            runtime_manifest=q['runtime'],sdk_source=rt['windows_source_root'],python_source=str(A),controls=str(control),
            inputs=str(inputs),output=str(out),job_id=name)
        if phase=='conversion':plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
        else:plan['threshold']=threshold
        write(path,plan);progress(role=role,phase=phase)
        (prepare_conversion if phase=='conversion'else prepare_threshold)(path)
        export(control,cancel_file=C/'cancel.request');guard()
        terminal=load(out/'terminal.json');require(terminal['physical_roundtrip_verified'] and
            terminal['calibration_confirmed']is False,'audited_pair_recognition_native_import_failed')
        return out/'native/model.json'
    def cohort(phase,sources):
        nonlocal lock,children
        guard();require(lock is None,'audited_pair_recognition_nested_host_lock')
        lock_path=B/'locks/worker.lock';lock=lock_path.open('a+b');lock.seek(0)
        if lock_path.stat().st_size==0:lock.write(b'0');lock.flush();lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        progress(phase=phase,parallel_Native=len(sources));children=[]
        try:
            for role,S in sources.items():
                P=O/(role+'-'+phase);P.mkdir();model=load(S);audit_physical_model_data(model,frozen=True)
                require(model['configuration']['model']['frequency_hz']==2000 and
                    next(r['pattern_isi'] for r in patterns if r['label']=='target')==
                    model['configuration']['model']['initial_isi'],
                    'audited_pair_recognition_declared_clock_or_target_changed')
                name=q['job_id']+'/'+role+'/'+phase
                job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,
                    owner_class=('NNeuronTimeLearnerBranch' if model['configuration']['model']['branch']
                        else 'NNeuronTimeLearner'),implementation_id=model['implementation_id'],
                    maximum_model_ticks=32032,run_id=name,coverage_policy='per_trial_windows',criterion=CRITERION,
                    trials=[dict(row,run_id=name,trial_id=name+'/'+str(i),duration=2.,maximum_samples=4005,
                        reset_policy='reset_per_trial',record_threshold_potential=True)for i,row in enumerate(patterns)],
                    source_model_data=model)
                job['sha256']=digest(job);validate_job('physical-model-evaluate',job,(model,));write(P/'job.json',job)
                write(P/'evaluation-source.json',record(S));I=P/'inputs';I.mkdir();shutil.copyfile(S,I/'model-DATA.json')
                write(I/'native-job-source.json',make_envelope(job,I/'model-DATA.json',I));del model,job;gc.collect()
                stdout=(P/'stdout.log').open('xb');stderr=(P/'stderr.log').open('xb');streams.extend([stdout,stderr])
                p=subprocess.Popen([q['python'],'-B',str(Path(__file__).resolve()),'_case',str(C),role,phase],cwd=A,
                    stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,close_fds=True)
                children.append(p)
            while any(p.poll()is None for p in children):
                guard();require(all(p.poll()in(None,0)for p in children),'audited_pair_recognition_child_failed');time.sleep(2)
            require(all(p.returncode==0 for p in children),'audited_pair_recognition_child_exit')
        finally:
            for p in children:
                if p.poll()is None:p.terminate()
            for p in children:
                try:p.wait(timeout=15)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=15)
            lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close();lock=None
        return {role:load(O/(role+'-'+phase)/'terminal.json')for role in sources}
    try:
        m=api.Memory();m.length=ctypes.sizeof(m);api.check(api.memory_status(ctypes.byref(m)))
        require(m.available_physical>=q['memory_bytes']+3*1024**3 and
            shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'audited_pair_recognition_admission')
        before=_source_snapshot(A,q['actor_commit']);rt=load(q['runtime']['path']);sdk=Path(rt['windows_source_root'])
        require(record(q['runtime']['path'])==q['runtime'] and source_closure(sdk)==rt['source_closure'],
            'audited_pair_recognition_runtime_changed')
        O.mkdir();write(C/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
        patterns=load(C/'patterns.json');require(len(patterns)==8 and
            sum(r['label']=='target'for r in patterns)==1 and sum(r['label']=='foil'for r in patterns)==7
            and len({r['sample_id']for r in patterns})==8
            and all(r['pattern_hash']==digest(r['pattern_isi'])for r in patterns),'audited_pair_recognition_patterns')
        write(O/'admission.json',dict(whole_job_limits=api.limits(h),new_Train=False,parallel_evaluation=len(case_roles(q)),
            native_imports_serialized_by_production_host_lock=True,source_root_commit=q['source_root_commit']))
        sources={}
        for role in case_roles(q):
            src=q['cases'][role]
            for key in ['package','execution','full_audit','audit_terminal']:
                require(record(src[key]['path'])==src[key],'audited_pair_recognition_bound_source_changed:'+role+':'+key)
            audited=load(src['full_audit']['path']);ex=load(src['execution']['path'])
            if q['schema_version']==2:
                from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import live
                for key in ('process','owner'):
                    require(record(src[key]['path'])==src[key],'audited_pair_recognition_source_owner_changed')
                process=load(src['process']['path']);owner=load(src['owner']['path'])
                completed_audit=load(src['audit_terminal']['path'])
                require(process['execution']=='completed' and process['all_processes_closed'] and
                    process['runtime_provenance']=='loaded_files_captured' and not live(api,k,owner) and
                    completed_audit['execution']=='completed' and completed_audit['validity']=='valid' and
                    completed_audit['full_primary_audit']==src['full_audit'] and
                    completed_audit['original_model_revision']==src['model_revision'],
                    'audited_pair_recognition_source_not_closed_and_audited')
            require(audited['training_audit']['package_digest_verified'] and
                audited['training_audit']['model_revision']==ex['model_revision']==src['model_revision'] and
                audited['training_outcome']==ex['training_outcome']==src['training_outcome'] and
                audited['completed_boundary']==ex['completed_boundary']==src['completed_boundary'],
                'audited_pair_recognition_training_status_changed')
            P=O/(role+'-projection');P.mkdir();progress(role=role,phase='physical-DATA-projection')
            proof=project_file(src['package']['path'],P/'solo-DATA.json',expected_bytes=src['package']['size'],
                expected_sha256=src['package']['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2)
            require(proof['model_revision']==src['model_revision'],'audited_pair_recognition_projected_wrong_graph')
            write(P/'projection.json',proof);gc.collect();sources[role]=exports(role,'conversion',P/'solo-DATA.json')
        baselines=cohort('baseline',sources);candidates={};proposals={}
        for role,S in sources.items():
            P=O/(role+'-baseline');model=load(S);job=load(P/'job.json')
            proposal=propose_physical_same_matrix_threshold(P/'native',job,model);write(P/'threshold-proposal.json',proposal)
            proposals[role]=proposal;del job,model;gc.collect()
            if proposal['status']=='candidate':candidates[role]=exports(role,'threshold',S,proposal['threshold'])
        confirmations=cohort('confirmation',candidates)if candidates else{}
        # A negative calibration keeps the original threshold and still
        # receives a frozen Test; it must not disappear from the matrix.
        tests=cohort('Test',{role:candidates.get(role,S)for role,S in sources.items()})
        require(_source_snapshot(A,q['actor_commit'])==before and source_closure(sdk)==rt['source_closure']
            and record(q['runtime']['path'])==q['runtime'],'audited_pair_recognition_context_changed')
        require(all(record(src[key]['path'])==src[key]for src in q['cases'].values()
            for key in ['package','execution','full_audit','audit_terminal']+
                (['process','owner'] if q['schema_version']==2 else [])),
            'audited_pair_recognition_original_source_changed_after')
        guard();write(O/'terminal.json',dict(execution='completed',baselines=baselines,proposals=proposals,
            confirmations=confirmations,tests=tests,all_native_groups_closed=True,new_Train=False,
            source_training_outcomes_unchanged=True,protocol='Historical Same-Matrix; reset per trial',
            independent_holdout=False,primary_publication_pending=True,figures_pending=True,scientific_verdict=None))
    except BaseException as e:
        write((O if O.exists()else C)/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True));raise
    finally:
        for p in children:
            if p.poll()is None:p.terminate();p.wait(timeout=15)
        for stream in streams:stream.close()
        if lock is not None:
            try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
            finally:lock.close()


if __name__=='__main__':
    sys.dont_write_bytecode=True
    try:
        if len(sys.argv)==1:run(Path(__file__).resolve().parent)
        elif len(sys.argv)==5 and sys.argv[1]=='_case':evaluation_case(Path(sys.argv[2]),sys.argv[3],sys.argv[4])
        else:raise SystemExit('usage: worker.py [_case CONTROLS ROLE PHASE]')
    except BaseException as e:
        if len(sys.argv)==1:write(Path(__file__).resolve().parent/'startup-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()))
        raise
