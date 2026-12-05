"""Export exact Git inputs and qualify sequence declarations; no models."""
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
    if not value:raise ValueError('arbor_sequence_source_'+reason)


def git(repo,*args,payload=None):
    result=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
        input=payload,capture_output=True,timeout=120)
    need(result.returncode==0,result.stderr.decode(errors='replace')[-2000:]);return result.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def snapshot(root):return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in root.rglob('*')if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060'and len(a.root_commit)==40 and all(c in '0123456789abcdef'for c in a.root_commit),'server_and_exact_source')
    out=a.output.resolve();need(out.parent==CONTROL and not out.exists(),'fresh_control_output');out.mkdir()
    result=dict(kind='axone_arbor_local_sequence_source_preparation',schema_version=1,root_commit=a.root_commit,
        analysis_complete=False,models_executed=False,cpp_compiled=False,native_tests_executed=False,
        scientific_matrix_complete=False,local_sequential_implemented=True,interleaving_implemented=False,shared_plasticity_implemented=False)
    try:
        modules={m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2]for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        source=out/'source';source.mkdir();records={}
        def copy(names):
            groups={}
            for name in sorted(set(names)-set(records)):
                need('..'not in name.split('/')and not name.startswith('/')and '\\'not in name and ':'not in name,'relative_member')
                module=next((m for m in modules if name.startswith(m+'/')),'');groups.setdefault(module,[]).append(name)
            for module,names in groups.items():
                head=modules[module]if module else a.root_commit
                raw=git(ROOT/module,'cat-file','--batch',payload=''.join(head+':'+(name[len(module)+1:]if module else name)+'\n'for name in names).encode());offset=0
                for name in names:
                    end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','actual_blob:'+name)
                    size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                    target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
                    if name.endswith('.py'):ast.parse(payload,filename=name)
                    records[name]=dict(workspace_path=name,commit=head,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
                need(offset==len(raw),'complete_batch')
        bootstrap=['generate_arbor_local_sequence_contract.py','generate_arbor_local_retention_contract.py','generate_arbor_managed_sequence_contract.py','generate_arbor_training_binding_contract.py',
            'generate_arbor_readout_contract.py',Path(__file__).name]
        copy([SCRIPTS+name for name in bootstrap]);gen=load('arbor_sequence_source_generator',source/SCRIPTS/bootstrap[0]);copy(gen.CODE);copy([r['workspace_path']for r in json.loads((source/gen.LOCAL).read_bytes())['source_records']])
        need((source/SCRIPTS/Path(__file__).name).read_bytes()==Path(__file__).read_bytes(),'published_producer')
        before=snapshot(source);one=gen.generate(source,out/'generated');two=gen.generate(source,out/'replay')
        need(one==two and len(one)==2,'two_repeatable_declarations')
        gate=load('arbor_sequence_source_gate',source/SCRIPTS/'Run-Server15NativeGate.py');negatives=[]
        for name,value in one.items():
            need(gate.declared_tests(value,'','all')==value['expected_test_ids'],'actual_gate_inventory')
            need((out/'generated'/name).read_bytes()==(out/'replay'/name).read_bytes(),'byte_equal_replay')
            for label,change in (
                ('missing_fixture',lambda v:v['expected_test_ids'].pop()),
                ('duplicate_fixture',lambda v:v['expected_test_ids'].__setitem__(1,v['expected_test_ids'][0])),
                ('wrong_controller',lambda v:v.update(controller_version=2)),
                ('false_interleaving',lambda v:v.update(interleaving_implemented=True)),
                ('source_digest',lambda v:v['source_records'][0].update(canonical_lf_sha256='0'*64))):
                changed=deepcopy(value);change(changed)
                try:gen.validate(changed,source)
                except ValueError:negatives.append(name+':'+label)
                else:raise ValueError('arbor_sequence_source_semantic_mutation_accepted:'+label)
        need(snapshot(source)==before,'immutable_source_export')
        result.update(analysis_complete=True,module_commits=modules,source_records=list(records.values()),source_files=len(records),
            python_AST_files=sum(name.endswith('.py')for name in records),native_cases_declared=15,foundation_cases_declared=113,
            semantic_mutations_rejected=negatives,contracts=[dict(workspace_path=name,bytes=len(gen.encoded(value)),
                sha256=hashlib.sha256(gen.encoded(value)).hexdigest())for name,value in one.items()],
            production_status='Uncompiled source. Real M2 Native checks and full five-span M4 studies remain pending.')
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result.get(k)for k in ('analysis_complete','source_files','native_cases_declared','error')}))
    return 0 if result['analysis_complete']else 1


if __name__=='__main__':raise SystemExit(main())
