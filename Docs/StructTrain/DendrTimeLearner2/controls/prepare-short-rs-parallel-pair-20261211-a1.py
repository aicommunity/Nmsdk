import sys,json,hashlib,inspect,importlib.util
from copy import deepcopy
from pathlib import Path
sys.dont_write_bytecode=True
H=Path('C:/Users/User/.codex/worktrees/dendr-timelearner2');R=H/'nmsdk';sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.dendr_short_condition_bridge import stage,RS_CONDITIONS
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.dendr_case_replication import copy_exact,replicate_case
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
c=contexts(load(H/'management/matrix-manager-20261211-a8/storage.json'));root=c['primary'].checked()
work=H/'management/short25-rs-parallel-pair-20261211-a1';work.mkdir()
template=(H/'management/short25-b512-compact-20261211-a1/actor.py').read_text(encoding='utf8')
entries=[]
for identity,budget in RS_CONDITIONS.items():
 result=stage(H/'management/matrix-manager-20261211-a8/datasdk',c['primary'],'compact-rs-20261211-a1',condition_id=identity,compact=True)
 require(result['status']=='prepared_not_launched','Rs_pair_preserve_existing_attempt')
 w=work/('b'+str(budget));w.mkdir();prep=dict(result,resource_admission=result['resource_admission'])
 write_json_record(w/'preparation.json',prep,output_root=w)
 job=result['job_id'];incoming=root/'incoming'/job;q=load(incoming/'request.json');expected=result['resource_admission']
 control_job='short-rs-b'+str(budget)+'-preparation-20261211-a1'
 # Parameterise the standalone actor before inserting any remote/worker text.
 actor=template.replace("WORK=HOME/'management/short25-b512-compact-20261211-a1'","WORK=HOME/"+repr(w.relative_to(H).as_posix()))
 actor=actor.replace("CONDITION='dtl2_classic_span25_c1000pf_ns_canonical_b512_b'",'CONDITION='+repr(identity))
 actor=actor.replace("prep['B512_resource_admission']","prep['resource_admission']")
 actor=actor.replace('p[\'native_memory_bytes\']==3*GIB','p[\'native_memory_bytes\']==2*GIB')
 actor=actor.replace('p[\'worker_memory_bytes\']==5*GIB','p[\'worker_memory_bytes\']==4*GIB')
 actor=actor.replace('runs/b512-compact-preparation-20261211-a1','runs/'+control_job)
 actor=actor.replace('one schema3 B512 case','one declared schema3 Rs short case')
 (w/'actor.py').write_text(actor,encoding='utf8',newline='\n')
 spec=importlib.util.spec_from_file_location('rs_pair_b'+str(budget),w/'actor.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 require(module.addressed_resources(q,'Worker4',expected)['memory']==4*1024**3,'Rs_pair_positive_resource_contract')
 checks=[dict(case='exact_named_Rs_budget',accepted=True)]
 for name,key,value in [('other_condition','condition_id','foreign'),('other_host','worker_host','M40'),('other_schema','schema_version',4),('frequency_control','kind','dendr_timelearner2_condition_frequency_control'),('retry','technical_retry',True)]:
  bad=deepcopy(q);bad[key]=value
  try:module.addressed_resources(bad,'Worker4',expected)
  except AssertionError:checks.append(dict(case=name,rejected=True))
  else:raise AssertionError(name)
 bad=deepcopy(q);bad['short_bridge_admission']['worker_memory_bytes']-=1
 try:module.addressed_resources(bad,'Worker4',expected)
 except AssertionError:checks.append(dict(case='reduced_resource_claim',rejected=True))
 else:raise AssertionError('reduced_resource_claim')
 source='\n'.join((R/'Scripts/StructTrain/TimeLearner'/name).read_text(encoding='utf8') for name in ('dendr_retire_case.py','dendr_parallel_capacity.py','dendr_remote_campaign.py'))
 source+='\nGIB=1024**3\nCONDITION='+repr(identity)+'\nEXPECTED_ADMISSION='+repr(expected)+'\nEXPECTED_REQUEST='+repr(q)+'\n'
 source+=inspect.getsource(module.addressed_resources)
 source+='''
_original_phase_resources=phase_resources
def phase_resources(q,host):
    if q['schema_version']==3:return addressed_resources(q,host,EXPECTED_ADMISSION)
    return _original_phase_resources(q,host)
def addressed_execute(payload):
    assert payload['worker_host']=='Worker4' and payload['job_id']==EXPECTED_REQUEST['job_id']
    if payload['action']=='start':
        observed=execute(dict(payload,action='resources'))
        need=addressed_resources(EXPECTED_REQUEST,'Worker4',EXPECTED_ADMISSION)
        if observed['actual_available_memory']<need['memory']+GIB+256*1024**2:
            return dict(state='deferred_resources',required_memory=need['memory']+GIB+256*1024**2,observed=observed,scientific_operations_submitted=0)
    return execute(payload)
'''
 compile(source,'declared-Rs-pair-remote','exec')
 (w/'addressed-remote.py').write_text(source,encoding='utf8',newline='\n')
 proof=dict(kind='dendr_timelearner2_named_Rs_pair_actor_qualification',schema_version=1,execution='completed',validity='valid',condition_id=identity,
  total_resource_contracts=len(checks),resource_contracts=checks,remote_source_sha256=hashlib.sha256((w/'addressed-remote.py').read_bytes()).hexdigest(),native_model_calls=0)
 write_json_record(w/'actor-qualification.json',proof,output_root=w)
 published=root/'runs'/control_job;published.mkdir()
 paths=[(incoming/'request.json','request.json'),(w/'preparation.json','preparation.json'),(w/'actor.py','actor.py'),(w/'addressed-remote.py','addressed-remote.py'),(w/'actor-qualification.json','actor-qualification.json'),(Path(__file__),'source.py')]
 for p,label in paths:write_json_record(published/(label+'.archive.json'),store(p,c['primary']),output_root=published)
 for p in incoming.iterdir():copy_exact(p,c['replica'].checked()/'incoming'/job/p.name)
 require(replicate_case(c,control_job)['all_destinations_verified'],'Rs_pair_preparation_replica')
 entries.append(dict(condition_id=identity,budget=budget,job_id=job,request_sha256=result['request_sha256'],work=str(w),admission=expected,qualification=proof))
 declaration=dict(kind='dendr_timelearner2_named_short_Rs_parallel_pair',schema_version=1,entries=entries,maximum_scientific_Trains=2,
  included_in_original_640=True,new_method_conditions=0,technical_repeats=0,frequency_hz=2000,scientific_limits_changed=False)
write_json_record(work/'declaration.json',declaration,output_root=work)
print(json.dumps(dict(prepared=len(entries),native_model_calls=0,actor_contracts=sum(e['qualification']['total_resource_contracts'] for e in entries))))
