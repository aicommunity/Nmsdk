from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,sys,shutil,subprocess,hashlib
p=PAYLOAD;B=Path(p['base']);A=B/'operators/count-C-factor-87cb3f4e-20261130';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.linux_count_training import context,launch
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
source=B/'requests'/p['source'];D=B/'requests'/p['job'];assert not D.exists();tests=json.loads((B/'readbacks/COn-count-runner-tests-20261130/result.json').read_bytes());assert tests['returncode']==0 and 'Ran 16 tests'in tests['stderr']and'\nOK\n'in tests['stderr'];assert Reservations.open_existing(B/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0
q=json.loads((source/'request.json').read_bytes());assert q['schema_version']==1 and not {'input_traversal','maximum_n0_length_proposals','capacitance_factor'}.intersection(q);original=json.loads((source/'original-job.json').read_bytes());assert original['configuration']['model']['branch']==p['branch'];D.mkdir();(D/'.gitattributes').write_bytes(b'* -text\n')
for name in ['original-job.json','initial-state.json','runtime.json']:shutil.copyfile(source/name,D/name)
q.update(schema_version=4,job_id=p['job'],run_id=p['job'],tool_commit='87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2',original_job=file_record(D/'original-job.json'),original_initial_state=file_record(D/'initial-state.json'),runtime=file_record(D/'runtime.json'),capacitance_factor=dict(kind='timelearner_capacitance_search_factor',schema_version=1,enabled=True,maximum_relative_change=.25,search=dict(enumeration='round_robin_absolute_C0_v1',minimum_scale=.75,maximum_scale=1.25,subdivision_depth=0,maximum_contexts=4,maximum_membranes=256,maximum_cursor_elements=8192)))
q['disk']=dict(minimum_free_bytes=p['floor'],maximum_output_bytes=p['disk']);q['limits']=dict(controller_memory_bytes=2*1024**3,native_memory_bytes=8*1024**3,preflight_memory_bytes=4*1024**3,controller_tasks=128,native_tasks=64,native_wall_seconds=36000,preflight_wall_seconds=900,whole_wall_seconds=39000);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n')
for a in [['init','-q'],['add','.'],['-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Declare measured C-On cold count Train; native preflights required']]:subprocess.run(['git','-C',str(D),*a],check=True,capture_output=True)
plan=context(D/'request.json');r=launch(D/'request.json');print(json.dumps(dict(dispatch=r,control_commit=subprocess.check_output(['git','-C',str(D),'rev-parse','HEAD'],text=True).strip(),request=file_record(D/'request.json'),original_C_Off_source=str(source),C_policy=q['capacitance_factor'],model_parameters_unchanged=True,all_other_search_and_physics_unchanged=True,native_preflights_pending=True)))
'''
rows=[dict(ip='12',base='/home/user/Nmsdk-experiments',source='stockgen-ns-classic-baseline-jump12-20261130',job='classic-nsgen-con-jump12-20261130-r2',branch=False,floor=32*1024**3,disk=4*1024**3),dict(ip='17',base='/media/user/Data/TimeLearnerRefactor',source='stockgen-ns-branch-m40-20261130',job='branch-nsgen-con-m40-20261130-r2',branch=True,floor=16*1024**3,disk=2*1024**3)]
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'COn-cold-count-'+p['ip'],p['ip'],s.replace('PAYLOAD',repr(p)),timeout=100):p['ip']for p in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result()))
  except BaseException as ex:print(fs[f],str(ex))

