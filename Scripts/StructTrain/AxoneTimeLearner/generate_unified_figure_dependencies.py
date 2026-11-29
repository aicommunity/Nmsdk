"""Freeze closed-data renderers without changing the active native SDK."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols'

def main():
    records=[]
    for role,name in [('local','Plot-Server15LocalTraining'),('cost','Plot-Server15NativeProbeCost'),
        ('calibration','Plot-Server15ThresholdCalibration'),('seal','Seal-Server15Attempt')]:
        source=f'Scripts/StructTrain/AxoneTimeLearner/{name}.py'
        records.append({'role':role,'source':source,'stage_file':name+'-figures-unified-v1.py',
            'sha256':hashlib.sha256((ROOT/source).read_bytes()).hexdigest()})
    native=ROOT/f'{BASE}/unified-validation-dependencies-v1.json';prior=json.loads(native.read_bytes())
    value={'kind':'axone_unified_figure_dependencies','schema_version':1,'entries':records,
        'native_dependencies_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
        'analysis_producer_sha256':{r['role']:r['sha256'] for r in prior['entries'] if r['role'] in ('local','cost','calibration')},
        'native_source_commit':'ea1789b8ee7369d46bb3269df1ffc65fd486e7b8',
        'scope':'Closed local/cost/calibration results only. Wait until cost measurement closes before rendering any figures.',
        'expected_png_counts':{'local':10,'cost':3,'calibration':12},'actual_png_review_required':True}
    target=ROOT/f'{BASE}/unified-figure-dependencies-v1.json';raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=raw:raise FileExistsError('freeze a new figure dependency version')
    target.write_bytes(raw);print(json.dumps({'figure_producers':len(records),'models_executed':False}))

if __name__=='__main__':main()
