"""Compile and run the shared archive policy and P4/P6 metadata builders on .15, without neurons."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/176-main-training-lineage-repair'
HEADER='Tests/Integration/Support/AxoneEvaluationLineage.h'
PROBE='Tests/Integration/Support/AxoneTrainingLineageProbe.cpp'
SELF='Scripts/StructTrain/AxoneTimeLearner/Prepare-Server15TrainingLineageProbe.py'
FILES=[HEADER,'Tests/Integration/Support/AxoneTrainingLineage.h',PROBE,SELF,'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
       'Tests/Integration/Support/AxoneMainEvaluation.inc','Docs/StructTrain/AxoneTimeLearner/EvaluationArchiveLineageRecoveryProtocol.ru.md']
PULSE='Libraries/Nmsdk-PulseLib/'
FILES += [PULSE+'Core/TimeLearner/AxoneArchiveLineage.h',PULSE+'Core/TimeLearner/ModelArchive.cpp']
FILES += [PULSE+'Core/TimeLearner/AxoneThresholdCalibration.h',PULSE+'Core/TimeLearner/AxoneThresholdCalibration.cpp',
          'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp',
          'Tests/Integration/Support/ConsoleLikeInit.h','Tests/Integration/Libraries/CMakeLists.txt',
          'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py']


def need(value,reason):
    if not value:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*args,repo=ROOT):
    q=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True,timeout=120)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-2500:]);return q.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060'and re.fullmatch('[0-9a-f]{40}',a.root_commit),'json_probe_server_source')
    out=a.output.resolve();need(out.parent==CONTROL and not out.exists()and re.fullmatch('[a-z0-9-]+',out.name),'json_probe_fresh_control_scope')
    marker=json.loads((DATA/'archive.root.json').read_bytes())
    need(marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154'and marker['authoritative_root']==str(DATA),'json_probe_archive_identity')
    volume=subprocess.run(['powershell.exe','-NoProfile','-Command',
        "$v=Get-CimInstance Win32_LogicalDisk -Filter \"DeviceID='E:'\";if($v.FileSystem -ne 'NTFS' -or $v.VolumeSerialNumber -ne 'CC129017'){exit 1}"],capture_output=True,timeout=30)
    need(volume.returncode==0,'json_probe_volume_identity');out.mkdir()
    v=dict(kind='axone_archive_lineage_qt_probe',schema_version=1,analysis_complete=False,root_commit=a.root_commit,
        models_executed=False,neuron_models_created=0,cpp_sdk_compiled=False,standalone_cpp_compiled=False,
        scientific_verdict=None,native_job_closure_attested=False,producer_sha256=sha(Path(__file__).read_bytes()))
    try:
        git('fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git('merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        pulse_commit=git('ls-tree',a.root_commit,PULSE[:-1]).decode().split()[2]
        git('fetch','--quiet','--no-recurse-submodules','origin',BRANCH,repo=ROOT/PULSE)
        source=out/'source';source.mkdir();records=[]
        for name in FILES:
            raw=git('show',pulse_commit+':'+name[len(PULSE):],repo=ROOT/PULSE) if name.startswith(PULSE) else git('show',a.root_commit+':'+name)
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            records.append(dict(workspace_path=name,bytes=len(raw),sha256=sha(raw)))
        need(b'InvalidAxoneArchiveLineageField(lineage)' in (source/(PULSE+'Core/TimeLearner/ModelArchive.cpp')).read_bytes(),
             'production_archive_does_not_use_tested_policy')
        need((source/SELF).read_bytes()==Path(__file__).read_bytes(),'json_probe_unregistered_preparer')
        artifacts=DATA/'Reviews'/out.name;need(not artifacts.exists(),'json_probe_fresh_artifacts');artifacts.mkdir()
        vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat')
        qt=Path(r'C:\Qt\5.15.2\msvc2019_64');exe=artifacts/'lineage_probe.exe';obj=artifacts/'lineage_probe.obj'
        command='call "'+str(vcvars)+'" > "'+str(artifacts/'compiler-environment.log')+'" 2>&1 && '
        command+='where cl.exe > "'+str(artifacts/'compiler-path.txt')+'" && cl.exe /nologo /std:c++20 /EHsc /O2 /MD /DNDEBUG /DQT_CORE_LIB /DQT_NO_DEBUG '
        command+='/I"'+str(qt/'include')+'" /I"'+str(qt/'include/QtCore')+'" "'+str(source/PROBE)+'" '
        command+='/Fo"'+str(obj)+'" /Fe"'+str(exe)+'" /link /LIBPATH:"'+str(qt/'lib')+'" Qt5Core.lib'
        (artifacts/'compile-command.txt').write_text(command+'\n',encoding='utf-8')
        # A batch file preserves CMD quoting of the VS path with spaces. Python's
        # argv-to-command-line escaping is not CMD's nested quote grammar.
        command_file=artifacts/'compile.cmd'
        command_file.write_text('@echo off\n'+command+'\nexit /b %errorlevel%\n',encoding='utf-8',newline='\r\n')
        with (artifacts/'compile.stdout.log').open('xb')as stdout,(artifacts/'compile.stderr.log').open('xb')as stderr:
            q=subprocess.run(['cmd.exe','/d','/c',str(command_file)],stdout=stdout,stderr=stderr,cwd=artifacts,timeout=180)
        v['compiler_returncode']=q.returncode;need(q.returncode==0,'json_probe_compilation_failed')
        v['standalone_cpp_compiled']=True
        env=dict(os.environ,PATH=str(qt/'bin')+';'+os.environ.get('PATH',''))
        q=subprocess.run([str(exe)],capture_output=True,env=env,cwd=artifacts,timeout=30)
        (artifacts/'probe.stdout.log').write_bytes(q.stdout);(artifacts/'probe.stderr.log').write_bytes(q.stderr)
        v['probe_returncode']=q.returncode
        need(q.returncode==0 and q.stdout.strip()==b'checks=31; neuron_models=0','json_probe_runtime_failed')
        compiler=Path((artifacts/'compiler-path.txt').read_text(encoding='utf-8-sig').splitlines()[0])
        dependencies=[vcvars,compiler,qt/'include/QtCore/qjsonobject.h',qt/'include/QtCore/qjsonvalue.h',qt/'lib/Qt5Core.lib',qt/'bin/Qt5Core.dll']
        v.update(analysis_complete=True,checks_passed=31,pulse_commit=pulse_commit,source_records=records,artifacts_directory=str(artifacts),
            dependencies=[dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))for p in dependencies],
            executable=dict(path=str(exe),bytes=exe.stat().st_size,sha256=sha(exe.read_bytes())),
            process_closure='subprocess_returned; no bound Native Job capture')
        recipe=dict(kind='axone_archive_lineage_journal_contract',schema_version=1,
            protocol_id='P6-archive-lineage-journal-admission-v1',test_target='Test_PulseLib_StorageComponents',
            runtime_execution_allowed=True,model_calculate_called_by_tests=True,
            expected_test_ids=['AxoneCalibrationCheck.ExternalJournalPreservesEveryTraceDecisionAndArchiveLineage',
                               'AxoneCalibrationCheck.SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation'],
            source_records=[dict(workspace_path=r['workspace_path'],canonical_lf_bytes=len(raw),canonical_lf_sha256=sha(raw))
                for r in records for raw in [(source/r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')]],
            maximum_wall_seconds=900,maximum_memory_bytes=1073741824,maximum_expected_primary_bytes=134217728,
            scope='engineering_equivalence_and_strict_lineage_not_M4_scientific_evaluation',scientific_verdict=None)
        protocol=out/'generated/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-archive-lineage-journal-admission-v1.json'
        protocol.parent.mkdir(parents=True,exist_ok=True);protocol.write_text(json.dumps(recipe,indent=2)+'\n',encoding='utf-8',newline='\n')
        v['generated_protocol']=dict(path=protocol.relative_to(out).as_posix(),bytes=protocol.stat().st_size,sha256=sha(protocol.read_bytes()))
    except Exception:v['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v.get(k)for k in ('analysis_complete','checks_passed','compiler_returncode','probe_returncode','error')}))
    return 0 if v['analysis_complete']else 1


if __name__=='__main__':raise SystemExit(main())
