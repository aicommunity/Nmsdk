"""Read exact Git objects and qualify the host-only C++ delta on .15."""
import argparse,ast,copy,hashlib,importlib.util,json,socket,subprocess,sys,traceback
from pathlib import Path
ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CTL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
def git(*args,payload=None,repo=ROOT):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True,timeout=120)
    assert p.returncode==0,p.stderr.decode(errors='replace')[-1000:];return p.stdout
def modules(commit):
    result={}
    for line in git('ls-tree','-r',commit).decode().splitlines():
        meta,name=line.split('\t',1)
        if meta.startswith('160000 '):result[name]=meta.split()[2]
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060'and len(a.root_commit)==40
    out=a.output.resolve();assert out.parent==CTL and not out.exists();out.mkdir()
    sys.dont_write_bytecode=True
    result=dict(kind='axone_main_peer_host_source_preparation',complete=False,root_commit=a.root_commit,
        models_executed=False,cpp_compiled=False,old_runtime_admission_transferred=False,distributed_dispatch_implemented=False)
    try:
        current=modules(a.root_commit);source=out/'source';source.mkdir();records={}
        def copy_files(names):
            groups={}
            for name in sorted(set(names)-set(records)):
                assert name and not name.startswith('/')and '..'not in name.split('/')and ':'not in name and '\\'not in name
                module=next((m for m in sorted(current,key=len,reverse=True)if name.startswith(m+'/')),'')
                groups.setdefault(module,[]).append(name)
            for module,names in groups.items():
                head=current[module]if module else a.root_commit
                raw=git('cat-file','--batch',repo=ROOT/module,payload=''.join(head+':'+(n[len(module)+1:]if module else n)+'\n'for n in names).encode());offset=0
                for name in names:
                    end=raw.index(b'\n',offset);header=raw[offset:end].split();assert len(header)==3 and header[1]==b'blob',name
                    size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                    path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                    if name.endswith('.py'):ast.parse(payload,filename=name)
                    records[name]=dict(workspace_path=name,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
                assert offset==len(raw)
        copy_files([SCRIPTS+'main_peer_host_contract.py',SCRIPTS+'generate_main_axone_evaluation_source.py',SCRIPTS+Path(__file__).name])
        spec=importlib.util.spec_from_file_location('main_peer_host_source',source/SCRIPTS/'main_peer_host_contract.py')
        gen=importlib.util.module_from_spec(spec);spec.loader.exec_module(gen)
        copy_files([gen.ORIGINAL_MAIN,gen.CONTROL,*gen.OWN,*gen.CPP])
        for name in(gen.ORIGINAL_MAIN,gen.CONTROL):copy_files([r['workspace_path']for r in json.loads((source/name).read_bytes())['source_records']])
        assert(source/SCRIPTS/Path(__file__).name).read_bytes()==Path(__file__).read_bytes()
        sys.path.insert(0,str(source))
        blob=lambda name:(source/name).read_bytes()
        reference=modules(gen.REFERENCE);changed=git('diff','--name-only',gen.REFERENCE,a.root_commit).decode().splitlines()
        equivalence=gen.cpp_equivalence(blob,lambda n:git('show',gen.REFERENCE+':'+n),changed,
            {k:v for k,v in current.items()if k!='Bin'},{k:v for k,v in reference.items()if k!='Bin'})
        mutations=[]
        for label,mutate in(
            ('model_body_edit',lambda n,b:b.replace(b'ColdImport(archive);',b'ColdImport(archive);ColdImport(archive);')if n==gen.BODY else b),
            ('environment_guard_restore',lambda n,b:b.replace(b'NmsdkTests::RequireAxoneMainEvaluationHost();',b'Need(true,"ignored_host");')if n==gen.BODY else b),
            ('other_compiled_change',lambda n,b:b+b'\n// unapproved translation unit delta\n'if n==gen.UNIT else b)):
            try:gen.cpp_equivalence(lambda n:mutate(n,blob(n)),lambda n:git('show',gen.REFERENCE+':'+n),changed,
                {k:v for k,v in current.items()if k!='Bin'},{k:v for k,v in reference.items()if k!='Bin'})
            except ValueError:mutations.append(label)
            else:raise AssertionError('unsafe_cpp_mutation_accepted:'+label)
        first=gen.contracts(blob);second=gen.contracts(blob);assert first==second and len(first)==3
        generated=[]
        for name,value in first.items():
            raw=gen.encoded(value);assert len(raw)<=1024**2
            path=out/'generated'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
            generated.append(dict(workspace_path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        host=first[gen.ADMISSION]
        assert len(host['expected_test_ids'])==33
        gate_spec=importlib.util.spec_from_file_location('peer_host_source_gate',source/SCRIPTS/'Run-Server15NativeGate.py')
        gate=importlib.util.module_from_spec(gate_spec);gate_spec.loader.exec_module(gate)
        assert gate.declared_tests(host,'','all')==host['expected_test_ids']
        original=json.loads(blob(gen.ORIGINAL_MAIN));new=first[gen.MAIN]
        assert all(new[k]==v for k,v in original.items()if k!='source_records')
        before_control=json.loads(blob(gen.CONTROL));assert all(first[gen.CONTROL][k]==v for k,v in before_control.items()if k!='source_records')
        result.update(complete=True,source_files=len(records),source_records=list(records.values()),
            production_modules={k:v for k,v in current.items()if k!='Bin'},cpp_compatibility=equivalence,
            semantic_mutations_rejected=mutations,generated_configurations=generated,
            cpp_cases_declared=33,scientific_conditions_preserved=260,physical_control_preserved=True)
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result.get(k)for k in('complete','source_files','cpp_cases_declared','error')}))
    return 0 if result['complete']else 1
if __name__=='__main__':raise SystemExit(main())
