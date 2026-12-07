from tl_remote_api_20261130 import *
w=(T/'Elder-ClassicRs-pair-independent-reader4-20261130-controls/worker.py').read_text('utf8');w=w.replace('from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison','from Scripts.StructTrain.TimeLearner.frozen_fourth_reset_control import analyze_pair');start=w.index(' audits=[];pairs=[];observations=0');end=w.index('except BaseException as e:',start)
w=w[:start]+r''' proof=analyze_pair(R/'source-2/native',R/'source-3/native');saved=load(R/'source-0/causal-control-result.json')
 assert {k:v for k,v in proof.items()if k!='source_results'}=={k:v for k,v in saved.items()if k!='source_results'}
 for observed,original in zip(proof['source_results'],saved['source_results']):
  assert {k:v for k,v in observed.items()if k!='primary_bindings'}=={k:v for k,v in original.items()if k!='primary_bindings'}
  assert set(observed['primary_bindings'])==set(original['primary_bindings'])
  for name,r in observed['primary_bindings'].items():assert all(r[k]==original['primary_bindings'][name][k]for k in ['size','sha256'])
 for index in [2,3]:
  root=R/('source-'+str(index));loaded=load(root/'process/loaded-files.json')
  for rec in loaded:
   path=R/'actual-loaded-files'/rec['sha256']/Path(rec['path']).name;r=file_record(path);assert r['size']==rec['size']and r['sha256']==rec['sha256']
 assert proof['all_original_target_positive_controls_passed']and proof['first_trial_preintervention_response_preserved'];assert all(not row['recorded_spikes_before_fourth']for p in proof['source_results']for row in p['observed_trials']if row['metrics']['label']=='foil');guard();assert _source_snapshot(A,q['actor_commit'])==before
 for item in catalogues.values():assert file_record(Path(item['record']['path']))==item['record']
 report=dict(kind='timelearner_Classic_Rs_fourth_reset_independent_reader',schema_version=1,source_catalogues=catalogues,restorations=restorations,control_Git=dict(commit=head,tracked_bytes_verified=len(tracked)),recomputed=proof,observations_reaudited=4,archived_protocol_conclusions_recomputed=True,all_actual_loaded_bytes_verified=True,original_native_ownership_reattested=False,manual_visual_QA_pending=True,no_global_fourth_necessity_claim=True,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',report);files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_Classic_Rs_fourth_reset_independent_reader4',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogues={k:v['record']for k,v in catalogues.items()},archive_members_verified=sum(r['archive_members_verified']for r in restorations.values()),observations_reaudited=4,original_target_TP_both_orders=True,delayed_fourth_TN_both_orders=True,first_trial_causal_prefix_preserved=True,manual_visual_QA_pending=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);previous=None
 for attempt in range(6):
  try:
   record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest()
   if record==previous:break
   previous=record
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 else:raise RuntimeError('owned_reader_catalogue_not_settled')
 write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
'''+w[end:]
j='ClassicRs-baseline-fourth-reset-independent-reader4-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=json.loads((T/'Elder-ClassicRs-pair-independent-reader4-20261130-controls/request.json').read_bytes());q.update(job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/fourth-reset-78a95aff-20261130',actor_commit='78a95aff906d1099d9a02edab8f8a414a4e2a53c',catalogues={role:dict(relative='experiments/2026-11-30/'+name+'.json',sha256=sha)for role,name,sha in [('primary','ClassicRs-baseline-fourth-reset-full-primary-20261130','a18afa18f837525a2101dc71b035d904fe76ac6d52c2fcb763e58fcc7e6b38a1'),('figures','ClassicRs-baseline-fourth-reset-Soma-LT-report-20261130','2c421443283763aba9fd8242ac9e70fa24c63cb3d01c9acbaa60065504153df4')]},maximum_output_bytes=2*1024**3,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('4',q['base'],j,D,memory=7*1024**3,wall=19000))
