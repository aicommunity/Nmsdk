"""Freeze only the first eligible condition in the accepted order; at most6 jobs."""
import sys,json,hashlib,copy,ast
from pathlib import Path
sys.dont_write_bytecode=True
H=Path(r'C:\Users\User\.codex\worktrees\dendr-timelearner2');R=H/'nmsdk';W=Path(__file__).parent;sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.dendr_case_replication import copy_exact,replicate_case
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.dendr_configuration import native_job
from Scripts.StructTrain.TimeLearner.dendr_training_phase_budget import short_profile,training_job
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job
ctx=contexts(json.loads((H/'management/matrix-manager-20261211-a11/storage.json').read_bytes()));P=ctx['primary'].checked();B=Path(r'\\10.245.1.17\disk4tb\Nmsdk-DendrTimeLearner-2-Work');prefix=R/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2'
ledger=json.loads((R/'Docs/StructTrain/DendrTimeLearner2/ShortResearchCaseLedger-20261212-a1.json').read_bytes());rows=[r for r in ledger['cases'] if r['phase']=='reference_screen'];locations={}
for batch,attempt in ((1,3),(2,3),(1,4),(2,4)):
 controller=f'short20k-reference-screen-b{batch}-20261212-a{attempt}'
 q=json.loads((W/controller/'request.json').read_bytes())
 for c in q['cases']:assert c['case_id'] not in locations;locations[c['case_id']]=(controller,B/'readbacks'/controller/'cases'/c['case_id'])
assert len(locations)==24
status=[]
for method in ('classic','branch'):
 candidates=sorted([r for r in rows if r['topology']==method],key=lambda r:(r['duration_ms'],r['capacitance_pf'],(('rs','ns') if method=='classic' else ('ns','rs')).index(r['normalization'])))
 chosen=None;preceding=[];pending=None
 for row in candidates:
  controller,directory=locations[row['id']];path=directory/'result.json'
  if not path.is_file():pending=row['id'];break
  result=json.loads(path.read_bytes());assert result['validity']=='valid' and result['initial_parameters_unchanged'] and result['search_physical_windows']==0
  if not result['reference_complete']:
   preceding.append(dict(case_id=row['id'],reference_complete=False,result_sha256=hashlib.sha256(path.read_bytes()).hexdigest()));continue
  audit_path=directory/'independent-references.json';audit=json.loads(audit_path.read_bytes());inner=audit['training_audit']['source_audit'];groups=inner['composite_measurements']['groups']
  assert inner['logical_groups']==4 and inner['native_probes']==24 and result['reference_windows']==24 and len(groups)==4
  assert {g['input_index'] for g in groups}==set(range(4)) and all(g['purpose']=='reference' and g['consumed'] and g['measured'] and g['geometry_validity']=='valid' and g['geometry_recomputed'] and g['primary_traces_checked']==6 for g in groups)
  assert inner['model_revision']==result['model_revision'] and audit['training_audit']['model_epoch']==0
  chosen=dict(kind='dendr_timelearner2_short20k_selected_reference_condition',schema_version=1,case_id=row['id'],topology=method,normalization=row['normalization'],capacitance_pf=row['capacitance_pf'],duration_ms=row['duration_ms'],frequency_hz=20000,initial_state='canonical',initial_model_revision=result['model_revision'],reference_complete=True,selection_closed_without_Test=True,preceding_ineligible_conditions=preceding,reference_controller=controller,source_result_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),source_audit_sha256=hashlib.sha256(audit_path.read_bytes()).hexdigest(),selection_uses_Train_or_Cal_or_Test=False)
  break
 if chosen is None:
  state=dict(topology=method,status='pending_higher_priority_condition' if pending else 'no_four_reference_condition',pending=pending)
  if pending is None and method=='branch':
   decision=dict(state,closed_reference_conditions=preceding,selection_uses_Train_or_Cal_or_Test=False)
   for context in ctx.values():
    folder=context.checked()/'runs/short20k-study-control-20261212-a1';folder.mkdir(parents=True,exist_ok=True);target=folder/'branch-search-decision.json'
    if target.exists():assert json.loads(target.read_bytes())==decision
    else:write_json_record(target,decision,output_root=folder)
  status.append(state);continue
 selected=W/('selected-'+method+'.json')
 if selected.exists():assert json.loads(selected.read_bytes())==chosen
 else:write_json_record(selected,chosen,output_root=W)
 for variant,relative in (('F',0.),('F1',.01),('F5',.05)):
  job=f'short20k-search-{method}-{variant.lower()}-20261212-a1';C=W/job
  if C.exists():assert json.loads((C/'selected-condition.json').read_bytes())==chosen;continue
  C.mkdir();copy_exact(W/'short-search-worker.py',C/'worker.py');copy_exact(selected,C/'selected-condition.json');copy_exact(R/'Scripts/StructTrain/TimeLearner/terminal_execution_evidence.py',C/'terminal_execution_evidence.py')
  common=(W/'engineering-common.py').read_text().replace('time.monotonic()+3600','time.monotonic()+21600')
  (C/'common.py').write_bytes(common.encode());cap=chosen['capacitance_pf'];norm=chosen['normalization'];duration=chosen['duration_ms']
  condition_path=prefix/'method-matrix-source-v1'/f'dtl2_{method}_span{duration}_c{cap}pf_{norm}_canonical_b2048_f.json';condition=json.loads(condition_path.read_bytes());original=copy.deepcopy(condition);condition['variant']=variant
  t=condition['training'];t.update(physical_packet_limit=512,reserved_final_and_restore_presentations=60,maximum_search_logical_probes=71,maximum_logical_probes_after_references=71,amplitude_relative_tolerance=relative)
  corpus_path=prefix/'measured-corpus-v1'/f'span{duration}-f20000.json';corpus=json.loads(corpus_path.read_bytes());pilot=f'resource-pilot-{method}-{norm}-c{cap}pf-f{2000 if cap==1000 else 20000}-20261207-a1';inputs=P/'incoming'/pilot;pilot_q=json.loads((inputs/'request.json').read_bytes())
  for name in ('kernel.json','receiver-archive.json'):assert hashlib.sha256((inputs/name).read_bytes()).hexdigest()==pilot_q['files'][name]
  base=native_job(condition,corpus,json.loads((inputs/'kernel.json').read_bytes()),json.loads((inputs/'receiver-archive.json').read_bytes()),job+'/'+chosen['case_id']);actual=training_job(base,short_profile());validate_job('train',actual)
  write_json_record(C/'original-24h-job.json',base,output_root=C);write_json_record(C/'train-job.json',actual,output_root=C)
  for p in C.glob('*.py'):ast.parse(p.read_bytes())
  q=dict(kind='dendr_timelearner2_short20k_single_search',schema_version=1,job_id=job,build_job='short20k-sdk-20261212-a1',dependencies=['short20k-sdk-20261212-a1','short20k-release-unstarted-20261212-a2'],technical_deadline_unix=json.loads((W/'start.json').read_bytes())['stop_new_operations_unix'],Main_memory_bytes=24*1024**3,Native_memory_bytes=16*1024**3,phase_policy=short_profile(),reader_overrides=['terminal_execution_evidence.py'],variant=variant,relative_tolerance=relative,maximum_Train_CLI_calls=1,maximum_windows=512,maximum_search_windows=450,reserved_fresh_windows=60,maximum_whole_case_seconds=7200,archive_closing_seconds=600,automatic_retry=False,old_repeat_slots_consumed=0,provenance=dict(condition_path=str(condition_path.relative_to(R)),condition_sha256=hashlib.sha256(condition_path.read_bytes()).hexdigest(),original_training=original['training'],actual_training=t,corpus_sha256=hashlib.sha256(corpus_path.read_bytes()).hexdigest(),kernel_sha256=pilot_q['files']['kernel.json'],receiver_archive_sha256=pilot_q['files']['receiver-archive.json']),files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in C.iterdir()})
  write_json_record(C/'request.json',q,output_root=C);pub=P/'runs'/(job+'-declaration');pub.mkdir()
  for p in list(C.iterdir())+[Path(__file__)]:
   if p.parent==C:
    for c in ctx.values():copy_exact(p,c.checked()/'incoming'/job/p.name)
   write_json_record(pub/(p.name+'.archive.json'),store(p,ctx['primary']),output_root=pub)
  assert replicate_case(ctx,pub.name)['all_destinations_verified']
 status.append(dict(topology=method,status='three_search_cases_prepared_not_launched',selected=chosen['case_id']))
print(json.dumps(status,indent=2))
