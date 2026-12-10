"""Prepare seven retained P8 cases for qualified520; no scientific execution."""
import ast
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-bind521-source-01'
OUT=D/'Reviews/p8-longwall-candidates521-01'
JOB=C/'p8-bind521-job-01'
PREVIOUS=D/'Reviews/p8-repaired-candidates514-01'
PLATFORM=D/'Reviews/p8-longwall-readback520-01'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_bind521_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_bind521_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return record(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_bind521_source' and len(own['files'])==4,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_longwall_runtime521_preparation',schema_version=1,cases=7,retained_Train_conditions=1,new_TrainCal_conditions=6,
        new_source_tests=12,generated_files=9,maximum_generated_bytes=8*MIB,
        qualified_backend_maximum_wall_seconds=604800,compiler_allowed=False,native_allowed=False,models_allowed=False,
        reservations_allowed=False,full_P8_accepted=False,P7_results_required=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    sys.path.insert(0,str(SDK))
    path=C/'p8-runtime519-source-01/prepare-longwall-runtime519.py'
    need(path.read_bytes()==blob('93428124159385951c5b49d68557686d3fd4cc9c',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-runtime519/prepare-longwall-runtime519.py'),'qualified519_body')
    runtime=load('P8_bind521_runtime519',path);_,policy=runtime.declaration();runtime.basis(policy)
    path=C/'p8-scientific495-source-01/run-first-traincal495.py'
    need(path.read_bytes()==blob('5a0cccbb5efd6127980d46fd1c8251dd3cc16331',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-scientific495/run-first-traincal495.py'),'qualified495_context')
    original=load('P8_bind521_original495',path);_,_,retained,_,_,_,_=original.declaration()
    path=C/'p8-bind514-source-01/p8_repaired_runtime_binding.py'
    need(path.read_bytes()==blob('3cd49d98cf7d94f3bf3239fdbb49931a9afcdd8b',
        'Scripts/StructTrain/AxoneTimeLearner/p8_repaired_runtime_binding.py'),'qualified514_binder')
    load('p8_repaired_runtime_binding',path);sys.path.insert(0,str(OWN))
    binding=load('p8_longwall_runtime_binding',OWN/'p8_longwall_runtime_binding.py')
    return own,p,runtime,policy,retained,binding


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_executed=False,
        reservations_created=False,new_claims_created=False,full_P8_accepted=False)
    try:
        own,p,runtime,policy,retained,binding=declaration();protected={}
        def load_ref(row):
            need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_reference')
            protected[row['path']]={k:row[k] for k in ('bytes','sha256')};return read(row['path'],8*MIB)
        need(record(PREVIOUS/'verification.json')==dict(bytes=1217,sha256='b36b4f26c81821e3979e60081e997d900ed14b6a1f6dada8f818a0fa6b86d5ae') and
            read(PREVIOUS/'verification.json')['complete'] is True and natural(read(PREVIOUS/'owner.json')),'accepted514')
        need(record(PLATFORM/'verification.json')==binding.PLATFORM_PROOF and natural(read(PLATFORM/'owner.json')),'accepted520')
        context=read(PREVIOUS/'context.json');sources=context['sources'];need(len(sources)==7,'seven_retained_sources')
        inputs=read(D/'Reviews/p8-private-cases488-01/input-inventory.json')
        def input_bytes(name):
            need(name in inputs,'declared_inputs_only');path=retained.OLD_INPUTS/name
            need(record(path)==inputs[name],'unchanged_all_input_bits');return path.read_bytes()
        authority=dict(kind='axone_p8_actual520508493_runtime_binding',schema_version=1,producer_root=own['root_commit'],
            previous_runtime_authority=context['authority'],runtime_manifest=ref(runtime.OUT/'runtime.json'),
            platform_reader=ref(PLATFORM/'verification.json'),platform_owner=ref(PLATFORM/'owner.json'))
        binding.validate_authority(authority,load_ref);save(OUT/'authority.json',authority)
        observations=[];values=[]
        for row in sources:
            source=load_ref(row);key=source['planned_physical_execution_sha256']
            claim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json'
            if claim.exists():
                need(key==binding.repaired.RETAINED_TRAIN_KEY and read(claim)['attempt_id']=='p8-scientific495-span25-r01-seq-01','no_other_Train_claim')
                protected[str(claim)]=record(claim)
            observations.append(dict(case_id=source['id'],physical_key=key,first_claim_present=claim.exists(),first_claim=ref(claim) if claim.exists() else None))
            values.append(binding.candidate(source,authority,load_ref,input_bytes,row))
        need(sum(row['first_claim_present'] for row in observations)==1,'one_retained_six_unstarted')
        save(OUT/'first-claim-observations.json',dict(complete=True,observations=observations,new_claims_created=False))
        save(OUT/'context.json',dict(authority=authority,sources=sources,input_root=str(retained.OLD_INPUTS)))
        os.environ['AXONE_P8_LONGWALL_BINDING_CONTEXT']=str(OUT/'context.json')
        tests=load('test_p8_longwall_runtime_binding',OWN/'test_p8_longwall_runtime_binding.py');log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'new-tests.log').write_bytes(log.getvalue().encode());state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0),'new_binding_tests')
        generated=OUT/'generated/Bin'/binding.BASE;generated.mkdir(parents=True);rows=[];total=0
        for value,row in zip(values,sources):
            other=binding.candidate(load_ref(row),authority,load_ref,input_bytes,row)
            need(value==other and json.dumps(value,sort_keys=True,indent=2,allow_nan=False)==json.dumps(other,sort_keys=True,indent=2,allow_nan=False),'deterministic_bytes')
            name=binding.BASE+value['id']+'.json';r=save(OUT/'generated/Bin'/name,value);rows.append(dict(workspace_path=name,**r));total+=r['bytes']
        name=binding.BASE+'authority.json';r=save(OUT/'generated/Bin'/name,authority);rows.append(dict(workspace_path=name,**r));total+=r['bytes']
        name=binding.BASE+'index.json';path=OUT/'generated/Bin'/name
        r=save(path,dict(kind='axone_p8_longwall_runtime_candidate_index',schema_version=1,cases=7,retained_Train_conditions=1,new_TrainCal_conditions=6,
            runtime_fingerprint=binding.FINGERPRINT,inputs=rows,runtime_execution_allowed=False,actual_resource_ticket=None,
            permanent_physical_claim_required=True,qualified_backend_admitted_budgets=7,
            node_specific_resources_still_required=True,Test_admission_included=False,full_scientific_scenario_matrix_declared=False,full_P8_accepted=False));total+=r['bytes']
        need(total<=p['maximum_generated_bytes'] and len(rows)==8,'generated_budget')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        verify_runtime(read(runtime.OUT/'runtime.json'));runtime.basis(policy)
        need(all(record(path)==row for path,row in protected.items()),'immutable_inputs_after_reading')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],generated_files=9,generated_bytes=total,cases=7,
            retained_Train_conditions=1,new_TrainCal_conditions=6,source_inputs_and_physical_keys_unchanged=True,second_generation_byte_identical=True,
            runtime_fingerprint=binding.FINGERPRINT,index=ref(path),qualified_backend_admitted_budgets=7,
            actual_case_resource_and_permanent_claim_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_runtime_binding');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_bind521_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,
        maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
