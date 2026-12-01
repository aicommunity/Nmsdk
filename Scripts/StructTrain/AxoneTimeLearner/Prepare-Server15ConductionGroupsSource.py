"""Qualify P1 groups and independently re-read 90 existing traces on .15."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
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
BRANCH='work/axone_timelearner/85-conduction-native-groups'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'

def need(v,r):
    if not v:raise RuntimeError(r)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
def git(repo,*args,payload=None):
    q=subprocess.run([GIT,'-C',str(repo),*args],capture_output=True,input=payload)
    need(q.returncode==0,q.stderr.decode(errors='replace')[-3000:]);return q.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'server15_exact_source_required')
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_OPTIONAL_LOCKS='0')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'fresh_conduction_runtime_source_namespace');out.mkdir()
    result=dict(kind='axone_conduction_native_groups_source_preparation',schema_version=1,analysis_complete=False,
        root_commit=a.root_commit,producer_sha256=digest(Path(__file__).read_bytes()),models_executed=False,
        native_build_started=False,actual_metadata_admission_executed=False,actual_ten_worker_control_executed=False,
        scientific_matrix_complete=False)
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+BRANCH)
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        for m in modules:git(ROOT/m,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        def locate(name):
            for m,head in modules.items():
                if name.startswith(m+'/'):return ROOT/m,head,name[len(m)+1:]
            return ROOT,a.root_commit,name
        source=out/'source';source.mkdir()
        name=SCRIPTS+'conduction_operating_envelope.py';raw=git(ROOT,'show',a.root_commit+':'+name)
        path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        e=module('conduction_runtime_source_generator',path)
        names=set(e.OWN)|{e.source_name(s) for s in e.SPANS}
        names.update(n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,
            'Scripts/StructTrain/AxoneTimeLearner','Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py'))
        groups={};parsed=0
        for name in sorted(names):
            repo,head,relative=locate(name);groups.setdefault((repo,head),[]).append((name,relative))
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in rows).encode());offset=0
            for name,relative in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split()
                need(len(header)==3 and header[1]==b'blob','conduction_runtime_missing_source:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','conduction_runtime_truncated_blob')
                if name.endswith('.py'):ast.parse(payload,filename=name);parsed+=1
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
            need(offset==len(raw),'conduction_runtime_trailing_blobs')
        before={p.relative_to(source).as_posix():digest(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        first=e.generate(source,out/'generated');second=e.generate(source,out/'replay')
        need(first==second and len(first)==471,'conduction_runtime_source_replay')
        # Metadata tests create tiny temporary claim registries; keep them on E:.
        scratch=DATA/'Temporary'/('conduction-runtime-source-'+a.root_commit[:8]+'-01');scratch.mkdir(parents=True)
        env=dict(os.environ,AXONE_CONDUCTION_SOURCE_ROOT=str(source),AXONE_MAIN_PHASE_SOURCE_ROOT=str(source),
            TEMP=str(scratch),TMP=str(scratch))
        checks=[]
        for name,count in (('test_conduction_operating_envelope.py',16),('test_conduction_runtime.py',23),('test_main_group_admission.py',26),('test_conduction_native_groups.py',21)):
            q=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/name)],capture_output=True,env=env,timeout=120)
            (out/(name+'.stdout.log')).write_bytes(q.stdout);(out/(name+'.stderr.log')).write_bytes(q.stderr)
            need(q.returncode==0 and ('Ran '+str(count)+' tests').encode() in q.stderr and b'skipped=' not in q.stderr,
                'conduction_runtime_tests_failed:'+name+':'+q.stderr.decode(errors='replace')[-4000:])
            checks.append(dict(file=name,tests=count,passed=True))
        sys.path.insert(0,str(source))
        from Scripts.StructTrain.AxoneTimeLearner import conduction_runtime as r
        seal=module('conduction_source_archive',source/SCRIPTS/'Seal-Server15Attempt.py')
        unrelated=DATA/'Seals/common-conditions-full-89d084b1-01/pointer.archive.json'
        try:r.admission(source,a.root_commit,DATA,unrelated,seal)
        except RuntimeError as error:need(str(error)=='conduction_runtime_five_actual_metadata_checks_required','conduction_runtime_wrong_refusal')
        else:raise RuntimeError('conduction_runtime_unrelated_native_admitted')
        checks.append(dict(id='real_unrelated_native_archive_refused_as_P1_metadata_admission',passed=True))
        recipe=json.loads(first[e.PROTOCOL]);admission=json.loads(first[e.ADMISSION])
        gate=module('conduction_runtime_source_gate',source/SCRIPTS/'Run-Server15NativeGate.py')
        need(recipe['runtime_execution_allowed'] is False,'conduction_runtime_source_must_be_nonexecutable')
        try:gate.require_executable_recipe(recipe)
        except RuntimeError as error:need(str(error)=='source_declaration_is_not_executable','conduction_runtime_wrong_source_refusal')
        else:raise RuntimeError('conduction_runtime_source_protocol_authorized_execution')
        checks.append(dict(id='unbound_source_protocol_cannot_execute',passed=True))
        # Genuine historical traces exercise the new independent matching and
        # per-node reader. They are not new executions of the 468-case matrix.
        from Scripts.StructTrain.AxoneTimeLearner import conduction_envelope_audit as audit
        reader=module('conduction_new_envelope_reader',source/SCRIPTS/'Analyze-Server15ConductionEnvelope.py')
        helper=module('conduction_csv_helper',source/SCRIPTS/'Analyze-Server15Conduction.py')
        events=module('conduction_events_helper',source/SCRIPTS/'Analyze-Server15Factory.py')
        physics=module('conduction_node_physics_helper',source/SCRIPTS/'Analyze-Server15RecoveryFollowup.py')
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        profile_input=json.loads((source/(e.BASE+'P1/recovery-alternative-profile-v1.json')).read_bytes())
        reference,_=reader.reference(DATA,seal,profile_input,canonical_model_sha256)
        legacy=[]
        for identity,count in (('recovery-alternative-full-18c3e23b-01',12),('recovery-confirmation-full-40f8a44b-01',60),
                               ('recovery-convergence-full-d0a0509a-01',18)):
            path=DATA/'Seals'/identity/'pointer.archive.json';ptr=r.h.verified_pointer(DATA,path,seal,True)
            gate_dir=r.h.member(DATA,ptr['attempt_relative']);recipe0=r.h.read(gate_dir/'source-protocol.json')
            need(len(recipe0['cases'])==count,'conduction_legacy_complete_inventory')
            rows=[]
            for case in recipe0['cases']:
                folder=gate_dir/'native-gate/native/AxoneBurstDiagnostic';mp=folder/(case['id']+'.json')
                row=audit.diagnostic(case,r.h.read(mp),mp.with_suffix('.csv'),helper,events,canonical_model_sha256,
                    profile_input['selected_profile'],reference,physics.node_physics)
                rows.append(dict(id=row['id'],capture_valid=row['capture_valid'],
                    complete_conduction=row['association']['complete_one_to_one'],ambiguous=row['association']['ambiguous']))
            r.h.verified_pointer(DATA,path,seal,True)
            legacy.append(dict(native_id=identity,native_manifest_sha256=ptr['manifest']['sha256'],conditions=count,
                valid_captures=sum(v['capture_valid'] for v in rows),complete_conduction=sum(v['complete_conduction'] for v in rows),rows=rows))
        (out/'legacy-reader-regression.json').write_text(json.dumps(dict(model_executed=False,conditions=90,gates=legacy),indent=2)+'\n')
        checks.append(dict(id='independent_CSV_association_and_node_physics_of_90_real_prior_captures',passed=True,conditions=90))
        need(len(gate.declared_tests(recipe,'','all'))==468 and len(gate.declared_tests(admission,'','all'))==5,
            'conduction_runtime_native_inventory')
        after={p.relative_to(source).as_posix():digest(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        need(before==after,'conduction_runtime_source_mutated')
        records=[e.source_record(source,n) for n in sorted(names)]+[e.source_record(out/'generated',n) for n in sorted(first)]
        declaration=dict(kind='axone_conduction_runtime_source_declaration',schema_version=1,runtime_execution_allowed=False,
            conditions=468,source_records=records,models_executed=False,actual_metadata_and_ten_control_still_required=True,
            full_matrix_controller_and_actual_current_profile_qualification_still_required=True)
        raw=e.encoded(declaration);need(len(raw)<=1024**2,'conduction_runtime_declaration_limit')
        (out/'P1-operating-envelope-source-v1.json').write_bytes(raw)
        result.update(analysis_complete=True,module_commits=modules,source_files=len(before),parsed_python=parsed,
            unit_tests=sum(c.get('tests',0) for c in checks),source_checks=2,legacy_trace_conditions=90,checks=checks,conditions=468,
            generated_files=471,exact_replay=True,source_declaration=dict(bytes=len(raw),sha256=digest(raw)))
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','unit_tests','source_checks','generated_files','error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
