"""Qualify mixed P4 provenance and publish fresh admission/control recipes on .15.

No C++ build or neuron model is started. Tests read the accepted ten-case
archive and use metadata fixtures for the fifty still missing canonical cases.
"""
import argparse
import ast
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
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SELF=SCRIPTS+'Prepare-Server15P4Continuation.py'
BRANCH='work/axone_timelearner/179-p4-mixed-provenance'
ADMISSION=BASE+'protocols/P4-main-axone-admission-v7.json'
PARITY=BASE+'protocols/P5-local-m4-observer-control-v3.json'


def need(v,reason):
    if not v:raise RuntimeError(reason)


def sha(b):return hashlib.sha256(b).hexdigest()


def encoded(v):return (json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def git(repo,*args,payload=None):
    q=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
        input=payload,capture_output=True,timeout=180)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-3000:]);return q.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve()
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit) and
        out.parent==CONTROL and not out.exists(),'fresh_server15_continuation_source')
    out.mkdir();result=dict(kind='axone_p4_continuation_source_preparation',schema_version=1,
        root_commit=a.root_commit,analysis_complete=False,models_executed=False,new_training=False,
        cpp_compiled=False,producer_sha256=sha(Path(__file__).read_bytes()))
    try:
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        pins={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        def locate(name):
            for m,head in pins.items():
                if name.startswith(m+'/'):return ROOT/m,head,name[len(m)+1:]
            return ROOT,a.root_commit,name
        def blob(name):
            repo,head,member=locate(name);return git(repo,'show',head+':'+member)
        admission=json.loads(blob(BASE+'protocols/P4-main-axone-admission-v6.json'))
        parity=json.loads(blob(PARITY))
        names={r['workspace_path'] for v in (admission,parity) for r in v['source_records']}
        names.update([SELF,SCRIPTS+'Build-Server15P4Continuation.ps1',
            SCRIPTS+'main_recovered_training.py',SCRIPTS+'test_main_recovered_training.py',
            'Docs/StructTrain/AxoneTimeLearner/P4ContinuationProtocol.ru.md'])
        names.update(n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,
            'Scripts/StructTrain/AxoneTimeLearner','Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        names.update(git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Tests/Integration/Support').decode().splitlines())
        bin_paths=git(ROOT/'Bin','ls-tree','-r','--name-only',pins['Bin'],BASE[4:]+'P4',BASE[4:]+'P6/main-inputs-v1').decode().splitlines()
        names.update('Bin/'+n for n in bin_paths if n.endswith('.json'))
        names.discard(PARITY);names.discard(ADMISSION)
        source=out/'source';source.mkdir();groups={}
        for n in sorted(names):
            repo,head,member=locate(n);groups.setdefault((repo,head),[]).append((n,member))
        for (repo,head),rows in groups.items():
            for start in range(0,len(rows),256):
                selected=rows[start:start+256]
                raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+m+'\n' for _,m in selected).encode());offset=0
                for name,member in selected:
                    end=raw.index(b'\n',offset);header=raw[offset:end].split()
                    need(len(header)==3 and header[1]==b'blob','continuation_missing_blob:'+name)
                    size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                    need(len(payload)==size and raw[offset-1:offset]==b'\n','continuation_truncated_blob')
                    if name.endswith('.py'):ast.parse(payload,filename=name)
                    path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                need(offset==len(raw),'continuation_extra_blob_bytes')
        need((source/SELF).read_bytes()==Path(__file__).read_bytes(),'registered_continuation_preparer')
        before={n:sha((source/n).read_bytes()) for n in sorted(names)}
        scratch=out/'test-fixtures';scratch.mkdir()
        env=dict(os.environ,AXONE_MAIN_PHASE_SOURCE_ROOT=str(source),AXONE_MAIN_EXECUTION_TEST_ROOT=str(scratch),
            AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT=str(scratch))
        checks=[]
        for name in ('test_main_recovered_training.py','test_main_phase_dispatch.py','test_main_native_group.py','test_main_group_admission.py'):
            q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/name)],env=env,capture_output=True,timeout=300)
            (out/(name+'.stdout.log')).write_bytes(q.stdout);(out/(name+'.stderr.log')).write_bytes(q.stderr)
            log=q.stderr.replace(b'\r\n',b'\n');count=re.search(rb'Ran (\d+) tests?',log)
            need(q.returncode==0 and count and int(count[1])>0 and b'\nOK\n' in log and b'skipped=' not in log,
                'continuation_tests_failed:'+name+':'+q.stderr.decode(errors='replace')[-4000:])
            checks.append(dict(file=name,tests=int(count[1]),passed=True))
        need(before=={n:sha((source/n).read_bytes()) for n in sorted(names)},'continuation_source_changed')
        # Keep the actual known test IDs and quotas. Only bind exact new source.
        records=[]
        for n in sorted(names):
            raw=(source/n).read_bytes().replace(b'\r\n',b'\n')
            records.append(dict(workspace_path=n,canonical_lf_bytes=len(raw),canonical_lf_sha256=sha(raw)))
        admission.update(protocol_id='P4-main-axone-admission-v7',previous_protocol_id='P4-main-axone-admission-v6',
            preparation_source_commit=a.root_commit,source_records=records)
        parity.update(source_records=records,preparation_source_commit=a.root_commit,
            revision='Fresh one/ten-process parity for the mixed-provenance P4 continuation; no primary Train repeated.')
        generated=[]
        for name,value in ((ADMISSION,admission),(PARITY,parity)):
            raw=encoded(value);need(len(raw)<=1024**2,'continuation_protocol_file_limit')
            path=out/'generated'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            generated.append(dict(workspace_path=name,bytes=len(raw),sha256=sha(raw)))
        result.update(analysis_complete=True,module_commits=pins,source_files=len(names),checks=checks,
            unit_tests=sum(c['tests'] for c in checks),recovered_cases_verified=10,new_train_conditions=250,
            generated_protocols=generated,actual_nine_cpp_checks_pending=True,actual_one_ten_process_parity_pending=True)
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_bytes(encoded(result))
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','unit_tests','source_files','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
