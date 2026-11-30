"""Declare a post hoc correction after two real closed historical captures."""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
from pathlib import Path
import socket
import sys
import traceback

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
NAME='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-foundation-recognition-reference-correction-v2.json'


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--auditor',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060'
    out=a.output.resolve();assert out.is_relative_to(CONTROL) and not out.exists();out.mkdir()
    result={'kind':'foundation_recognition_reference_correction_preparation','schema_version':1,
            'complete':False,'models_executed':False,'native_build_started':False,
            'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        ast.parse(a.auditor.read_bytes())
        def pointer(name):
            relative='Seals/'+name+'/pointer.archive.json';raw=(DATA/relative).read_bytes();value=json.loads(raw)
            return value,{'archive_relative':relative,'sha256':hashlib.sha256(raw).hexdigest(),
                          'manifest_sha256':value['manifest']['sha256']}
        native,_=pointer('foundation-full-6d672d96-01');prior,_=pointer('passive-transfer-full-9db86b41-01')
        failed,failed_record=pointer('foundation-full-6d672d96-01-source-analysis-01')
        replacement,replacement_record=pointer('historical-recognition-reference-full-9db86b41-01')
        assert native['status']['native_checks_passed'] is True and prior['status']['native_checks_passed'] is True
        assert failed['status']['role']=='analysis' and failed['status']['analysis_complete'] is False
        assert replacement['status']['native_checks_passed'] is True and replacement['status']['process_closure']=='bound_windows_job_closed'
        recipe=json.loads((DATA/replacement['attempt_relative']/'source-protocol.json').read_bytes())
        assert recipe['kind']=='axone_historical_recognition_reference_contract'
        value={'kind':'axone_foundation_recognition_reference_correction','schema_version':1,
            'protocol_id':'P2-foundation-recognition-reference-correction-v2','runtime_execution_allowed':False,
            'posthoc_protocol_correction':True,'corrected_auditor_sha256':hashlib.sha256(a.auditor.read_bytes()).hexdigest(),
            'foundation_native_manifest_sha256':native['manifest']['sha256'],
            'previous_reference_manifest_sha256':prior['manifest']['sha256'],
            'failed_original_source_analysis':failed_record,'replacement_reference':replacement_record,
            'reference_capture_producer_sha256':recipe['reference_capture_producer_sha256'],
            'missing_previous_members':['native-gate/native-composite/package6-recognition/'+family+'/whole-target-trial.json'
                                        for family in ('classic','branch')],
            'correction':'Replace the absent package6 reference with two new primary captures from the identical previous frozen SDK/runtime.',
            'unchanged_comparison':'All bytes of both whole-target-trial JSON files, including every analogue sample, event, clock, and physical model revision.',
            'failed_original_analysis_preserved':True,'full_passive_reexecution_allowed':False,
            'new_build_allowed':False,'additional_model_execution_allowed':False,'scientific_result':None}
        old_runtime=json.loads((DATA/prior['attempt_relative']/'runtime.json').read_bytes())
        previous_supervisor=Path(old_runtime['windows_source_root'])/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'
        value['permitted_runtime_identity_difference']={'path':'build_flags.axon_supervisor_sha256',
            'previous_sha256':hashlib.sha256(previous_supervisor.read_bytes()).hexdigest(),
            'replacement_sha256':recipe['reference_capture_producer_sha256']}
        raw=encoded(value);assert len(raw)<=1024**2 and encoded(json.loads(raw))==raw
        path=out/'generated'/NAME;path.parent.mkdir(parents=True);path.write_bytes(raw)
        result.update(complete=True,protocol={'workspace_path':NAME,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},
                      corrected_auditor_sha256=value['corrected_auditor_sha256'],native_execution_verified=False,scientific_result=None)
    except Exception:result['failure']=traceback.format_exc()
    (out/'result.json').write_bytes(encoded(result));print(json.dumps(result,ensure_ascii=False))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
