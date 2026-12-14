"""Freeze exact external controller/analysis bytes for one shared SDK."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def main():
    records=[]
    for role,name in [('archive','Analyze-Server15NetworkArchive'),('readout','Analyze-Server15NativeReadout'),
        ('probe','Analyze-Server15AxoneNativeProbe'),('local','Analyze-Server15LocalTraining'),
        ('learned','Analyze-Server15LearnedReadout'),('managed','Analyze-Server15ManagedTraining'),
        ('calibration','Analyze-Server15ThresholdCalibration'),('cost','Analyze-Server15NativeProbeCost'),('seal','Seal-Server15Attempt')]:
        path=f'Scripts/StructTrain/AxoneTimeLearner/{name}.py'
        records.append({'role':role,'source':path,'stage_file':name+'-unified-v1.py','sha256':hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),'stage_from_source':True})
    records.extend([
        {'role':'native_controller','stage_file':'Validate-Server15NativeStudy-v3.ps1','sha256':'ba011b2d79d7ac5100da6c3ad6565d34c1e871ac2e70b63ea385f10242bca477','stage_from_source':False},
        {'role':'existing_controller','stage_file':'Run-Server15ExistingStudy-v1.ps1','sha256':'b7171f897879f3ea4a45c3e4fd2d2b83979e7707aa9a908412e4dea407bf194c','stage_from_source':False},
        {'role':'primary_auditor','stage_file':'native_evidence-axone-v8.py','sha256':'6a14cb83db36a11e14e96362f0756682495a5d343da03b6b0b1fb4d30f0ae97c','stage_from_source':False}])
    value={'kind':'axone_unified_validation_dependencies','schema_version':1,'entries':records,
        'scope':'One fully built immutable SDK; separate complete native gates and independent analyses. No reuse of auxiliary diagnostic executable.'}
    target=ROOT/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/unified-validation-dependencies-v1.json'
    raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=raw:raise FileExistsError('freeze a new unified dependency version')
    target.write_bytes(raw);print(json.dumps({'dependencies':len(records),'models_executed':False}))

if __name__=='__main__':main()
