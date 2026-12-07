from pathlib import Path
import os,sys,json,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
def read(name):
 e=json.loads((T/('tl-cycle-'+name+'-20261130.json')).read_bytes());assert e['rc']==0;return json.loads(e['stdout'])
v=dict(kind='timelearner_scientific_parallel_checkpoint',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 BranchNs_recognition=read('Win8-BranchNs-closed-recognition-timing-20261201'),
 BranchRs_complete32_primary=read('Jump12-Branch32-Data2-archive-current-20261201'),
 exact_catalogue_index=read('M40-Branch32-named-index-proof-r2-20261201'),
 new_Windows_cadence_request=json.loads((T/'branch-ns-quarter-cadence32-parallel4-win8-20261201-controls/request.json').read_bytes()),
 new_Windows_cadence_dispatch=read('branch-ns-quarter-cadence32-parallel4-win8-20261201-hidden-dispatch'),
 Windows_cadence_current=read('Win8-parallel-Ns32-current-20261201'),
 Linux_balanced_current=read('Jump12-actual-parallel-cohort-r2-20261201'),
 independent_reader_current=read('M40-Data2-independent-gallery-current-r2-20261201'),
 independent_reader_dispatch=read('M40-BranchRs-cadence32-Data2-independent-gallery-20261201-r2-dispatch'),
 fleet=json.loads((T/'tl-fleet-further-parallel-20261201-a1.json').read_bytes()),
 all_original_stages1_to12_complete=False,current_DOCX_updated=False,scientific_verdict=None)
dest=R/'Docs/StructTrain/TimeLearner/ScientificParallelCheckpoint-20261201-late.json';print(json.dumps(write_json_record(dest,v,output_root=dest.parent)['file']))
