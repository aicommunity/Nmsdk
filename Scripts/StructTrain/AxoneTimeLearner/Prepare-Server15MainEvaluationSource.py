"""Generate/replay P6 source declarations on .15, without build or models."""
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

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'


def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace'))
    return p.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060' and len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out=a.output.resolve();assert out.is_relative_to(CONTROL) and not out.exists();out.mkdir()
    state={'kind':'axone_main_evaluation_source_preparation','schema_version':1,'complete':False,'models_executed':False,
        'native_build_started':False,'native_cpp_tests_run':False,'source_root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        # Inspect the explicitly published commit without switching a worktree or
        # fetching an unrelated historical preparation branch.
        assert git(ROOT,'rev-parse',a.root_commit+'^{commit}').decode().strip()==a.root_commit
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        old=BASE+'protocols/P4-main-axone-training-source-v1.json'
        prior=json.loads(git(ROOT/'Bin','show',modules['Bin']+':'+old[4:]))
        names={r['workspace_path'] for r in prior['source_records']};names.add(old)
        names.update([SCRIPTS+'generate_main_axone_evaluation_source.py',SCRIPTS+'Prepare-Server15MainEvaluationSource.py',
            'Tests/Integration/Support/AxoneMainEvaluationPlan.h','Tests/Integration/Support/AxoneMainEvaluation.inc',
            'Docs/StructTrain/AxoneTimeLearner/MainAxoneEvaluationProtocol.ru.md',
            SCRIPTS+'main_evaluation_audit.py',SCRIPTS+'main_training_audit.py',SCRIPTS+'Prepare-Server15MainEvaluationAudit.py',
            SCRIPTS+'main_evaluation_lineage.py',SCRIPTS+'Analyze-Server15MainEvaluation.py',SCRIPTS+'Test-Server15MainEvaluationLineage.py'])
        names.update(SCRIPTS+n for n in ('main_recovered_evaluation.py','main_retained_training_parent.py','main_recovered_training.py',
            'main_physical_recovery.py','bind_main_axone_evaluation.py','Analyze-Server15CanonicalStudy.py',
            'test_main_recovered_evaluation.py','run_main_evaluation_pipeline.py','main_evaluation_group_admission.py',
            'main_evaluation_group_state.py','run_main_evaluation_native_group.py'))
        names.update('Tests/Integration/Support/'+n for n in ('AxoneMainRecoveredEvaluation.h',
            'AxoneMainPlanPrimitives.h','AxoneMainEvaluationEvidence.h'))
        names.add(BASE+'P6/recovered-parent-fixture-v1.json')
        names.add('Tests/Integration/Support/AxoneMainRetainedTrainingParent.h')
        names.add('Docs/StructTrain/AxoneTimeLearner/P6RetainedTrainingParentProtocol-20261205.ru.md')
        names.update(BASE+'P6/retained-parent-fixtures-v1/s'+seed+'.json' for seed in ('04','05'))
        source=out/'source';source.mkdir();groups={}
        for name in sorted(names):
            repo,commit,relative=ROOT,a.root_commit,name
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):repo,commit,relative=ROOT/prefix,head,name[len(prefix)+1:];break
            groups.setdefault((repo,commit),[]).append((name,relative))
        records=[]
        # Read batches from Git objects without touching a live SDK/worktree.
        for (repo,commit),rows in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(commit+':'+rel+'\n' for _,rel in rows).encode('utf-8'));offset=0
            for name,_ in rows:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();assert len(header)==3 and header[1]==b'blob'
                size=int(header[2]);content=raw[end+1:end+1+size];offset=end+size+2
                assert len(content)==size and raw[offset-1:offset]==b'\n'
                target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
                if target.suffix=='.py':ast.parse(content,filename=name)
                records.append({'workspace_path':name,'bytes':size,'sha256':hashlib.sha256(content).hexdigest()})
            assert offset==len(raw)
        state['source_records']=records;state['source_modules']=modules
        generator=load('main_evaluation_generator',source/(SCRIPTS+'generate_main_axone_evaluation_source.py'))
        generated=out/'generated';replay=out/'replay';files=generator.generate(source,generated)
        assert generator.generate(source,replay)==files and len(files)==263
        for name in files:assert (generated/name).read_bytes()==(replay/name).read_bytes() and (generated/name).stat().st_size<=1024**2
        index=json.loads((generated/generator.INDEX).read_bytes());counts={'ns':0,'rs':0};mutations=[]
        for case_id,record in index['configurations'].items():
            config=json.loads((generated/record['workspace_path']).read_bytes())
            inp=json.loads((source/config['source_condition_record']['workspace_path']).read_bytes())
            corpus=json.loads((source/config['corpus_record']['workspace_path']).read_bytes())
            try:generator.validate(config,inp,corpus)
            except ValueError:pass
            else:raise AssertionError('unbound P6 source admitted')
            fixture=copy.deepcopy(config);fixture.update(kind='axone_main_evaluation_configuration',runtime_execution_allowed=True,
                training_binding={'analysis_complete':True,'case_id':case_id,'training_complete':False,
                    'source_input_fingerprint_sha256':inp['input_fingerprint_sha256']})
            generator.validate(fixture,inp,corpus);counts[inp['normalization']]+=1
            fixture['training_binding']['training_complete']=True;generator.validate(fixture,inp,corpus)
            if not mutations:
                changes=[('test_selection',lambda c:c.__setitem__('test_used_for_selection',True)),
                    ('fingerprint',lambda c:c.__setitem__('source_input_fingerprint_sha256','0'*64)),
                    ('missing_audit',lambda c:c['training_binding'].__setitem__('analysis_complete',False)),
                    ('wrong_parent_case',lambda c:c['training_binding'].__setitem__('case_id','another_case')),
                    ('changed_threshold',lambda c:c.__setitem__('minimum_threshold',0.)),
                    ('changed_cal_budget',lambda c:c.__setitem__('maximum_calibration_presentations',128)),
                    ('unknown_provenance',lambda c:c['training_binding'].__setitem__('provenance_kind','unverified_recovery'))]
                for label,change in changes:
                    altered=copy.deepcopy(fixture);change(altered)
                    try:generator.validate(altered,inp,corpus)
                    except ValueError as error:mutations.append({'name':label,'rejected':True,'reason':str(error)})
                    else:raise AssertionError('changed P6 declaration admitted')
                for field in ('calibration_foils','independent_test_foils','historical_matrix'):
                    altered=copy.deepcopy(corpus);altered[field].pop()
                    try:generator.validate(fixture,inp,altered)
                    except ValueError as error:mutations.append({'name':'missing_'+field,'rejected':True,'reason':str(error)})
                    else:raise AssertionError('incomplete P6 corpus admitted')
        assert counts=={'ns':130,'rs':130} and len(mutations)==10
        protocol=json.loads((generated/generator.PROTOCOL).read_bytes());admission=json.loads((generated/generator.ADMISSION).read_bytes())
        assert protocol['runtime_execution_allowed'] is False and len(protocol['expected_test_ids'])==260
        assert admission['runtime_execution_allowed'] is True and len(admission['expected_test_ids'])==25 and admission['model_calculate_called_by_tests'] is False
        assert admission['kind']=='axone_main_evaluation_admission_v5_contract' and admission['protocol_id']=='P6-main-axone-evaluation-admission-v10'
        assert admission['expected_test_ids']==['P6MainPlan.'+name for name in generator.PLAN_TESTS]
        package=out/'main-axone-evaluation-source-recovered-v1.zip'
        with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED) as archive:
            for name in files:archive.writestr(name[4:],(generated/name).read_bytes())
        state.update(complete=True,generated_files=263,generated_bytes=sum((generated/n).stat().st_size for n in files),
            maximum_file_bytes=max((generated/n).stat().st_size for n in files),bitwise_replay=True,
            domains=counts,unbound_conditions_rejected=260,synthetic_positive_and_negative_training_domains=520,
            mutation_controls=mutations,source_only_scope='Synthetic in-memory binding tests only; no real parent binding or model execution',
            source_protocol_tests=260,admission_cpp_tests_declared_not_run=25,
            package={'path':str(package),'bytes':package.stat().st_size,'sha256':hashlib.sha256(package.read_bytes()).hexdigest()})
    except Exception:state['failure']=traceback.format_exc()
    full=out/'preparation.json';full.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    receipt={k:v for k,v in state.items() if k!='source_records'}
    receipt['source_record_count']=len(state.get('source_records',[]))
    receipt['full_preparation']={'path':str(full),'bytes':full.stat().st_size,'sha256':hashlib.sha256(full.read_bytes()).hexdigest()}
    (out/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:state.get(k) for k in ('complete','generated_files','generated_bytes','maximum_file_bytes','bitwise_replay','domains',
        'unbound_conditions_rejected','synthetic_positive_and_negative_training_domains','mutation_controls','package','failure')}))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
