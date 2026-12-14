"""Declare corruption checks for actual axonal primary evidence; source generation only."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[3]
SOURCES=('Scripts/StructTrain/AxoneTimeLearner/Test-Server15AxoneProbeEvidence.py','Scripts/StructTrain/TimeLearner/native_evidence.py')
TARGET=ROOT/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-external-evidence-checks-v1.json'

def main():
    records=[];names=[]
    for path in SOURCES:
        data=(ROOT/path).read_bytes().replace(b'\r\n',b'\n');records.append({'workspace_path':path,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()})
        if path==SOURCES[0]:names=re.findall(r'def (test_\w+)\(',data.decode('utf-8'))
    if len(names)!=11:raise ValueError('evidence_check_inventory_changed')
    value={'kind':'axone_probe_evidence_check_contract','schema_version':1,'protocol_id':'P2-external-evidence-checks-v1','source_records':records,
           'expected_tests':11,'test_names':names,'server':'10.245.1.15','model_executed':False,
           'input':'One actually valid C++ axonal observation with its primary CSV from a sealed, closed native Job; the containing gate need not have every engineering assertion passed.',
           'trace_projection':{'input_columns':['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output'],
                               'output_columns':['time','stimulus','soma0','soma1'],'operation':'Copy the original tokens for time, source, soma1, soma2 without resampling or rounding.'},
           'family':'axone_full_burst; explicit axonal entry point. Existing owner-bound Classic/Branch and training-summary admission remain separate.',
           'mutations':'Family, peak policy, missing wave, global/later peak substitution, revision, missing request, duplicate primary tick, unknown spike count, unobserved source time.',
           'maximum_wall_seconds':300,'maximum_memory_bytes':1024**3,'training':False,'full_native_gate_accepted':False,'scientific_verdict':None}
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    if TARGET.exists() and TARGET.read_bytes()!=payload:raise FileExistsError('publish a new evidence-check version')
    TARGET.write_bytes(payload);print(json.dumps({'source_checks':len(names),'model_execution_performed':False}))
if __name__=='__main__':main()
