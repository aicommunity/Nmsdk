from pathlib import Path
import os,sys,json,hashlib,copy,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
original=json.loads((T/'tl-finite-native-acceptance-repaired-14-20261202-dispatch.json').read_bytes())['request'];q=copy.deepcopy(original)
name='win14-additional-profile-native14-20261202';D=T/(name+'-controls');assert not D.exists();D.mkdir();B=q['worker_root'];q.update(job_id=name,task_name='TimeLearner-'+name,output_root=B+'/jobs/'+name,aggregate_memory_bytes=6*1024**3,native_memory_bytes=4*1024**3,native_maximum_wall_seconds=1200,total_wall_seconds=4800,minimum_free_bytes=32*1024**3,maximum_output_bytes=512*1024**2)
for k in ('reader_sha256','previous_attempt','original_failure'):q.pop(k,None)
declaration=json.loads((R/'Docs/StructTrain/TimeLearner/AdditionalProfilesFiniteAcceptanceDeclaration-20261202.json').read_bytes());q['expected_test_ids']=declaration['create'];q['import_test_ids']=declaration['fresh_import_separate_process_each'];q['waveform_test_ids']=declaration['waveform'];q['expected_total_tests']=14;q['declaration_source_commit']='49008faf0';q['requirement']='AdditionalPhysicsMatrixDeclaration-20261129: missing private native archives, fresh import/growth and legacy waveform equivalence';q['profile_names']=['TLAdditionalAsymRmD001C1e9F2000','TLAdditionalTauH0C25e11F2000','TLAdditionalSymInhC1e9F2000'];q['expected_waveform_csv']=48
worker=(T/'win14-physical-snapshot-r6-native18-20261202-r3-controls/worker.py').read_text('utf8')
worker=worker.replace('datetime,traceback,subprocess,ctypes,ctypes.wintypes','datetime,traceback,subprocess,ctypes,ctypes.wintypes,time,shutil')
worker=worker.replace('from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate','from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,audit_junit,_environment')
worker=worker.replace("before=_source_snapshot(A,q['actor_commit']);closure=source_closure(S)","started=time.monotonic()\n def guard(state=None):\n  require(time.monotonic()-started<q['total_wall_seconds'],'profile_gate_wall_budget')\n  require(shutil.disk_usage(Path(q['worker_root'])).free>=q['minimum_free_bytes'],'profile_gate_disk_floor')\n  require(sum(p.stat().st_size for p in O.rglob('*') if p.is_file())<=q['maximum_output_bytes'],'profile_gate_output_budget')\n guard()\n before=_source_snapshot(A,q['actor_commit']);closure=source_closure(S)")
worker=worker.replace("artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))}","artifact_directories={'TIMELEARNER_PROFILE_TEST_DIR':'profiles'}")
extra=r""" profiles=O/'native-gate/test-artifacts/profiles'
 require({p.name for p in profiles.iterdir()}=={name+'.json'for name in q['profile_names']},'private_profile_archive_inventory')
 profile_records={p.name:file_record(p)for p in profiles.iterdir()}
 write('profile-archives.json',profile_records)
 import_results=[]
 for index,identity in enumerate(q['import_test_ids']):
  guard();directory=O/('fresh-import-'+str(index));directory.mkdir();native=directory/'native';native.mkdir()
  values={key:manifest['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}
  values.update({key:None for key in ARTIFACT_ENVIRONMENT});values.update(TIMELEARNER_ARCHIVE_TEST_DIR=str(profiles),TIMELEARNER_EXECUTION_OUTPUT=str(native),TIMELEARNER_COMPOSITE_OUTPUT=str(directory/'native-composite'),TIMELEARNER_COMPAT_BASELINE=None,TIMELEARNER_COMPAT_CHILD=None,TIMELEARNER_ARCHIVE_CHILD_INPUT=None,TIMELEARNER_ARCHIVE_CHILD_OUTPUT=None)
  with _environment(values):
   process=backend.execute(manifest,['--gtest_filter='+identity,'--gtest_output=xml:'+str(directory/'native.xml')],Path(manifest['executable']['path']).parent,directory/'process',memory_bytes=q['native_memory_bytes'],maximum_processes=64,maximum_wall_seconds=q['native_maximum_wall_seconds'],lock_file=Path(q['worker_root'])/'locks/worker.lock',cooperative_capture=True,monitor=guard)
  write('fresh-import-'+str(index)+'-process.json',process)
  require(process['execution']=='completed' and process['all_processes_closed'] and process['runtime_provenance']=='loaded_files_captured' and process['cooperative_capture']=='completed','fresh_private_profile_import_failed:'+identity)
  inventory=audit_junit(directory/'native.xml',[identity],full_names=True);require(inventory['assertion_status']=='passed','fresh_private_profile_import_assertion')
  require({p.name:file_record(p)for p in profiles.iterdir()}==profile_records,'profile_source_changed_on_import')
  import_results.append(dict(id=identity,inventory=inventory,process=file_record(O/('fresh-import-'+str(index)+'-process.json')),junit=file_record(directory/'native.xml')))
 guard();wave=dict(spec,expected_test_ids=q['waveform_test_ids']);write('waveform-gate.json',wave)
 waveform=run_native_gate(O/'waveform-gate.json',O/'waveform-gate');write('waveform-gate-result.json',waveform)
 require(waveform['execution']=='completed' and waveform['validity']=='valid' and waveform['assertion_status']=='passed' and waveform['inventory']['observed']==len(q['waveform_test_ids']),'private_legacy_waveform_controls_failed')
 waveform_directory=O/'waveform-gate/test-artifacts/profiles';waves={p.name:file_record(p)for p in waveform_directory.iterdir()}
 require(len(waves)==q['expected_waveform_csv'] and all(name.endswith('.csv')for name in waves),'profile_waveform_primary_inventory')
 write('waveform-primary.json',waves);write('fresh-import-results.json',dict(cases=import_results));guard()
"""
worker=worker.replace(' python=None',extra+' python=None',1)
worker=worker.replace("native_tests=len(q['expected_test_ids']),python_corpus_tests=python,","native_tests=q['expected_total_tests'],profile_archives=profile_records,import_results=import_results,waveform_tests=len(q['waveform_test_ids']),waveform_csv_files=len(waves),python_corpus_tests=python,")
ast.parse(worker);(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');(D/'declaration.json').write_text(json.dumps(declaration,indent=2)+'\n','utf8')
p=pack_controls(D,'Declare exact 14 additional-profile controls, real archives and separate fresh-process imports');p.update(job=name,base=B,actor=q['actor'],python=q['python_executable'],worker_sha256=q['worker_sha256'])
old=ast.parse((T/'tl-dispatch-closed-native-proof-archives-20261202.py').read_text('utf8'));node=next(n for n in ast.walk(old) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='s'for t in n.targets) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='replace' and isinstance(n.value.func.value,ast.Constant));transport=node.value.func.value.value
transport=transport.replace('maximum_wall_seconds=3600','maximum_wall_seconds=4800').replace('PAYLOAD',repr(p));ast.parse(transport)
launch=remote('additional-profile-native14-dispatch','14',transport,py=q['python_executable']+' -X utf8',timeout=90)
(T/'tl-additional-profile-native14-20261202-dispatch.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
