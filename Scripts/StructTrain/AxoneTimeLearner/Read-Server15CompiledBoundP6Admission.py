"""Read retained 0af CPP25 evidence; never launch or repeat a model."""
import argparse
import hashlib
import json
import socket
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    assert socket.gethostname().upper() == 'AQUA3060'
    ctl = Path(r'C:\Projects\nmsdk-axone-control')
    data = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
    assert a.output.resolve().is_relative_to(ctl) and not a.output.exists()
    paths = {
        'controller': ctl/'compiled-bound-p6-211-01/controller/result.json',
        'native': data/'NativeChecks/main-evaluation-admission-full-0af2f8e0-01/result.json',
        'xml': data/'NativeChecks/main-evaluation-admission-full-0af2f8e0-01/native-gate/native.xml',
        'pointer': data/'Seals/main-evaluation-admission-full-0af2f8e0-01/pointer.archive.json',
        'cpp_job': data/'Reviews/compiled-bound-p6-211-cpp25-01/result.json',
        'original_failed_owner': ctl/'bound-main-p6-209-run-03/result.json',
    }
    raw = {k: v.read_bytes() for k, v in paths.items()}
    c, n, j, old = (json.loads(raw[k]) for k in ('controller', 'native', 'cpp_job', 'original_failed_owner'))
    assert c['root_commit'] == '0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
    assert c['compiled_artifact_admission']['compiled_files_admitted']
    assert not c['compiled_artifact_admission']['original_failure_promoted']
    assert not c['build_repeated'] and not c['training_repeated']
    assert old['finished'] and not old['complete']
    assert n['complete'] and n['native_checks_passed'] and n['expected_cases'] == 25
    assert n['gate']['inventory']['observed'] == 25 and not n['gate']['inventory']['failed_test_ids']
    cases = ET.fromstring(raw['xml']).findall('.//testcase')
    assert len(cases) == 25 and all(x.find('failure') is None and x.find('skipped') is None for x in cases)
    assert j['execution'] == 'completed' and j['validity'] == 'valid' and j['returncode'] == 0
    assert j['all_processes_closed'] and not j['descendants_terminated']
    assert c['admission_manifest_sha256'] == 'f515837c863f4354d0235a800eec6b5571f7bf4c5c5f564658bdac103e5656fc'
    # This is an observation of live dispatch, not a completion certificate.
    command = "$ProgressPreference='SilentlyContinue'; $p=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -eq 'Test_PulseLib_StorageComponents.exe' -and $_.CommandLine -like '*0af2f8e0*'} | Select-Object ProcessId,ParentProcessId,CreationDate); ConvertTo-Json -InputObject $p -Compress"
    processes = json.loads(subprocess.check_output(['powershell.exe', '-NoProfile', '-Command', command], creationflags=0x08000000))
    result = dict(kind='axone_compiled_bound_p6_cpp25_retained_readback', schema_version=1,
        observed_utc=datetime.now(timezone.utc).isoformat(), root_commit=c['root_commit'],
        admission_complete=True, cpp_cases_passed=25, original_failed_owner_preserved=True,
        build_repeated=False, training_repeated=False, models_launched_by_reader=False,
        admission_manifest_sha256=c['admission_manifest_sha256'],
        source_readback=c['admission_readback'], controller_phase_observed=c['phase'],
        main_p6_complete=False, running_native_processes_observed=processes,
        evidence={k: dict(path=str(paths[k]), bytes=len(v), sha256=hashlib.sha256(v).hexdigest()) for k,v in raw.items()})
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('admission_complete','cpp_cases_passed','main_p6_complete')}))


if __name__ == '__main__':
    main()
