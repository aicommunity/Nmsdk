"""Read live P6 process/file metadata; never attest scientific acceptance."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import socket
import subprocess
import sys

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ROOT='d72d40bffe136ff4abfa7475309703d501ab0d88'
SDK=Path(r'C:\Projects\nmsdk-axone-sdks')/ROOT[:8]


def need(value,reason):
    if not value:raise RuntimeError(reason)


def main():
    sys.dont_write_bytecode=True
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(socket.gethostname().upper()=='AQUA3060','server15_required')
    out=a.output.resolve();need(out.is_relative_to(DATA/'Reviews') and not out.exists(),'fresh_live_observation_path')
    command="Get-CimInstance Win32_Process -Filter \"Name='Test_PulseLib_StorageComponents.exe'\" | ForEach-Object { @{process_id=$_.ProcessId;creation_utc=$_.CreationDate.ToUniversalTime().ToString('o');executable=$_.ExecutablePath} } | ConvertTo-Json -Compress"
    q=subprocess.run(['powershell.exe','-NoProfile','-Command',command],check=True,capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW)
    value=json.loads(q.stdout.decode('utf-8-sig')) if q.stdout.strip() else []
    processes=value if isinstance(value,list) else [value];owned={}
    for row in processes:
        path=Path(row['executable']);name=path.parent.name
        if path.parent.parent==DATA/'Runtime' and name.startswith('p6-alme-'+ROOT[:8]+'-'):
            owned[name.removeprefix('p6-')]=row
    cases=[]
    for index in range(20,30):
        name=f'alme-{ROOT[:8]}-{index:03d}-01';folder=DATA/'NativeChecks'/name
        files=sorted(p.relative_to(folder).as_posix() for p in (folder/'native-gate/native').rglob('*') if p.is_file())
        csv=[n for n in files if '.csv' in Path(n).name]
        identity=[n for n in files if Path(n).name.startswith('imported-identity.')]
        cases.append(dict(attempt=name,live_native_process=owned.get(name),imported_identity_files=identity,
            observed_csv_files=len(csv),first_csv_files=csv[:3],terminal_record_exists=(folder/'result.json').is_file()))
    cpp=SDK/'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
    result=dict(kind='axone_p6_live_file_observation',schema_version=1,
        observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),execution_root_commit=ROOT,
        scope='live_process_and_filename_metadata_only_not_scientific_acceptance',
        observer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        fixture_sha256=hashlib.sha256(cpp.read_bytes()).hexdigest(),live_native_processes=len(owned),cases=cases,
        independent_reader_completed=False,standard_analysis_seal_created=False,
        models_executed_by_observer=False,classification_evaluated=False,scientific_verdict=None)
    raw=(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<1024**2,'live_metadata_bound')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as f:f.write(raw)
    print(json.dumps(dict(live_native_processes=len(owned),cases_with_identity=sum(bool(c['imported_identity_files']) for c in cases),
        cases_with_csv=sum(c['observed_csv_files']>0 for c in cases),scientific_acceptance_attested=False)))


if __name__=='__main__':main()
