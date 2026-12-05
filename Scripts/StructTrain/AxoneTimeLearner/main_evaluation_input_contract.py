"""Check input-package dependencies before reserving permanent P6 claims."""
import hashlib
from pathlib import Path
import re

REQUIRED=(
    'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py',
    'Scripts/StructTrain/TimeLearner/collector_provenance.py',
    'Scripts/StructTrain/TimeLearner/native_gate_inputs.py',
)


def verify(recipe,source):
    rows=recipe.get('source_records')
    if type(rows) is not list:
        raise ValueError('main_eval_input_dependency_records_required')
    result=[]
    for name in REQUIRED:
        found=[row for row in rows if type(row) is dict and row.get('workspace_path')==name]
        if len(found)!=1:
            raise ValueError('main_eval_input_dependency_missing_or_duplicate:'+name)
        row=found[0]
        if (type(row.get('canonical_lf_bytes')) is not int or row['canonical_lf_bytes']<=0 or
            type(row.get('canonical_lf_sha256')) is not str or
            re.fullmatch('[0-9a-f]{64}',row['canonical_lf_sha256']) is None):
            raise ValueError('main_eval_input_dependency_invalid_record:'+name)
        raw=(Path(source)/name).read_bytes().replace(b'\r\n',b'\n')
        if len(raw)!=row['canonical_lf_bytes'] or hashlib.sha256(raw).hexdigest()!=row['canonical_lf_sha256']:
            raise ValueError('main_eval_input_dependency_source_changed:'+name)
        result.append(dict(row))
    return result
