from pathlib import Path
import sys,json,hashlib,runpy,copy
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path[:0]=[q['actor'],q['plotting_site']];assert hashlib.sha256((C/'controller.py').read_bytes()).hexdigest()==q['controller_sha256']
m=runpy.run_path(str(C/'controller.py'));m['run'](str(C/'request.json'))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
restored=Path(q['data'])/'workspaces/matched-independent-reader'/(q.get('reuse_closed_restoration')or q['job_id'])/'restored';producer=json.loads((restored/'producer/request.json').read_bytes());evaluation=json.loads((restored/'controls'/q['source_evaluation_job']/'request.json').read_bytes());checks={}
for name,reason in [('wrong_model_revision','matched_reader_DATA4_model_or_history_changed'),('wrong_source_sha256','matched_reader_DATA4_original_source_bytes:physical_DATA')]:
 bad=copy.deepcopy(evaluation)
 if name=='wrong_model_revision':bad['source_model_revision']='0'*64
 else:bad['source']['physical_DATA']['sha256']='0'*64
 try:m['archived_DATA4_training_source'](restored,producer,bad)
 except ValueError as error:
  assert str(error)==reason,(name,str(error));checks[name]=str(error)
 else:raise AssertionError('bad archived DATA4 source admitted:'+name)
O=Path(q['base'])/'readbacks'/q['job_id'];write_json_record(O/'negative-source-bindings.json',dict(execution='completed',checks=checks,new_Native_calls=0,new_Train=False),output_root=O)
