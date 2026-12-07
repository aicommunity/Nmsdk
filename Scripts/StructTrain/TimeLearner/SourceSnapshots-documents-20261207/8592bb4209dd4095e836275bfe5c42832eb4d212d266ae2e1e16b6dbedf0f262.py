"""Cold Classic/Rs followup using the original quarter-capacitance model.

Version1 changes operational budgets only. Version2 additionally declares the
clock in physical time; the complete native initial graph must match the source
after removing only clock fields. Version3 explicitly extends a measurement
group's wall allowance; it does not change physics or measurement evidence.
Existing requests and runtimes stay frozen.
"""
from pathlib import Path
import ctypes
import gc
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import unittest


def load(p):return json.loads(Path(p).read_bytes())
def require(value, reason):
    if not value:raise ValueError(reason)
def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:
        json.dump(v,f,indent=2,allow_nan=False);f.write('\n')


def run(C):
    C=Path(C).resolve(strict=True);q=load(C/'request.json');B=Path(q['base']);A=Path(q['actor']);O=B/'jobs'/q['job_id']
    version=q.get('schema_version')
    require(type(version)is int and version in (1,2,3) and
        ((version==1 and 'frequency_hz'not in q)or
         (version in (2,3) and type(q.get('frequency_hz'))is int and q['frequency_hz']==20000)),
        'Rs_budget_versioned_frequency_declaration')
    require((version<3 and 'measurement_group_wall_seconds'not in q)or
        (version==3 and type(q.get('measurement_group_wall_seconds'))is int and
            q['measurement_group_wall_seconds']==18000 and type(q.get('expected_initial_model_revision'))is str),
        'Rs_budget_versioned_group_wall_declaration')
    require(os.name=='nt' and B in (Path('C:/Projects/TimeLearnerWorker'),Path('D:/Projects/TimeLearnerWorker'))
        and (version>=2 or B==Path('C:/Projects/TimeLearnerWorker')) and C==B/'controls'/q['job_id']
        and A.is_relative_to(B) and not O.exists(),'Rs_budget_owned_fresh_scope')
    require(q['kind']=='timelearner_windows_cold_Rs_budget_search'
        and q['memory_bytes']==14*1024**3 and q['native_memory_bytes']==8*1024**3
        and q['maximum_output_bytes']==(16 if version==1 else 48)*1024**3 and q['minimum_free_bytes']==32*1024**3
        and q['maximum_wall_seconds']==82800 and q['native_wall_seconds']==64800,
        'Rs_budget_request_limits')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
    from Scripts.StructTrain.TimeLearner.windows_process import execute
    from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
    from Scripts.StructTrain.TimeLearner.native_gate import _environment
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
    from Scripts.StructTrain.TimeLearner.native_characterization import prepare_job as probe_job
    require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Rs_budget_worker_changed')
    for name,expected in q['assets'].items():
        require(Path(name).name==name and file_record(C/name)['sha256']==expected,'Rs_budget_asset_changed:'+name)
    require(file_record(Path(q['runtime']['path']))==q['runtime'],'Rs_budget_runtime_changed')
    log=(C/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearner-RsBudget-'+q['job_id']);api.check(whole)
    limits=api.Limits();limits.basic.flags=0x2000|0x200|0x8|0x20;limits.basic.processes=128
    limits.basic.priority=0x4000;limits.job_memory=q['memory_bytes']
    api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()))
    import msvcrt
    lock=None;begun=time.monotonic();last=[0.]
    def progress(**v):
        p=C/'progress.pending.json';write(p,dict(wall_seconds=time.monotonic()-begun,**v));os.replace(p,C/'progress.json')
    def guard(_=None):
        if time.monotonic()-last[0]<2:return
        last[0]=time.monotonic()
        require(time.monotonic()-begun<q['maximum_wall_seconds'] and not(C/'cancel.request').exists(),
                'Rs_budget_timeout_or_cancel')
        require(shutil.disk_usage(B).free>=q['minimum_free_bytes'] and
            (not O.exists()or live_output_bytes(O)<=q['maximum_output_bytes']),'Rs_budget_disk_allowance')
    try:
        memory=api.Memory();memory.length=ctypes.sizeof(memory);api.check(api.memory_status(ctypes.byref(memory)))
        require(memory.available_physical>=q['memory_bytes']+3*1024**3 and
            shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'Rs_budget_admission')
        lock_path=B/'locks/worker.lock';lock=lock_path.open('a+b');lock.seek(0)
        if lock_path.stat().st_size==0:lock.write(b'0');lock.flush();lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        before=_source_snapshot(A,q['actor_commit']);O.mkdir();write(C/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
        rt=load(q['runtime']['path']);sdk=Path(rt['windows_source_root'])
        require(source_closure(sdk)==rt['source_closure'],'Rs_budget_native_SDK_changed')
        original=load(C/'source-job.json');old_initial=load(C/'source-initial.json');origin=load(C/'source-provenance.json')
        require(original['sha256']==origin['source_job_sha256']=='120eae17fed0398da94435db48e9994336ca1c86ee8109c37771348a50ef8fd1'
            and old_initial['identity']['sha256']==origin['source_model_revision'], 'Rs_budget_actual_source_fixture')
        def module(name,path):
            require(name not in sys.modules,'Rs_budget_module_already_loaded')
            spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
        helper=module('Scripts.StructTrain.TimeLearner.rs_search_budget',C/'rs_search_budget.py')
        frequency=module('Scripts.StructTrain.TimeLearner.frequency_comparison',C/'frequency_comparison.py') if version>=2 else None
        os.environ['TIMELEARNER_RS_COLD_JOB']=str(C/'source-job.json')
        tests=module('Scripts.StructTrain.TimeLearner.tests.test_rs_search_budget',C/'test_rs_search_budget.py')
        classes=[tests.ResistanceBudgetDeclaration]
        if version>=2:classes.append(tests.ResistanceFrequencyDeclaration)
        if version==3:classes.append(tests.ResistanceGroupWallBudgetDeclaration)
        suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(c)for c in classes)
        stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        write(O/'declaration-tests.json',dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),log=stream.getvalue(),Native_calls=0))
        require(result.testsRun=={1:4,2:7,3:10}[version] and result.wasSuccessful()and not result.skipped,'Rs_budget_declaration_tests_failed')
        factor=load(C/'factor.json')
        require(factor['schema_version']==(2 if version==3 else 1) and
            (version<3 or factor['maximum_group_wall_seconds']==q['measurement_group_wall_seconds']),
            'Rs_budget_group_factor_mismatch')
        job=helper.declare_job(original,q['job_id'],factor)
        clock=None
        if version>=2:
            job,clock=frequency.retime_declared_cold_job(job,q['frequency_hz'],q['job_id'])
        require(job==load(C/'train-job.json'),'Rs_budget_undeclared_job_edit')
        write(O/'admission.json',dict(whole_job_limits=api.limits(whole),available_RAM_bytes=memory.available_physical,
            host_lock=str(lock_path),new_cold_Train=True,old_references_imported=False,old_trained_state_imported=False,
            budget_change_is_operational_vector=True,source_root_commit=q['source_root_commit'],concurrent_Console=1))
        if clock is not None:write(O/'declared-frequency-intervention.json',clock)
        def native(phase,mode,request,wall):
            P=O/phase;P.mkdir();progress(phase=phase)
            with _environment({key:rt['loader_environment'].get(key)for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
                r=execute(rt,['--app-ini',rt['app_ini']['path'],'--timelearner-'+mode,str(request),
                    '--timelearner-output',str(P/'native')],Path(rt['executable']['path']).parent,P/'process',
                    memory_bytes=q['native_memory_bytes'],maximum_processes=64,maximum_wall_seconds=wall,
                    lock_file=O/'inner-native.lock',cooperative_capture=True,cancel_file=C/'cancel.request',monitor=guard)
            write(P/'process-result.json',r)
            require(r['all_processes_closed'] and r.get('runtime_provenance')=='loaded_files_captured',
                'Rs_budget_Native_closure_or_capture:'+phase)
            if mode!='train':require(r['execution']=='completed','Rs_budget_Native_failed:'+phase)
            return P,r
        P,r=native('preflight','preflight',C/'train-job.json',900)
        write(P/'full-audit.json',audit_execution('preflight',P/'native',job));initial=load(P/'native/initial-state.json')
        require(initial['training_started']is False and initial['dynamics_checkpoint']is False
            and initial['parameters']==old_initial['parameters'],'Rs_budget_effective_cold_graph_changed')
        if version==3:
            require(initial['identity']['sha256']==q['expected_initial_model_revision'],
                'Rs_budget_same_clock_initial_graph_changed')
        if version==1:
            require(initial['identity']['sha256']==old_initial['identity']['sha256'],'Rs_budget_effective_cold_graph_changed')
        else:
            from copy import deepcopy
            models=[]
            for record,expected_frequency in [(old_initial,2000),(initial,q['frequency_hz'])]:
                identity=deepcopy(record['identity']['model'])
                require(all(n['frequency_hz']==str(expected_frequency)for n in identity['nodes']),
                    'Rs_budget_frequency_tree_mismatch')
                for node in identity['nodes']:
                    node.pop('frequency_hz');node['parameters'].pop('TimeStep',None)
                models.append(identity)
            require(models[0]==models[1],'Rs_budget_nonfrequency_initial_physics_changed')
            del models
        nodes=initial['identity']['model']['nodes'];require(not any(n['path']=='$.LTMembrane'or'.LTMembrane.'in n['path']for n in nodes)
            and all(n['frequency_hz']==str(2000 if version==1 else q['frequency_hz'])for n in nodes),
            'Rs_budget_effective_clock_or_LT_changed')
        relation={'same_actual_initial_model_revision':initial['identity']['sha256']} if version==1 else dict(
            actual_initial_model_revision=initial['identity']['sha256'],
            source_initial_model_revision=old_initial['identity']['sha256'],
            all_nonfrequency_initial_graph_fields_equal=True,frequency_hz=q['frequency_hz'])
        write(O/'cold-start-accepted.json',dict(initial=file_record(P/'native/initial-state.json'),
            **relation,reference_observations_imported=False))
        del initial,r;gc.collect()
        for i in range(4):
            probe=probe_job(job,i,q['job_id']+'/readiness/'+str(i),maximum_wall_seconds=180)
            path=O/('readiness-'+str(i)+'-job.json');write(path,probe)
            P,r=native('reference-readiness-'+str(i),'probe',path,300);audit=audit_execution('probe',P/'native',probe)
            write(P/'full-audit.json',audit);require(audit['observation_complete']and audit['observation_valid'],
                'Rs_budget_assigned_reference_not_ready:'+str(i));del probe,r,audit;gc.collect()
        P,r=native('train','train',C/'train-job.json',q['native_wall_seconds'])
        require((P/'native/execution.json').is_file(),'Rs_budget_no_final_native_execution')
        progress(phase='full-primary-DATA-audit-after-closed-Train')
        audit=audit_execution('train',P/'native',job);write(P/'full-primary-audit.json',audit)
        ex=load(P/'native/execution.json');require(audit['training_outcome']==ex['training_outcome'],'Rs_budget_training_outcome_changed')
        require(_source_snapshot(A,q['actor_commit'])==before and source_closure(sdk)==rt['source_closure']
            and file_record(Path(q['runtime']['path']))==q['runtime'],'Rs_budget_source_or_runtime_changed')
        guard();write(O/'terminal.json',dict(controller_execution='completed',Native_execution=r['execution'],
            training_outcome=ex['training_outcome'],completed_boundary=ex['completed_boundary'],
            full_primary_audit=file_record(P/'full-primary-audit.json'),actual_execution=file_record(P/'native/execution.json'),
            Native_groups_closed=True,new_cold_Train_attempts=1,old_training_outcome_unchanged=True,
            recognition_pending=True,primary_publication_pending=True,scientific_verdict=None))
    except BaseException as e:
        write((O if O.exists()else C)/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),
            no_automatic_Native_retry=True));raise
    finally:
        if lock is not None:
            try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
            finally:lock.close()


if __name__=='__main__':
    sys.dont_write_bytecode=True
    try:run(Path(__file__).resolve().parent)
    except BaseException as e:
        write(Path(__file__).resolve().parent/'startup-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
