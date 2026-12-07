from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
j='Jump12-BranchRs-cadence32-Data2-full-primary-20261201'
def remote(name):
 e=json.loads((T/('tl-cycle-'+name+'-20261130.json')).read_bytes());assert e['rc']==0;return json.loads(e['stdout'])
v=dict(kind='timelearner_closed32_Data2_primary_launch',schema_version=1,request=json.loads((T/(j+'-controls')/'request.json').read_bytes()),dispatch=remote(j+'-dispatch'),actual_kernel_observation=remote('Jump12-Branch32-Data2-archive-current-20261201'),source_conditions=32,source_observations=256,primary_collection_completed=False,independent_reader_and_figures_pending=True,new_Native_calls=0,scientific_verdict=None)
dest=R/'Docs/StructTrain/TimeLearner/BranchRsCadence32Data2Primary-20261201.launch.json';print(json.dumps(write_json_record(dest,v,output_root=dest.parent)['file']))
