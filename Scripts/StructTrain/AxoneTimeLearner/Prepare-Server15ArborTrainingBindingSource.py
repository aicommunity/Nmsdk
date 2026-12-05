"""Qualify existing-arbor training-controller declarations; no C++ or models."""
import argparse
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value,reason):
    if not value:raise ValueError('arbor_training_source_'+reason)


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
        input=payload,capture_output=True,timeout=120)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2000:]);return p.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def snapshot(root):return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit),'server_and_exact_root')
    out=a.output.resolve();need(out.parent==CONTROL and not out.exists(),'fresh_control_output');out.mkdir()
    result=dict(kind='axone_trained_arbor_runtime_source_preparation',schema_version=1,analysis_complete=False,
        root_commit=a.root_commit,models_executed=False,cpp_compiled=False,native_tests_executed=False,
        actual_native_cases_completed=0,actual_training_performed=False,scientific_matrix_complete=False)
    try:
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ['Bin','Libraries/Nmsdk-PulseLib','Rdk']}
        source=out/'source';source.mkdir();records={}
        def copy(names):
            groups={}
            for name in sorted(set(names)-set(records)):
                need('..' not in name.split('/') and not name.startswith('/') and '\\' not in name and ':' not in name,'relative_member')
                m=next((m for m in modules if name.startswith(m+'/')),'');groups.setdefault(m,[]).append(name)
            for m,rows in groups.items():
                head=modules[m] if m else a.root_commit
                raw=git(ROOT/m,'cat-file','--batch',payload=''.join(head+':'+(n[len(m)+1:] if m else n)+'\n' for n in rows).encode());offset=0
                for name in rows:
                    end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','actual_blob')
                    size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                    path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                    if name.endswith('.py'):ast.parse(payload,filename=name)
                    records[name]=dict(workspace_path=name,commit=head,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
                need(offset==len(raw),'complete_batch')
        copy([SCRIPTS+'generate_arbor_training_binding_contract.py',SCRIPTS+'generate_arbor_readout_contract.py',SCRIPTS+Path(__file__).name])
        gen=load('arbor_training_generator',source/SCRIPTS/'generate_arbor_training_binding_contract.py');copy(gen.CODE)
        need((source/SCRIPTS/Path(__file__).name).read_bytes()==Path(__file__).read_bytes(),'published_producer')
        before=snapshot(source);first=gen.generate(source,out/'generated');second=gen.generate(source,out/'replay')
        need(first==second,'repeatable_contract_bytes');value=json.loads(first)
        gate=load('arbor_training_gate',source/SCRIPTS/'Run-Server15NativeGate.py')
        need(gate.declared_tests(value,'','all')==gen.inventory(source),'fourteen_actual_gate_cases')
        negatives=[]
        for label,change in [('missing_fixture',lambda v:v['expected_test_ids'].pop()),
                ('duplicate_fixture',lambda v:v['expected_test_ids'].__setitem__(1,v['expected_test_ids'][0])),
                ('reordered_fixtures',lambda v:v['expected_test_ids'].reverse()),
                ('shortened_scales',lambda v:v.update(receiver_counts=[1,2])),
                ('wall_limit',lambda v:v.update(maximum_wall_seconds=7201)),
                ('source_digest',lambda v:v['source_records'][0].update(canonical_lf_sha256='0'*64))]:
            changed=deepcopy(value);change(changed)
            try:gen.validate(changed,source)
            except ValueError:negatives.append(label)
            else:raise ValueError('arbor_training_source_mutation_accepted:'+label)
        need(snapshot(source)==before,'immutable_source_export')
        result.update(analysis_complete=True,module_commits=modules,source_records=list(records.values()),source_files=len(records),
            python_AST_files=sum(n.endswith('.py') for n in records),native_fixtures_declared=14,semantic_mutations_rejected=negatives,
            contract=dict(workspace_path=gen.OUTPUT,bytes=len(first),sha256=hashlib.sha256(first).hexdigest()),
            production_status='Uncompiled child branch; declarations do not establish C++ correctness or Native execution.')
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ['analysis_complete','source_files','native_fixtures_declared','error']}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
