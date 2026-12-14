"""Qualify the complete P7 waveform reader without executing a neuron model."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/101-robustness-independent-reader'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-window-reader-source-v1.json'


def need(value,reason):
    if not value:raise ValueError(reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2500:]);return p.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'P7_reader_server15_required')
    out=a.output.resolve();need(out.parent==CONTROL and re.fullmatch('[a-z0-9-]+',out.name) and not out.exists(),'P7_reader_fresh_namespace')
    marker=json.loads((DATA/'archive.root.json').read_bytes())
    need(marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017' and
        shutil.disk_usage(DATA).free>64*1024**3,'P7_reader_archive_or_reserve')
    out.mkdir();jobs=[];phases=[]
    result={'kind':'axone_robustness_window_reader_source_qualification','schema_version':1,'analysis_complete':False,
        'root_commit':a.root_commit,'branch':BRANCH,'native_build_started':False,'models_executed':False,
        'actual_P7_windows_executed':0,'actual_parent_bindings_created':0,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        source=out/'source';names={SCRIPTS+n for n in ('robustness_window_reader.py','test_robustness_window_reader.py',
            'robustness_reader_probe_worker.py','Prepare-Server15RobustnessWindowReader.py','robustness_execution_plan.py',
            'framed_artifacts.py','framed_artifact_probe_worker.py','windows_owned_worker.py','Seal-Server15Attempt.py',
            'Analyze-Server15CanonicalStudy.py','Analyze-Server15LongStreamReadout.py')}
        names.update(n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        names.add(PROTOCOL);records=[]
        for repo,head,selected in ((ROOT,a.root_commit,sorted(n for n in names if not n.startswith('Bin/'))),
                                   (ROOT/'Bin',modules['Bin'],[PROTOCOL])):
            request=''.join(head+':'+(n[4:] if repo!=ROOT else n)+'\n' for n in selected).encode()
            raw=git(repo,'cat-file','--batch',payload=request);offset=0
            for name in selected:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','P7_reader_source_blob:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','P7_reader_source_truncated')
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name)
                records.append({'workspace_path':name,'repository_commit':head,'bytes':size,'sha256':sha(payload)})
            need(offset==len(raw),'P7_reader_source_trailing')
        need((source/SCRIPTS/'Prepare-Server15RobustnessWindowReader.py').read_bytes()==Path(__file__).read_bytes(),'P7_reader_unpublished_producer')
        protocol=json.loads((source/PROTOCOL).read_bytes())
        need(protocol['kind']=='axone_robustness_window_reader_source_protocol' and protocol['schema_version']==1 and
            protocol['service_profile']=={'memory_bytes':512*1024**2,'maximum_processes':8,'maximum_wall_seconds':180},'P7_reader_protocol_profile')
        before={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        (out/'source-files.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
        sys.path.insert(0,str(source));owned=load('P7_reader_owned_worker',source/SCRIPTS/'windows_owned_worker.py')
        artifacts=DATA/'Reviews'/out.name;need(not artifacts.exists(),'P7_reader_fresh_artifact_namespace');artifacts.mkdir(parents=True)
        for action in ('tests','legacy'):
            with owned.OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'robustness_reader_probe_worker.py',
                arguments=['--action',action,'--source-root',str(source),'--artifact-root',str(artifacts)],output=out/(action+'-job'),
                memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=180) as job:
                closed=job.wait()
            jobs.append(closed);phase_path=out/(action+'-job/phase-result.json')
            if phase_path.exists():phases.append(json.loads(phase_path.read_bytes()))
            need(closed['all_processes_closed'] is True and closed['execution']=='completed' and closed['validity']=='valid' and
                closed['returncode']==0 and phase_path.exists() and phases[-1]['complete'] is True,'P7_reader_service_phase_failed:'+action)
        need(before=={p.relative_to(source).as_posix():sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()},'P7_reader_source_changed')
        result.update(analysis_complete=True,module_commits=modules,unit_tests_passed=phases[0]['tests_run'],
            historical_regression=phases[1]['historical_regression'],source_configs=1,protocol_sha256=sha((source/PROTOCOL).read_bytes()),
            native_process_and_parent_admission_by_this_component=False,artifacts_directory=str(artifacts))
    except Exception:result['error']=traceback.format_exc()
    result.update(service_jobs=jobs,service_phases=phases)
    (out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','unit_tests_passed','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
