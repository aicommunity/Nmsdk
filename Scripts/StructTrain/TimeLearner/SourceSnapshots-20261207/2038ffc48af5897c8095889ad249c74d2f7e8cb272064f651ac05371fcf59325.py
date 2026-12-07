from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json
h=json.loads(Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-branch-m40-20261130/train/native/train_stopped_summary.json').read_bytes())['historical_summary'];print(json.dumps(dict(ledger_keys=list(h['recovery_ledger']),edit_type=type(h['applied_edits']).__name__,last_rejection=h['rejections'][-1],candidate_keys=list(h['candidates'][0]))))
"""
print(json.dumps(remote('Worker4-recovery-schema-facts','4',s))[:2500])
