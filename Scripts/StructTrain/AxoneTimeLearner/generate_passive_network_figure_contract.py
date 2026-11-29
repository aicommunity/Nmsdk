"""Freeze passive-network figure code and its actual accepted audit producers."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols'

def main():
    native=ROOT/f'{BASE}/unified-validation-dependencies-v1.json';dependencies=json.loads(native.read_bytes());records=[]
    for role,name,extension in [('producer','Plot-Server15PassiveNetwork','.py'),('seal','Seal-Server15Attempt','.py'),
        ('controller','Render-Server15PassiveNetwork','.ps1')]:
        source=f'Scripts/StructTrain/AxoneTimeLearner/{name}{extension}'
        records.append({'role':role,'source':source,'stage_file':name+'-passive-figures-v1'+extension,
            'sha256':hashlib.sha256((ROOT/source).read_bytes()).hexdigest()})
    value={'kind':'axone_passive_network_figure_recipe','schema_version':1,
        'native_source_commit':'ea1789b8ee7369d46bb3269df1ffc65fd486e7b8','entries':records,
        'native_dependencies_sha256':hashlib.sha256(native.read_bytes()).hexdigest(),
        'analysis_producer_sha256':{r['role']:r['sha256'] for r in dependencies['entries'] if r['role'] in ('archive','readout')},
        'requires_closed_cost_analysis_before_rendering':True,'expected_png':4,'expected_svg':4,
        'source_gate':'network-archive-full-ea1789b8-01','classification':False,'actual_png_review_required':True}
    target=ROOT/f'{BASE}/passive-network-figures-v1.json';raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=raw:raise FileExistsError('freeze a new passive figure version')
    target.write_bytes(raw);print(json.dumps({'expected_png':4,'models_executed':False}))

if __name__=='__main__':main()
