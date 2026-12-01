"""Declare two missing historical primary captures, without executing models."""
from __future__ import annotations
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import sys
import traceback
import zipfile

SDK=Path(r'C:\Projects\nmsdk-axone-sdks\9db86b41')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
NAME='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-historical-recognition-reference-v1.json'
IDS=['NativeCandidateWindowSource6Recognition.ClassicFrozenWholePatternKeepsSourceExactSeparate',
     'NativeCandidateWindowSource6Recognition.BranchFrozenWholePatternKeepsSourceExactSeparate']


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--controller',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060'
    out=a.output.resolve();assert out.is_relative_to(CONTROL) and not out.exists();out.mkdir()
    result={'kind':'historical_recognition_reference_preparation','schema_version':1,'complete':False,
            'models_executed':False,'native_build_started':False,
            'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        ast.parse(a.controller.read_bytes());spec=importlib.util.spec_from_file_location('historical_recognition_gate',a.controller)
        gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
        marker=json.loads((DATA/'archive.root.json').read_bytes())
        assert marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017'
        prior=json.loads((SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P3-passive-transfer-v5.json').read_bytes())
        names={r['workspace_path'] for r in prior['source_records']}
        cpp='Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp';names.add(cpp)
        text=(SDK/cpp).read_text(encoding='utf-8')
        assert all('TEST(NativeCandidateWindowSource6Recognition,'+case.split('.')[1]+')' in text for case in IDS)
        pointer=json.loads((DATA/'Seals/passive-transfer-full-9db86b41-01/pointer.archive.json').read_bytes())
        manifest=json.loads((DATA/pointer['manifest_relative']).read_bytes())
        missing=['native-gate/native-composite/package6-recognition/'+family+'/whole-target-trial.json' for family in ('classic','branch')]
        assert all(name not in manifest['files'] and not (DATA/pointer['attempt_relative']/name).exists() for name in missing)
        records=[]
        for name in sorted(names):
            path=(SDK/name).resolve(strict=True);assert path.is_relative_to(SDK)
            raw=path.read_bytes().replace(b'\r\n',b'\n')
            records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
        value={'kind':'axone_historical_recognition_reference_contract','schema_version':1,
            'protocol_id':'P2-historical-recognition-reference-v1','test_target':'Test_PulseLib_StorageComponents',
            'runtime_execution_allowed':True,'expected_test_ids':IDS,'source_records':records,
            'reference_source_commit':'9db86b414e900878efb9d8de376d986e8d8aedd5',
            'reference_capture_producer_sha256':hashlib.sha256(a.controller.read_bytes()).hexdigest(),
            'previous_reference_missing_primary':True,'previous_reference_missing_members':missing,
            'previous_reference_manifest_sha256':pointer['manifest']['sha256'],
            'maximum_wall_seconds':900,'maximum_memory_bytes':2147483648,
            'purpose':'first retained primary capture of two previously unexecuted package6 controls on the exact previous SDK/runtime',
            'posthoc_protocol_correction':True,'selection_or_hyperparameter_tuning_allowed':False,
            'full_passive_series_reexecution_allowed':False,'new_build_allowed':False,'scientific_result':None}
        assert gate.declared_tests(value,'','all')==IDS
        mutations=[]
        for field,replacement in [('expected_test_ids',IDS+['foreign.test']),('reference_source_commit','0'*40),('runtime_execution_allowed',False)]:
            altered=copy.deepcopy(value);altered[field]=replacement
            try:gate.declared_tests(altered,'','all')
            except RuntimeError:mutations.append(field)
            else:raise RuntimeError('historical_reference_extra_scope_accepted')
        raw=encoded(value);assert raw==encoded(json.loads(raw)) and len(raw)<=1024**2
        target=out/'generated'/NAME;target.parent.mkdir(parents=True);target.write_bytes(raw)
        bundle=out/'historical-recognition-reference-v1.zip'
        with zipfile.ZipFile(bundle,'x',zipfile.ZIP_DEFLATED) as z:z.write(target,NAME)
        result.update(complete=True,protocol={'workspace_path':NAME,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},
            mutation_controls=mutations,source_records=len(records),expected_cases=2,
            reference_capture_producer_sha256=value['reference_capture_producer_sha256'],
            bundle={'path':str(bundle),'bytes':bundle.stat().st_size,'sha256':hashlib.sha256(bundle.read_bytes()).hexdigest()},
            native_execution_verified=False,scientific_result=None)
    except Exception:result['failure']=traceback.format_exc()
    (out/'result.json').write_bytes(encoded(result));print(json.dumps(result,ensure_ascii=False))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
