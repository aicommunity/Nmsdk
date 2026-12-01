"""Check P8 runtime/auditor source and inspect existing P5 archives on .15."""
from __future__ import annotations
import argparse
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/61-trained-arbor-runtime';SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
def need(value,reason):
    if not value:raise RuntimeError(reason)
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def git(repo,*args,payload=None):
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-3000:]);return p.stdout
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--branch',choices=(BRANCH,'work/axone_timelearner/62-trained-arbor-dispatch',
        'work/axone_timelearner/70-trained-arbor-matrix'),default=BRANCH)
    p.add_argument('--dispatch-checks',action='store_true');p.add_argument('--matrix-checks',action='store_true')
    p.add_argument('--parent-spans',nargs='+',type=int,choices=(25,50,100,200,480),default=[25,50]);a=p.parse_args()
    need(len(a.parent_spans)==len(set(a.parent_spans)),'transfer_runtime_duplicate_parent_duration')
    need(not a.matrix_checks or a.dispatch_checks,'transfer_matrix_requires_dispatch_checks')
    sys.dont_write_bytecode=True
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    need(socket.gethostname().upper()=='AQUA3060','transfer_runtime_server15')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'transfer_runtime_fresh_source_output');out.mkdir()
    result={'kind':'axone_trained_arbor_runtime_source_preparation','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'models_executed':False,'native_build_started':False,
        'runtime_conditions_bound':0,'actual_P8_transfer_cases_executed':0,'checks':[]}
    if a.dispatch_checks:result['kind']='axone_trained_arbor_dispatch_source_preparation'
    if a.matrix_checks:result['kind']='axone_trained_arbor_matrix_source_preparation'
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',a.branch);git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+a.branch)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',a.branch)
            modules[prefix]=git(ROOT,'ls-tree',a.root_commit,prefix).decode().split()[2]
        source=out/'source';source.mkdir();result['module_commits']=modules
        def location(name):
            for prefix,head in modules.items():
                if name.startswith(prefix+'/'):return ROOT/prefix,head,name[len(prefix)+1:]
            return ROOT,a.root_commit,name
        def bootstrap(name):
            repo,head,relative=location(name);path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(git(repo,'show',head+':'+relative))
        for name in ('arbor_transfer_runtime.py','trained_arbor_transfer.py','all_span_local_evaluation.py','main_evaluation_lineage.py','main_capacity.py','main_execution_budget.py'):
            bootstrap(SCRIPTS+name)
        for name in (BASE+'protocols/P8-arbor-foundations-v6.json',BASE+'P5/all-spans-local-m4-source-v1/manifest.json'):bootstrap(name)
        runtime=load(source/SCRIPTS/'arbor_transfer_runtime.py','arbor_transfer_runtime_preparation')
        names=set(runtime.design.source_names(source))|set(runtime.e.source_names(source))|set(runtime.OWN)|{runtime.design.SOURCE+'manifest.json'}
        names|={runtime.design.SOURCE+case+'.json' for case in runtime.design.ids()}
        names|={BASE+'P5/all-spans-local-m4-runtime-v1/'+case+'.json' for case in runtime.design.ids()}
        names|={n for n in git(ROOT,'ls-tree','-r','--name-only',a.root_commit,'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py')}
        groups={}
        for name in sorted(names):
            repo,head,relative=location(name);groups.setdefault((repo,head),[]).append((name,relative))
        parsed=0
        for (repo,head),entries in groups.items():
            raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n' for _,relative in entries).encode());offset=0
            for name,relative in entries:
                end=raw.index(b'\n',offset);header=raw[offset:end].split();need(len(header)==3 and header[1]==b'blob','transfer_runtime_source_missing:'+name)
                size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
                need(len(payload)==size and raw[offset-1:offset]==b'\n','transfer_runtime_truncated_blob')
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
                if name.endswith('.py'):ast.parse(payload,filename=name);parsed+=1
        before={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
        need((source/SCRIPTS/'Prepare-Server15ArborTransferRuntimeSource.py').read_bytes()==Path(__file__).read_bytes(),
            'transfer_runtime_unregistered_preparer')
        if a.matrix_checks:
            queued='79f35f27e9b072db006e776e015759c3a994beba';compared=[];trees={}
            for name in sorted(names):
                if not (name.endswith(('.cpp','.h','.inc')) or name.endswith('CMakeLists.txt')):continue
                repo,_,relative=location(name);prefix=next((v for v in modules if name.startswith(v+'/')),None)
                old=git(ROOT,'ls-tree',queued,prefix).decode().split()[2] if prefix else queued
                need((source/name).read_bytes().replace(b'\r\n',b'\n')==git(repo,'show',old+':'+relative).replace(b'\r\n',b'\n'),
                    'transfer_matrix_queued_Cpp_changed:'+name);compared.append(name)
            for prefix in ('Libraries/Nmsdk-PulseLib','Rdk'):
                old=git(ROOT,'ls-tree',queued,prefix).decode().split()[2]
                old_tree=git(ROOT/prefix,'rev-parse',old+'^{tree}').decode().strip()
                need(old_tree==git(ROOT/prefix,'rev-parse',modules[prefix]+'^{tree}').decode().strip(),'transfer_matrix_queued_library_changed')
                trees[prefix]=old_tree
            result['queued_profile_compatibility']={'queued_root':queued,'Cpp_records':len(compared),
                'production_library_trees':trees,'native_admission_executed_by_this_check':False}
        unit=load(source/SCRIPTS/'test_arbor_transfer_audit.py','arbor_transfer_data_tests');log=io.StringIO()
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(unit))
        (out/'unit-tests.log').write_text(log.getvalue(),encoding='utf-8')
        need(tests.wasSuccessful() and tests.testsRun==16 and not tests.skipped,'transfer_runtime_data_unit_tests')
        result['checks'].append({'id':'data_only_reader_and_lineage_guards','passed':True,'tests':16,'model_traces_generated':False})
        if a.dispatch_checks:
            test_root=out/'dispatch-tests';test_root.mkdir();os.environ['AXONE_ARBOR_DISPATCH_TEST_ROOT']=str(test_root)
            unit_dispatch=load(source/SCRIPTS/'test_arbor_transfer_dispatch.py','arbor_transfer_dispatch_tests');dispatch_log=io.StringIO()
            checked=unittest.TextTestRunner(stream=dispatch_log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(unit_dispatch))
            (out/'dispatch-tests.log').write_text(dispatch_log.getvalue(),encoding='utf-8')
            need(checked.wasSuccessful() and checked.testsRun==8 and not checked.skipped,'transfer_dispatch_service_tests')
            jobs=[json.loads(path.read_bytes()) for path in test_root.glob('*/reader-job/result.json')]
            need(len(jobs)==2 and len({j['job_name'] for j in jobs})==2 and all(j['all_processes_closed'] is True for j in jobs),
                'transfer_dispatch_two_actual_service_jobs_closed')
            result['service_jobs']=jobs
            result['checks'].append({'id':'atomic_claims_retained_metadata_quota_and_two_actual_service_jobs','passed':True,'tests':8,
                'production_native_lock_touched':False,'neuronal_models_executed':False})
        if a.matrix_checks:
            unit_batch=load(source/SCRIPTS/'test_arbor_transfer_batch.py','arbor_transfer_batch_tests');batch_log=io.StringIO()
            checked=unittest.TextTestRunner(stream=batch_log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(unit_batch))
            (out/'batch-tests.log').write_text(batch_log.getvalue(),encoding='utf-8')
            need(checked.wasSuccessful() and checked.testsRun==16 and not checked.skipped,'transfer_matrix_metadata_tests')
            result['checks'].append({'id':'fifty_case_order_negative_outcomes_lineage_and_mutation_scope','passed':True,'tests':16,
                'neuronal_models_executed':False,'synthetic_metadata_is_not_execution_attestation':True})
        seal=runtime.h.load('transfer_runtime_source_seal',source/(SCRIPTS+'Seal-Server15Attempt.py'))
        codec=runtime.h.load('transfer_runtime_source_codec',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        cold=DATA/'Seals/p5-all-spans-cold-full-0a8795fa-01-analysis-01/pointer.archive.json'
        audits=[]
        for span in a.parent_spans:
            version='03' if span==25 else '01'
            native=DATA/f'Seals/p5-local-span{span}-full-0a8795fa-01/pointer.archive.json'
            analysis=DATA/f'Seals/p5-local-span{span}-full-0a8795fa-01-analysis-{version}/pointer.archive.json'
            with redirect_stdout(io.StringIO()):parent=runtime.e.parent(DATA,native,analysis,cold,seal)
            need(parent['span']==span,'transfer_runtime_actual_parent_span')
            for case in (case for case in runtime.design.ids() if case.startswith(f'span{span}_')):
                item=runtime.e.training_entry(DATA,parent,case,codec);archive=json.loads(item['archive_raw'])
                nodes=unit.audit.archive(archive,item['condition']['source_isi_s'],True)
                audits.append({'id':case,'training_complete':item['entry']['training_complete'],'training_state':item['entry']['training_state'],
                    'archive_raw_sha256':hashlib.sha256(item['archive_raw']).hexdigest(),'graph_nodes':len(nodes),
                    'native_manifest_sha256':parent['native']['pointer']['manifest']['sha256'],
                    'analysis_manifest_sha256':parent['analysis_pointer']['manifest']['sha256']})
        need(len(audits)==len(a.parent_spans)*10,'transfer_runtime_actual_P5_archive_inventory')
        result['actual_parent_archive_inspections']=audits
        result['checks'].append({'id':'read_real_M4_P5_archives_with_registered_independent_readers','passed':True,
            'archives':len(audits),'spans_ms':a.parent_spans})
        after={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
        need(before==after,'transfer_runtime_source_namespace_changed')
        result.update(source_files=len(before),python_AST_files=parsed,analysis_complete=True)
        if a.matrix_checks:
            records=[runtime.design.source_record(source,name) for name in sorted(names)]
            declaration={'kind':'axone_trained_arbor_matrix_source_declaration','schema_version':1,'runtime_execution_allowed':False,
                'conditions':50,'condition_order':runtime.design.ids(),'spans_ms':list(runtime.design.SPANS),
                'planned_windows':150,'planned_samples':4500150,'new_training':False,'include_failed_training':True,
                'classification_evaluated':False,'scientific_matrix_complete':False,'source_records':records}
            path=out/'P8-trained-arbor-matrix-source-v1.json';path.write_bytes(runtime.design.encoded(declaration))
            result['source_declaration']={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','root_commit','runtime_conditions_bound','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
