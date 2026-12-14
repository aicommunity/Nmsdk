"""Author56 exact local P8 sources and c1 candidates; no models or tickets."""
import ast
import copy
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-local565-source-01'
OUT=D/'Reviews/p8-local-cohort565-inputs-01'
JOB=C/'p8-local565-job-01'
SOURCE488='68564c267232a960242b648373b28dd6c85eca47'
SOURCE521='df065eefff885779b26770e7e3788c5563d0e4fb'
INPUT_BIN='8f985b17b6e245e4f4950912d67cc1666a1abd7e'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_local565_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_local565_'+reason)


def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def save(path,value):
    raw=encoded(value);need(0<len(raw)<=MIB and Path(path).is_relative_to(OUT),'own_bounded_metadata')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_local565_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_local_cohort565_input_preparation',schema_version=1,node='AQUA3060',
        qualified_source488=SOURCE488,qualified_binding521=SOURCE521,input_bin_commit=INPUT_BIN,
        input_files=111,comparison_input_files=11,total_input_files=122,source_cases=56,r1_cases=40,r2_cases=16,methods=4,initial_states=2,source_controls=8,
        generated_files=114,maximum_generated_bytes=8*MIB,maximum_output_bytes=24*MIB,
        Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
        new_P8_local_Train_attested=False,current_P8_coordinator_cleanup_execution_attested=False,
        full_scientific_scenario_matrix_declared=False,full_P8_accepted=False,P7_results_required=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    sys.path.insert(0,str(SDK))
    entry=C/'p8-bind521-source-01/prepare-longwall-candidates521.py'
    need(entry.read_bytes()==blob(SOURCE521,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-bind521/prepare-longwall-candidates521.py'),
        'accepted521_body');parent=load('P8_local565_qualified521',entry);context=parent.declaration();binding=context[-1]
    for name in ('p8_common_input_panels','p8_training_input_bindings','p8_joint_calibration','p8_independent_evaluation','p8_private_scientific_case'):
        path=C/'p8-private488-source-01'/(name+'.py')
        need(path.read_bytes()==blob(SOURCE488,'Scripts/StructTrain/AxoneTimeLearner/'+name+'.py'),'qualified488_body_'+name)
        load(name,path)
    cohort=load('P8_local565_cohort',OWN/'p8_local_scientific_cohort.py')
    return own,p,cohort,binding


def controls(cohort,values,loader):
    case=cohort.case;by_id={v['id']:v for v in values};paired=0
    for f in cohort.FACTORS:
        if f[1]!=2 or f[-1]!=case.SCHEDULES[0]:continue
        a=by_id[case.identifier(*f)];b=by_id[case.identifier(*f[:-1],case.SCHEDULES[1])]
        need(a['planned_physical_execution_sha256']!=b['planned_physical_execution_sha256'] and
            {k:v for k,v in a.items() if k not in ('id','schedule','planned_physical_execution_sha256')}==
            {k:v for k,v in b.items() if k not in ('id','schedule','planned_physical_execution_sha256')},'only_coordinator_differs_in_actual_pair')
        paired+=1
    need(paired==8,'all_eight_pairs')
    for value in values:
        binding=value['training_binding'];f=value['factors']
        need(value['runtime_execution_allowed'] is value['independent_Test_available_to_training'] is False and
            value['actual_runtime_authority'] is value['actual_resource_ticket'] is None and
            all(r['local_feedback_enabled'] is True and r['maximum_presentations']==128 and r['learning_presentations']==120 and
                r['teacher_enabled']==f['method'].startswith('teacher_') and r['plasticity_enabled']==f['method'].endswith('_plastic')
                for r in binding['receiver_targets']),'all_actual_local_modes_and_negative_controls')
        original=case.from_loader(loader,(f['span_ms'],f['receiver_count'],f['target_policy'],f['target_offset'],'uniform','managed',value['schedule']),
            input_bin_commit=INPUT_BIN)
        need([(r['target_sample_id'],r['isi_binary64_be'],r['original_row']) for r in binding['receiver_targets']]==
            [(r['target_sample_id'],r['isi_binary64_be'],r['original_row']) for r in original['training_binding']['receiver_targets']] and
            value['calibration_declaration']==original['calibration_declaration'] and
            value['source_evaluation_record']==original['source_evaluation_record'],'same_managed_target_Cal_Test_bytes')
    checks=[dict(control='all56_actual_local_modes_and_shared_managed_inputs',accepted=True),
        dict(control='eight_actual_seq_roundrobin_pairs_differ_only_in_schedule',accepted=True)]
    selected=values[0]
    for field in ('runtime_execution_allowed','source_ISI_one_ULP','teacher_one_ULP','Cal_target','independent_Test_access','physical_key'):
        changed=copy.deepcopy(selected)
        if field=='runtime_execution_allowed':changed[field]=True
        elif field=='source_ISI_one_ULP':
            row=changed['training_binding']['receiver_targets'][0]['original_row'];row['isi_s'][0]=math.nextafter(row['isi_s'][0],math.inf)
        elif field=='teacher_one_ULP':
            row=changed['training_binding']['receiver_targets'][0];row['teacher_first_isi_s']=math.nextafter(row['teacher_first_isi_s'],math.inf)
        elif field=='Cal_target':changed['calibration_declaration']['recipients'][0]['target_sample_id']='matrix_0'
        elif field=='independent_Test_access':changed['independent_Test_available_to_training']=True
        else:changed['planned_physical_execution_sha256']='0'*64
        try:case.validate(changed,loader)
        except ValueError as error:checks.append(dict(control=field,rejected=True,reason=str(error)))
        else:raise ValueError('P8_local565_changed_actual_source_accepted_'+field)
    need(len(checks)==8,'eight_actual_semantic_controls');return checks


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,new_P8_local_Train_attested=False,
        current_P8_coordinator_cleanup_execution_attested=False,full_scientific_scenario_matrix_declared=False,full_P8_accepted=False)
    try:
        own,p,cohort,binding=declaration();inputs={};references={};protected={}
        names=cohort.input_paths();need(len(names)==p['input_files'],'all111_declared_input_scopes')
        # Managed counterparts are immutable input references only, not repeated models.
        managed={name for f in cohort.FACTORS for name in cohort.case.input_paths(*f[:4],'uniform','managed').values()}
        for name in sorted(set(names)|managed):
            raw=blob(INPUT_BIN,name,helper.CACHE/'Bin');inputs[name]=raw;references[name]=cohort.panels.raw_record(raw)
        need(len(inputs)==p['total_input_files'],'111_local_plus_six_managed_bindings_and_five_prototypes')
        save(OUT/'input-inventory.json',dict(input_bin_commit=INPUT_BIN,files=references))
        values=cohort.build(inputs.__getitem__,input_bin_commit=INPUT_BIN);other=cohort.build(inputs.__getitem__,input_bin_commit=INPUT_BIN)
        need([encoded(v) for v in values]==[encoded(v) for v in other],'second_generation_all56_bytes')
        save(OUT/'source-controls.json',dict(complete=True,checks=controls(cohort,values,inputs.__getitem__),actual_checks=8,models_executed=False))
        authority=read(D/'Reviews/p8-longwall-candidates521-01/authority.json')
        def load_ref(row):
            path=Path(row['path']);need(record(path)=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_authority_ref')
            protected[str(path)]=record(path);return read(path)
        binding.validate_authority(authority,load_ref);source_rows=[];candidate_rows=[];observations=[];total=0
        for value in values:
            key=value['planned_physical_execution_sha256'];claim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json'
            need(not claim.parent.exists(),'this_new_local_physical_Train_has_not_started')
            observations.append(dict(case_id=value['id'],physical_key=key,first_claim_present=False))
            workspace=cohort.case.BASE+value['id']+'.json';path=OUT/'generated/Bin'/workspace;row=save(path,value)
            source_rows.append(dict(workspace_path=workspace,**{k:row[k] for k in ('bytes','sha256')}));total+=row['bytes']
            candidate=binding.candidate(value,authority,load_ref,inputs.__getitem__,row)
            need(candidate==binding.candidate(value,authority,load_ref,inputs.__getitem__,row) and
                candidate['runtime_execution_allowed'] is False and candidate['actual_resource_ticket'] is None and
                candidate['planned_physical_execution_sha256']==key,'deterministic_unadmitted_c1_candidate')
            name=binding.BASE+value['id']+'.json';row=save(OUT/'generated/Bin'/name,candidate)
            candidate_rows.append(dict(workspace_path=name,**{k:row[k] for k in ('bytes','sha256')}));total+=row['bytes']
        for base,rows,kind in ((cohort.case.BASE,source_rows,'source'),(binding.BASE,candidate_rows,'runtime_candidate')):
            row=save(OUT/'generated/Bin'/base/'local-cohort565-index.json',dict(kind='axone_p8_local_cohort565_'+kind+'_index',schema_version=1,
                cases=56,r1_cases=40,r2_cases=16,inputs=rows,input_bin_commit=INPUT_BIN,runtime_execution_allowed=False,
                full_scientific_scenario_matrix_declared=False,actual_resource_ticket=None,permanent_physical_claim_required=True,
                new_P8_local_Train_attested=False,current_P8_coordinator_cleanup_execution_attested=False,full_P8_accepted=False));total+=row['bytes']
        save(OUT/'first-claim-observations.json',dict(complete=True,observations=observations,new_claims_created=False))
        need(total<=p['maximum_generated_bytes'],'all114_output_bytes')
        need(all(cohort.panels.raw_record(blob(INPUT_BIN,name,helper.CACHE/'Bin'))==value for name,value in references.items()) and
            all(record(path)==row for path,row in protected.items()),'all_inputs_and_authority_unchanged_after_authoring')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],input_files=len(inputs),source_controls=8,
            source_cases=56,runtime_candidates=56,generated_files=114,generated_bytes=total,second_generation_byte_identical=True,
            runtime_fingerprint=binding.FINGERPRINT,all_original_input_bits_preserved=True,
            actual_case_resource_permanent_claim_and_independent_local_or_interleaved_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_input_preparation');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_local565_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
