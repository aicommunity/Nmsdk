"""Bind retained seven P8 inputs to repaired508; no Native/model/reservation."""
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-bind514-source-01'
OUT=D/'Reviews/p8-repaired-candidates514-01'
JOB=C/'p8-bind514-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
SOURCE495='5a0cccbb5efd6127980d46fd1c8251dd3cc16331'
SOURCE510='3eaad5de902e2fcc33b149fbf6229f2e43435b93'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificTrainCal.cpp'
HEADER='Tests/Integration/Support/AxoneP8ScientificFiles.h'
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_bind514_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'one_file_bound')
    with Path(path).open('xb') as stream:stream.write(raw)
    return record(path)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_bind514_source' and len(own['files'])==4,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_repaired_runtime514_preparation',schema_version=1,cases=7,retained_Train_conditions=1,new_TrainCal_conditions=6,
        new_source_tests=17,generated_files=10,maximum_generated_bytes=8*MIB,
        existing_backend_maximum_wall_seconds=86400,long_wall_backend_qualification_required=True,
        compiler_allowed=False,native_allowed=False,models_allowed=False,reservations_allowed=False,
        full_P8_accepted=False,P7_results_required=False,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),
        'published_scope')
    entry=C/'p8-scientific495-source-01/run-first-traincal495.py'
    need(entry.read_bytes()==blob(SOURCE495,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-scientific495/run-first-traincal495.py'),'qualified495_context')
    original=load('P8_bind514_original495',entry);_,_,retained,constructor,lifecycle,limits,legacy=original.declaration()
    original.candidate_ready(retained,constructor,lifecycle,legacy)
    entry=C/'p8-cal510-source-01/run-retained-cal510.py'
    need(entry.read_bytes()==blob(SOURCE510,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-cal510/run-retained-cal510.py'),'qualified508_reader_context')
    current=load('P8_bind514_current510',entry);_,_,new_lifecycle,_=current.declaration();current.artifact_ready(new_lifecycle)
    return own,p,original,retained,constructor,lifecycle,limits,legacy,current,new_lifecycle


def section(raw,start,end,*,include_end=False):
    need(raw.count(start)==1,'unique_source_section_begin');tail=raw[raw.index(start):]
    need(end in tail,'source_section_end');return tail[:tail.index(end)+(len(end) if include_end else 0)]


def constructor_equivalence(binding,previous):
    old=blob(binding.OLD_COMPILED,CPP);new=blob(binding.SOURCE507,CPP)
    rows={}
    def equal(name,first,second):
        need(first==second and len(first)>0,'unchanged_'+name)
        r=dict(bytes=len(first),sha256=hashlib.sha256(first).hexdigest());rows[name]=dict(previous=r,current=dict(r))
    equal('ScientificFiles_header',blob(binding.OLD_COMPILED,HEADER),blob(binding.SOURCE507,HEADER))
    equal('fixture_SetUp_Fresh_Load',section(old,b'    void SetUp()override{',b'    VerificationProtocol Protocol('),
        section(new,b'    void SetUp()override{',b'    VerificationProtocol Protocol('))
    start=b'TEST_F(AxoneP8ScientificTrainCal, BuildsSymmetricM4ArborWithoutCalculations)'
    end=b'TEST_F(AxoneP8ScientificTrainCal, ExecutesPublishedTrainingAndJointCalibration)'
    equal('symmetric_constructor_body',section(old,start,end),section(new,start,end))
    train=b'    void Train(){';cal=b'    QJsonObject Calibrate(){';ending=b'return report;\n    }'
    need(section(old,train,cal)==section(new,train,cal) and section(old,cal,ending,include_end=True)==
        section(new,cal,ending,include_end=True),'unchanged_full_Train_and_Cal_bodies')
    need(new.count(b'Train();Reset(arbor,false);const auto report=Calibrate();Export(report,summary);')==1,
        'explicit_quiescent_Reset_between_Train_and_Cal')
    backend=SDK/'Scripts/StructTrain/TimeLearner/windows_process.py';raw=backend.read_bytes()
    need(b'.1 <= maximum_wall_seconds <= 86400' in raw,'actual_frozen24h_backend_contract')
    value=dict(kind='axone_p8_retained_constructor_source_equivalence',schema_version=1,complete=True,
        previous_compiled_root=binding.OLD_COMPILED,current_compiled_root=binding.SOURCE507,
        previous_constructor_controller=previous['constructor_controller'],previous_constructor_reader=previous['constructor_reader'],
        equal_sections=rows,full_Train_body_unchanged=True,Cal_body_unchanged=True,explicit_post_Train_Reset_present=True,
        constructor_reexecuted=False,model_calculations=False,new_TrainCal_or_Evaluation_scientifically_accepted=False,
        current_backend=ref(backend),current_backend_maximum_wall_seconds=86400)
    save(OUT/'constructor-equivalence.json',value);return value


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_executed=False,
        reservations_created=False,full_P8_accepted=False)
    try:
        own,p,original,retained,constructor,lifecycle,limits,legacy,current,new_lifecycle=declaration();sys.path.insert(0,str(OWN))
        binding=load('p8_repaired_runtime_binding',OWN/'p8_repaired_runtime_binding.py')
        context=read(retained.OUT/'context.json');previous=context['authority'];sources=context['sources']
        need(len(sources)==7,'seven_retained_sources');protected={}
        inputs=read(D/'Reviews/p8-private-cases488-01/input-inventory.json')
        def input_bytes(name):
            need(name in inputs,'declared_old_input_only');path=retained.OLD_INPUTS/name
            need(record(path)==inputs[name],'unchanged_all_input_bits');return path.read_bytes()
        def load_ref(row):
            need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_reference')
            protected[row['path']]={k:row[k] for k in ('bytes','sha256')};return read(row['path'],8*MIB)
        equality=constructor_equivalence(binding,previous)
        authority=dict(kind='axone_p8_actual508493_runtime_binding',schema_version=1,producer_root=own['root_commit'],
            previous_runtime_authority=previous,runtime_manifest=ref(current.ARTIFACT/'runtime.json'),
            artifact_proof=ref(current.ARTIFACT/'verification.json'),artifact_owner=ref(current.ARTIFACT/'owner.json'),
            constructor_source_equivalence=ref(OUT/'constructor-equivalence.json'))
        binding.validate_authority(authority,load_ref);save(OUT/'authority.json',authority)
        values=[];claim_observations=[]
        for row in sources:
            source=load_ref(row);published=legacy.training.read(blob(original.PUB_BIN,legacy.BASE+source['id']+'.json',CACHE/'Bin'))
            legacy.validate_candidate(published,source,previous,load_ref,input_bytes,row);values.append(source)
            key=source['planned_physical_execution_sha256'];claim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json'
            if claim.exists():
                need(key==binding.RETAINED_TRAIN_KEY and read(claim)['attempt_id']=='p8-scientific495-span25-r01-seq-01','only_original_Train_claim_exists')
                protected[str(claim)]=record(claim)
            claim_observations.append(dict(case_id=source['id'],physical_key=key,first_claim_present=claim.exists(),
                first_claim=ref(claim) if claim.exists() else None))
        need(sum(row['first_claim_present'] for row in claim_observations)==1,'one_retained_and_six_unstarted_sources')
        save(OUT/'first-claim-observations.json',dict(complete=True,observations=claim_observations,new_claims_created=False))
        test_context=dict(authority=authority,sources=sources,input_root=str(retained.OLD_INPUTS))
        save(OUT/'context.json',test_context);os.environ['AXONE_P8_REPAIRED_BINDING_CONTEXT']=str(OUT/'context.json')
        tests=load('test_p8_repaired_runtime_binding',OWN/'test_p8_repaired_runtime_binding.py');log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'new-tests.log').write_bytes(log.getvalue().encode());state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests']==dict(tests_run=17,failures=0,errors=0,skipped=0),'new_binding_tests')
        generated=OUT/'generated/Bin'/binding.BASE;generated.mkdir(parents=True);rows=[];total=0
        for value,source_ref in zip(values,sources):
            candidate=binding.candidate(value,authority,load_ref,input_bytes,source_ref)
            other=binding.candidate(value,authority,load_ref,input_bytes,source_ref)
            need(candidate==other and json.dumps(candidate,sort_keys=True,indent=2,allow_nan=False)==
                json.dumps(other,sort_keys=True,indent=2,allow_nan=False),'deterministic_candidate_bytes')
            name=binding.BASE+value['id']+'.json';r=save(OUT/'generated/Bin'/name,candidate);rows.append(dict(workspace_path=name,**r));total+=r['bytes']
        for name,value in [('authority.json',authority),('constructor-equivalence.json',equality)]:
            name=binding.BASE+name;r=save(OUT/'generated/Bin'/name,value);rows.append(dict(workspace_path=name,**r));total+=r['bytes']
        uri=(Path(limits['capacity_registry'])/'capacity.sqlite3').resolve().as_uri()+'?mode=ro'
        with sqlite3.connect(uri,uri=True,timeout=10) as db:
            db.execute('PRAGMA query_only=ON')
            amounts={state_name:db.execute('SELECT COALESCE(SUM('+column+'),0) FROM allocations WHERE state=?',(state_name,)).fetchone()[0]
                for state_name,column in (('reserved','requested'),('committed','actual'))}
        save(OUT/'capacity-snapshot.json',dict(quantities=amounts,new_reservations_created=False,remaining_six_prospective_TrainCal_bytes=48*GIB,
            actual_case_resource_admission_still_required=True,Test_admission_included=False))
        name=binding.BASE+'index.json';path=OUT/'generated/Bin'/name
        r=save(path,dict(kind='axone_p8_repaired_runtime_candidate_index',schema_version=1,cases=7,retained_Train_conditions=1,
            new_TrainCal_conditions=6,runtime_fingerprint=binding.FINGERPRINT,inputs=rows,runtime_execution_allowed=False,
            actual_resource_ticket=None,permanent_physical_claim_required=True,existing_backend_admitted_conditions=0,
            long_wall_backend_qualification_required=True,full_scientific_scenario_matrix_declared=False,full_P8_accepted=False));total+=r['bytes']
        need(total<=p['maximum_generated_bytes'] and len(rows)==9,'generated_budget')
        current.artifact_ready(new_lifecycle);original.candidate_ready(retained,constructor,lifecycle,legacy)
        need(all(record(path)==row for path,row in protected.items()),'immutable_sources_and_evidence_after_reading')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],generated_files=10,generated_bytes=total,cases=7,
            retained_Train_conditions=1,new_TrainCal_conditions=6,source_inputs_and_physical_keys_unchanged=True,
            second_generation_byte_identical=True,runtime_fingerprint=binding.FINGERPRINT,index=ref(path),
            constructor_evidence_reused_without_reexecution=True,existing_backend_admitted_conditions=0,long_wall_backend_qualification_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_repaired_runtime_preparation');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_bind514_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,
        maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
