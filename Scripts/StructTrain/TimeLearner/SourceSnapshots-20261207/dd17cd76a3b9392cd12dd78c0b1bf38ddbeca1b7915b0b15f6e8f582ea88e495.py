from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json
h=json.loads(Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-branch-m40-20261130/train/native/train_stopped_summary.json').read_bytes())['historical_summary'];print(json.dumps(dict(ledger_keys=list(h['recovery_ledger']),edit_example=h['applied_edits'][:1],search_probes_type=type(h['search_probes']).__name__,last_rejection=h['rejections'][-1],candidate_keys=list(h['candidates'][0]))))
"""
print(json.dumps(remote('Worker4-recovery-compact-schema','4',s))[:4000])
