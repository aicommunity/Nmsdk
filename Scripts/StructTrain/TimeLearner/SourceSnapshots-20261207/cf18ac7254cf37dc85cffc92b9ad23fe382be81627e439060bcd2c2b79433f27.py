from pathlib import Path
import os,sys,json,hashlib
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
v=json.loads(json.loads((T/'tl-cycle-Jump12-Data2-archive-proof-results-20261201-20261130.json').read_bytes())['stdout']);f=v['files'];assert f['terminal.json']['value']['execution']=='completed'
assert f['terminal.json']['value']['tested_module_sha256']==hashlib.sha256((R/'Scripts/StructTrain/TimeLearner/external_archive.py').read_bytes()).hexdigest()
dest=R/'Docs/StructTrain/TimeLearner/ArchiveData2References-20261201.verification.json';print(json.dumps(write_json_record(dest,dict(kind='timelearner_archive_data2_actual_server_verification',schema_version=1,producer=v,control_commit='0c0aa56371846d638a722b3de5fded57727a45e3',request_sha256='66714b966bfa31c4285c05b6460ef16bbf12d5282e4f6f56270ff36b8bb99c86',Windows_specific_test_not_run=True,unique_scientific_primary_not_yet_published=True,new_Native_calls=0,scientific_verdict=None),output_root=dest.parent)['file']))
