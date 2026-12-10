"""Count every real P7 parent input; no Native, model or scientific admission.

All 16740 declarations are read. Original native.recheck resolves one parent
per model after proving the 54 declarations share its parent/input signature.
Only pure recipes and common closed-catalogue path discovery are memoized;
their original functions and every consulted byte are checked again at end.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path,PureWindowsPath
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
VIEW=SDK.parent/'4683d09e-p7read-01'
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'p7-capacity467-source-01'
OUT=D/'Reviews/p7-capacity467-01'
JOB=C/'p7-capacity467-job-01'
CONTROL=C/'p7-complete-control466-source-01'
FAMILY='p7wc-4683d09e-42780600b185'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB=1024**2
DYNAMIC=('main_capacity_ticket','P7_primary_claim','group_ticket','group_manifest',
    'group_slot_registration','group_capability','group_runtime_inventory','P7_group_scientific_binding')
CONTROL_DYNAMIC=('main_capacity_ticket',*DYNAMIC[2:-1])


def need(condition,reason):
    if not condition:raise ValueError('P7_input_audit_'+reason)


def record(path,bound=1024**3):
    path=Path(path);before=path.stat()
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0<=before.st_size<=bound,'regular_bounded_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
        (after.st_ino,after.st_size,after.st_mtime_ns),'changed_while_hashing')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,bound=MIB):record(path,bound);return json.loads(Path(path).read_bytes())
def save(path,value,bound=MIB):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=bound,'output_budget')
    with Path(path).open('xb') as stream:stream.write(raw)
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module
def blob(repo,commit,name):
    result=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(result.returncode==0 and 0<len(result.stdout)<=MIB,'published_source');return result.stdout
def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    own=read(OWN/'source.json');policy=read(OWN/'protocol.json')
    need(own['kind']=='axone_P7_all_parent_capacity_audit_source' and len(own['files'])==1,'source_schema')
    row=own['files'][0]
    need(record(__file__)=={k:row[k] for k in ('bytes','sha256')} and
        Path(__file__).read_bytes()==(OWN/row['name']).read_bytes()==blob(CACHE,own['root_commit'],row['workspace_path']),
        'actual_entry_git_bytes')
    need((OWN/'protocol.json').read_bytes()==blob(CACHE/'Bin',own['bin_commit'],own['policy_workspace_path']) and
        policy['kind']=='axone_P7_all_parent_capacity_audit_protocol' and policy['schema_version']==1 and
        policy['parents']==310 and policy['conditions']==16740 and policy['batches_per_parent']==54 and
        policy['scientific_dynamic_roles']==list(DYNAMIC) and policy['maximum_members']==64 and
        policy['maximum_source_bytes']==32*MIB and policy['maximum_bundle_bytes']==64*MIB and
        policy['limits']==dict(memory_bytes=2*1024**3,maximum_processes=4,maximum_wall_seconds=14400) and
        all(policy[k] is False for k in ('models_allowed','native_execution_allowed','compiler_allowed','scientific_P7_admitted')),
        'published_policy')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],
        capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    return own,policy


def closed_native_inputs():
    for suffix in ('s0',*('p'+str(i) for i in range(10))):
        gate=D/'NativeChecks'/(FAMILY+'-'+suffix+'-01')
        need(natural(read(gate/'native-gate/process/result.json')) and read(gate/'result.json')['native_checks_passed'] is True,
            'all11_existing_natives_must_be_closed_and_passed')


def worker():
    state=dict(complete=False,finished=False,models_executed=False,native_execution_allowed=False,
        compiler_executed=False,scientific_P7_admitted=False,dynamic_bytes_not_yet_measured=True)
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        own,policy=declaration();closed_native_inputs()
        path=CONTROL/'p7_complete_control_operations.py'
        need(path.read_bytes()==blob(CACHE,'fdb47a02526909f762c4a86fcbc6b5cda14856cb',
            'Scripts/StructTrain/AxoneTimeLearner/'+path.name),'qualified_operations_origin')
        sys.path[:0]=[str(CONTROL),str(VIEW),str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
        operations=load('P7_capacity467_qualified_operations',path)
        operations.legacy().operations().configure_environment()
        library,binding=operations.source_binding()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(VIEW)
        sys.path[:0]=[str(VIEW),str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
        native=load('P7_capacity467_original_native',VIEW/'Scripts/StructTrain/AxoneTimeLearner/robustness_native_contract.py')
        import robustness_runtime_projection as runtime
        seal=native.h.load('P7_capacity467_original_seal',VIEW/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        raw_cache={};consulted={};cache_bytes=0
        def source_bytes(name):
            nonlocal cache_bytes
            path=native.h.member(VIEW,name)
            if name not in raw_cache:
                raw=path.read_bytes();need(0<len(raw)<=MIB,'source_member_budget')
                cache_bytes+=len(raw);need(cache_bytes<=256*MIB,'source_cache_budget')
                raw_cache[name]=raw;consulted[name]=record(path,MIB)
            return raw_cache[name]
        selected=native.selectors(source_bytes);index,shards,unused=selected
        need(index['scope']==native.FULL and index['model_count']==310 and index['task_count']==16740 and len(shards)==66,
            'full_source_scope')
        representatives={};signatures={};counts={};tasks=0
        for shard_index,shard in enumerate(shards):
            for task in shard['tasks']:
                ref=task['record'];raw=source_bytes(ref['workspace_path'])
                need(native.record(ref['workspace_path'],raw)==ref,'every_condition_bytes')
                cfg=json.loads(raw);runtime.configuration_valid(cfg)
                need(cfg['id']==task['id'] and cfg['model_id']==task['id'].rsplit('__',1)[0],'condition_identity')
                model=cfg['model_id'];signature={k:cfg.get(k) for k in ('model_id','parent_binding_record','plan_record',
                    'corpus_record','accounted_parent_catalog','external_data_inputs')}
                need(model not in signatures or signatures[model]==signature,'all54_same_parent_inputs')
                signatures[model]=signature;counts[model]=counts.get(model,0)+1;tasks+=1
                if (model not in representatives or (cfg['samples'],cfg['root_windows'],cfg['id'])>
                    tuple(representatives[model][0][k] for k in ('samples','root_windows','id'))):
                    representatives[model]=(cfg,shard_index)
        need(tasks==16740 and len(representatives)==310 and set(counts.values())=={54},'all310_by54')
        state['conditions_checked']=tasks
        original_recipe=native.recipe;original_common=native.completed_main_inputs
        recipe_cache={};common_cache={};common_records={}
        def recipe(load_bytes,shared,shard_index,selected_arg=None,**kwargs):
            key=(shard_index,json.dumps(shared,sort_keys=True,separators=(',',':')))
            if key not in recipe_cache:
                value=original_recipe(source_bytes,shared,shard_index,selected=selected)
                published=json.loads(source_bytes(runtime.PROTOCOLS+f'shard{shard_index:03d}.json'))
                need(value==published,'original_recipe_matches_published_shard');recipe_cache[key]=value
            return recipe_cache[key]
        def common(scope,reference=None,data=None,seal=None):
            need(Path(data)==D and scope==native.FULL,'same_closed_common_context')
            key=(scope,json.dumps(reference,sort_keys=True,separators=(',',':')))
            if key not in common_cache:
                paths=original_common(scope,reference,data,seal);common_cache[key]=(copy.deepcopy(reference),dict(paths))
                for path in paths.values():common_records[str(path)]=record(path)
            return dict(common_cache[key][1])
        native.recipe=recipe;native.completed_main_inputs=common
        rows=[];static_records={};static_sets={};errors=[]
        try:
            for ordinal,(model,(cfg,shard_index)) in enumerate(sorted(representatives.items()),1):
                try:
                    contract=json.loads(source_bytes(runtime.PROTOCOLS+f'shard{shard_index:03d}.json'))
                    admission=native.recheck(VIEW,D,contract,cfg,native.PREFIX+cfg['id'],seal)
                    known=native.merge_external_inputs(cfg['external_data_inputs'],admission['external_data_inputs'])
                    need(not set(DYNAMIC)&{r['name'] for r in known},'dynamic_role_name_collision')
                    for row in known:
                        need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_static_bytes')
                        current={k:row[k] for k in ('bytes','sha256')}
                        need(row['path'] not in static_records or static_records[row['path']]==current,'reused_static_input_changed')
                        static_records[row['path']]=current
                    need(len({PureWindowsPath(r['path']).as_posix().casefold() for r in known})==len(known) and
                        len({r['name'].casefold() for r in known})==len(known),'unique_static_inputs')
                    static_sets[model]=known;total=sum(r['bytes'] for r in known)
                    rows.append(dict(model_id=model,representative=cfg['id'],batches=54,static_members=len(known),
                        projected_scientific_members=len(known)+len(DYNAMIC),static_bytes=total,
                        native_admission=dict(diagnostic_evaluation=admission['diagnostic_evaluation'],
                            classifier_accepted_before_test=admission['classifier_accepted_before_test']),
                        maximum_members64_fits=len(known)+len(DYNAMIC)<=64))
                except Exception:errors.append(dict(model_id=model,error=traceback.format_exc()[-16384:]))
                progress=dict(processed=ordinal,resolved=len(rows),errors=len(errors),models_executed=False)
                temporary=OUT/'progress.tmp';temporary.write_text(json.dumps(progress)+'\n',encoding='utf-8');os.replace(temporary,OUT/'progress.json')
        finally:native.recipe=original_recipe;native.completed_main_inputs=original_common
        state.update(parents_resolved=len(rows),parent_error_count=len(errors),first_parent_errors=errors[:5],all54_same_parent_inputs=True)
        save(OUT/'parent-member-counts.json',dict(rows=rows,errors=errors),8*MIB)
        need(len(rows)==310 and not errors,'all310_actual_inputs_resolved')
        control_plan=read(VIEW/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/window-control-v1/plan.json')
        selected_model=control_plan['controlled_condition_id'].rsplit('__',1)[0]
        capacity,unused=operations.legacy().capacity_binding(library)
        package=capacity.module((VIEW/'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py').read_bytes())
        baseline=[]
        for suffix,roles in (('s0',('main_capacity_ticket',)),('p0',CONTROL_DYNAMIC)):
            gate=D/'NativeChecks'/(FAMILY+'-'+suffix+'-01')
            bundle=read(gate/'external-inputs.bundle.json',64*MIB)
            actual=[m['declaration'] for m in bundle['members']]
            verified=package.verify(gate/'external-inputs.bundle.json',expected_rows=actual,verify_originals=False)
            need([r for r in actual if r['name'] not in roles]==static_sets[selected_model],
                'actual_closed_control_static_set')
            need(len(actual)==len(static_sets[selected_model])+len(roles),'actual_dynamic_count')
            baseline.append(dict(case=suffix,members=len(actual),actual_static_members=len(static_sets[selected_model]),
                retained_member_bytes_verified=verified['packed_member_bytes_verified'],
                dynamic_roles=list(roles),bundle_record=dict(path=str(gate/'external-inputs.bundle.json'),
                **record(gate/'external-inputs.bundle.json',64*MIB))))
        for (scope,key),(reference,paths) in common_cache.items():
            need(original_common(scope,reference,D,seal)==paths,'closed_common_paths_changed')
        for path,ref in {**static_records,**common_records}.items():need(record(path)==ref,'static_input_changed_after_audit')
        for name,ref in consulted.items():need(record(native.h.member(VIEW,name),MIB)==ref,'consulted_source_changed')
        need(source_closure(VIEW)==before and operations.source_binding()[1]==binding,'source_or_control_binding_changed')
        need(declaration()[0]==own,'audit_source_changed')
        maximum=max(r['projected_scientific_members'] for r in rows)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            all310_actual_static_inputs_checked=True,maximum_projected_scientific_members=maximum,
            maximum_static_bytes=max(r['static_bytes'] for r in rows),maximum_members64_sufficient_for_all310=maximum<=64,
            original_recipe_cache_entries=len(recipe_cache),original_common_cache_entries=len(common_cache),
            original_common_rechecked_at_end=True,consulted_source_files=len(consulted),consulted_source_bytes=cache_bytes,
            control_baseline=baseline,dynamic_roles=list(DYNAMIC),
            dynamic_source_byte_budget_checked_only_by_future_actual_gate=True,
            detailed_counts=dict(path=str(OUT/'parent-member-counts.json'),**record(OUT/'parent-member-counts.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*1024**3,maximum_processes=4,maximum_wall_seconds=14400) as owned:job=owned.wait()
    save(OUT/'owner.json',job)
    return 0 if natural(job) else 1


if __name__=='__main__':raise SystemExit(main())
