"""Prepare/replay 520 Classic/Branch source conditions on .15; no models."""
from __future__ import annotations
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BRANCH='work/axone_timelearner/29-main-dendritic-source'


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=payload,capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace'))
    return p.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060' and len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out=a.output.resolve();assert out.is_relative_to(CONTROL) and not out.exists();out.mkdir()
    state={'kind':'dendritic_main_source_preparation','schema_version':1,'complete':False,'models_executed':False,
        'native_build_started':False,'native_cpp_tests_run':False,'source_root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH);modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        old=BASE+'protocols/P4-main-axone-training-source-v1.json'
        prior=json.loads(git(ROOT/'Bin','show',modules['Bin']+':'+old[4:]));names={r['workspace_path'] for r in prior['source_records']};names.add(old)
        names.update([SCRIPTS+'generate_main_dendritic_source.py',SCRIPTS+'Prepare-Server15MainDendriticSource.py',
            'Tests/Integration/Support/DendriticMainTrainingPlan.h','Tests/Integration/Support/DendriticMainTraining.inc',
            'Docs/StructTrain/AxoneTimeLearner/MainDendriticTrainingProtocol.ru.md'])
        source=out/'source';source.mkdir();groups={}
        for name in sorted(names):
            repo,head,relative=ROOT,a.root_commit,name
            for prefix,commit in modules.items():
                if name.startswith(prefix+'/'):repo,head,relative=ROOT/prefix,commit,name[len(prefix)+1:];break
            groups.setdefault((repo,head),[]).append((name,relative))
        records=[]
        for (repo,head),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in rows).encode());offset=0
            for name,_ in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();assert len(header)==3 and header[1]==b'blob';size=int(header[2])
                content=raw[end+1:end+1+size];offset=end+size+2;assert len(content)==size and raw[offset-1:offset]==b'\n'
                target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
                if target.suffix=='.py':ast.parse(content,filename=name)
                records.append({'workspace_path':name,'bytes':size,'sha256':hashlib.sha256(content).hexdigest()})
            assert offset==len(raw)
        state['source_records']=records;state['source_modules']=modules
        path=source/(SCRIPTS+'generate_main_dendritic_source.py');spec=importlib.util.spec_from_file_location('main_dendritic_generator',path)
        generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
        generated=out/'generated';replay=out/'replay';files=generator.generate(source,generated)
        assert generator.generate(source,replay)==files and len(files)==523
        for name in files:assert (generated/name).read_bytes()==(replay/name).read_bytes() and (generated/name).stat().st_size<=1024**2
        index=json.loads((generated/generator.INDEX).read_bytes());counts={'classic':0,'branch':0};mutations=[];physical_cap=usable=0
        for case_id,record in index['configurations'].items():
            c=json.loads((generated/record['workspace_path']).read_bytes());inp=json.loads((source/c['source_condition_record']['workspace_path']).read_bytes())
            corpus=json.loads((source/c['corpus_record']['workspace_path']).read_bytes())
            try:generator.validate(c,inp,corpus)
            except ValueError:pass
            else:raise AssertionError('unbound dendritic source admitted')
            fixture=copy.deepcopy(c);fixture.update(kind='dendritic_main_training_configuration',runtime_execution_allowed=True,
                execution_limits={'maximum_wall_seconds':86400,'maximum_retained_primary_bytes':256*1024**2})
            generator.validate(fixture,inp,corpus);counts[inp['method']]+=1
            physical_cap+=c['composite_budget']['physical_packet_limit'];usable+=6*c['composite_budget']['maximum_groups']
            if not mutations:
                changes=[('scalar_budget',lambda x:x['composite_budget'].__setitem__('search_logical_probes',124)),
                    ('target_only',lambda x:x['effective_training_contract'].__setitem__('only_target_presented',True)),
                    ('source_scope',lambda x:x['effective_training_contract'].__setitem__('supersedes_unexecuted_v1_training_flags',False)),
                    ('pure_carrier_claim',lambda x:x['effective_training_contract'].__setitem__('pure_carrier_contrast_eligible',True)),
                    ('lost_resources',lambda x:x.__setitem__('execution_limits',None))]
                for label,change in changes:
                    altered=copy.deepcopy(fixture);change(altered)
                    try:generator.validate(altered,inp,corpus)
                    except ValueError as error:mutations.append({'name':label,'rejected':True,'reason':str(error)})
                    else:raise AssertionError('altered dendritic recipe admitted')
        assert counts=={'classic':260,'branch':260} and len(mutations)==5
        budget_table=[generator.allocation(n) for n in (128,512,2048)]
        assert [b['search_logical_probes'] for b in budget_table]==[17,81,337]
        assert all(b['reference_physical_cost_if_complete']==24 and b['fresh_final_physical_cost_if_complete']==24 and b['unusable_packet_remainder']==2 for b in budget_table)
        protocol=json.loads((generated/generator.PROTOCOL).read_bytes());admission=json.loads((generated/generator.ADMISSION).read_bytes())
        assert protocol['runtime_execution_allowed'] is False and len(protocol['expected_test_ids'])==520
        assert admission['runtime_execution_allowed'] is True and len(admission['expected_test_ids'])==9 and admission['model_calculate_called_by_tests'] is False
        package=out/'main-dendritic-training-source-v1.zip'
        with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED) as archive:
            for name in files:archive.writestr(name[4:],(generated/name).read_bytes())
        state.update(complete=True,generated_files=523,generated_bytes=sum((generated/n).stat().st_size for n in files),
            maximum_file_bytes=max((generated/n).stat().st_size for n in files),bitwise_replay=True,method_counts=counts,
            unbound_conditions_rejected=520,synthetic_bound_domains_validated=520,mutation_controls=mutations,budget_table=budget_table,
            total_declared_physical_limit=physical_cap,total_full_group_capacity=usable,
            cpp_admission_cases_declared_not_run=9,source_only_scope='No native model or main training execution. Memory envelope and export scalability remain unmeasured.',
            package={'path':str(package),'bytes':package.stat().st_size,'sha256':hashlib.sha256(package.read_bytes()).hexdigest()})
    except Exception:state['failure']=traceback.format_exc()
    full=out/'preparation.json';full.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    receipt={k:v for k,v in state.items() if k!='source_records'};receipt['source_record_count']=len(state.get('source_records',[]))
    receipt['full_preparation']={'path':str(full),'bytes':full.stat().st_size,'sha256':hashlib.sha256(full.read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:state.get(k) for k in ('complete','generated_files','generated_bytes','maximum_file_bytes','method_counts','budget_table','package','failure')}))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
