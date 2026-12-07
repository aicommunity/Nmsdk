from pathlib import Path
import json,sys
c=Path(sys.argv[1]);d=json.loads((c/'orchestration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.prepared_threshold import prepare
try:
 result=prepare(d['baseline_controls'],c,d['inputs'],d['output'],d['run_id'])
except ValueError as e:
 if str(e)!='threshold_no_target_preserving_gap':raise
 result=dict(kind='timelearner_no_target_preserving_threshold_gap',schema_version=1,calibration='nonseparable',criterion='target_maximum_has_no_strictly_lower_foil_maximum',native_confirmation_not_run=True,training_completed=False,scientific_verdict=None)
(c/'preparation-result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
