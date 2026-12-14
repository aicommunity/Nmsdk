"""Check P8 runtime/auditor source and inspect existing P5 archives on .15."""
from __future__ import annotations
import argparse
import ast
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import math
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
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True,timeout=120)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-3000:]);return p.stdout
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--branch',choices=(BRANCH,'work/axone_timelearner/62-trained-arbor-dispatch',
        'work/axone_timelearner/63-local-feedback-mechanism','work/axone_timelearner/64-trained-arbor-growth',
        'work/axone_timelearner/65-trained-arbor-growth-audit','work/axone_timelearner/66-trained-arbor-growth-lineage',
        'work/axone_timelearner/96-arbor-source-refresh','work/axone_timelearner/159-arbor-growth-profile-refresh'),default=BRANCH)
    p.add_argument('--dispatch-checks',action='store_true')
    p.add_argument('--mechanism-checks',action='store_true')
    p.add_argument('--growth-checks',action='store_true')
    p.add_argument('--growth-audit-checks',action='store_true')
    p.add_argument('--growth-lineage-checks',action='store_true')
    p.add_argument('--cached-only',action='store_true')
    p.add_argument('--parent-spans',nargs='+',type=int,choices=(25,50,100,200,480),default=[25,50]);a=p.parse_args()
    need(len(a.parent_spans)==len(set(a.parent_spans)),'transfer_runtime_duplicate_parent_duration')
    a.growth_audit_checks=a.growth_audit_checks or a.growth_lineage_checks
    a.growth_checks=a.growth_checks or a.growth_audit_checks
    sys.dont_write_bytecode=True
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    need(socket.gethostname().upper()=='AQUA3060','transfer_runtime_server15')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'transfer_runtime_fresh_source_output');out.mkdir()
    result={'kind':'axone_trained_arbor_runtime_source_preparation','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'branch':a.branch,'models_executed':False,'native_build_started':False,
        'runtime_conditions_bound':0,'actual_P8_transfer_cases_executed':0,'checks':[]}
    if a.dispatch_checks:result['kind']='axone_trained_arbor_dispatch_source_preparation'
    try:
        if not a.cached_only:git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',a.branch)
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'origin/'+a.branch)
        modules={}
        for prefix in ('Bin','Libraries/Nmsdk-PulseLib','Rdk'):
            if not a.cached_only:git(ROOT/prefix,'fetch','--quiet','--no-recurse-submodules','origin',a.branch)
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
        design=load(source/SCRIPTS/'trained_arbor_transfer.py','arbor_transfer_bootstrap_design')
        for name in (design.PREVIOUS,BASE+'P5/all-spans-local-m4-source-v1/manifest.json'):bootstrap(name)
        runtime=load(source/SCRIPTS/'arbor_transfer_runtime.py','arbor_transfer_runtime_preparation')
        if a.growth_checks:
            bootstrap(SCRIPTS+'trained_arbor_growth.py')
            growth=load(source/SCRIPTS/'trained_arbor_growth.py','trained_arbor_growth_source')
        names=set(runtime.design.source_names(source))|set(runtime.e.source_names(source))|set(runtime.OWN)|{runtime.design.SOURCE+'manifest.json'}
        if a.growth_checks:names|=set(growth.source_names(source))
        if a.growth_lineage_checks:names|={growth.SOURCE+i+'.json' for i in runtime.design.ids()}|{growth.SOURCE+'manifest.json'}
        names|={runtime.design.SOURCE+case+'.json' for case in runtime.design.ids()}
        names|={BASE+'P5/all-spans-local-m4-runtime-v1/'+case+'.json' for case in runtime.design.ids()}
        if a.mechanism_checks:
            names|={SCRIPTS+'local_feedback_mechanism.py',SCRIPTS+'test_local_feedback_mechanism.py',
                'Docs/StructTrain/AxoneTimeLearner/LocalFeedbackMechanismProtocol.ru.md'}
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
        unit=load(source/SCRIPTS/'test_arbor_transfer_audit.py','arbor_transfer_data_tests');log=io.StringIO()
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(unit))
        (out/'unit-tests.log').write_text(log.getvalue(),encoding='utf-8')
        need(tests.wasSuccessful() and tests.testsRun==16 and not tests.skipped,'transfer_runtime_data_unit_tests')
        result['checks'].append({'id':'data_only_reader_and_lineage_guards','passed':True,'tests':16,'model_traces_generated':False})
        if a.growth_checks:
            first=growth.generate(source,out/'growth-generated');second=growth.generate(source,out/'growth-repeat')
            need(first==second,'arbor_growth_generation_not_repeatable')
            designs={name:raw for name,raw in first.items() if name.startswith(growth.SOURCE)}
            need(len(designs)==51 and all((source/name).read_bytes()==raw for name,raw in designs.items()),
                 'arbor_growth_published_fifty_designs_changed')
            result['checks'].append({'id':'published_fifty_growth_designs_and_index_unchanged','passed':True,'files':51})
            cases=[json.loads(raw) for name,raw in first.items() if name.startswith(growth.SOURCE) and not name.endswith('/manifest.json')]
            need(len(cases)==50 and {c['id'] for c in cases}==set(runtime.design.ids()),'arbor_growth_full_fifty_inventory')
            for c in cases:growth.validate(c,growth.transfer.read(source/(runtime.design.SOURCE+c['id']+'.json')))
            result['checks'].append({'id':'all_fifty_growth_sources_repeat_bytewise_with_exact_inputs','passed':True,'files':len(first),
                'planned_windows':1800,'planned_receiver_windows':14350,'models_executed':False})
            c=next(c for c in cases if c['id']=='span25_uniform_managed');prototype=growth.transfer.read(source/(runtime.design.SOURCE+c['id']+'.json'))
            mutations=(('different_duration_donor',lambda v:v['donor_ids'].__setitem__(0,'span50_uniform_managed')),
                ('skip_retention_windows',lambda v:v.update(windows_per_condition=5)),
                ('one_ulp_source',lambda v:v['source_isi_s'].__setitem__(0,math.nextafter(v['source_isi_s'][0],math.inf))),
                ('drop_negative_outcomes',lambda v:v.update(include_failed_training=False)),
                ('copies_as_independent_training',lambda v:v.update(copies_are_independent_training_replicates=True)),
                ('source_runtime_flag',lambda v:v.update(runtime_execution_allowed=True)))
            for name,change in mutations:
                altered=deepcopy(c);change(altered)
                try:growth.validate(altered,prototype)
                except RuntimeError:pass
                else:raise RuntimeError('arbor_growth_mutation_accepted:'+name)
                result['checks'].append({'id':'growth_reject_'+name,'passed':True})
            gate=load(source/SCRIPTS/'Run-Server15NativeGate.py','arbor_growth_source_gate')
            recipe=json.loads(first[BASE+'protocols/'+growth.ADMISSION+'.json'])
            need(len(gate.declared_tests(recipe,'','all'))==6,'arbor_growth_native_admission_roster')
            for raw in (first[growth.SOURCE+'manifest.json'],first[growth.SOURCE+'span25_uniform_managed.json']):
                try:gate.require_executable_recipe(json.loads(raw))
                except RuntimeError:pass
                else:raise RuntimeError('arbor_growth_unbound_source_allowed_execution')
            result['checks'].append({'id':'six_native_decoder_checks_declared_and_source_execution_rejected','passed':True,
                'native_checks_executed':False,'actual_P8_growth_cases_executed':0})
            result['growth_generated_files']=[{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()} for name,raw in sorted(first.items())]
        if a.growth_audit_checks:
            growth_audit=load(source/SCRIPTS/'arbor_growth_audit.py','arbor_growth_audit')
            sys.modules['arbor_growth_audit']=growth_audit
            growth_tests=load(source/SCRIPTS/'test_arbor_growth_audit.py','arbor_growth_audit_unit_tests');growth_log=io.StringIO()
            checked=unittest.TextTestRunner(stream=growth_log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(growth_tests))
            (out/'growth-audit-tests.log').write_text(growth_log.getvalue(),encoding='utf-8')
            need(checked.wasSuccessful() and checked.testsRun==16 and not checked.skipped,'growth_artifact_reader_unit_tests')
            result['checks'].append({'id':'sixteen_growth_artifact_reader_guards','passed':True,'tests':16,
                'native_execution_attested':False,'model_traces_generated':False})
        if a.growth_lineage_checks:
            lineage=load(source/SCRIPTS/'arbor_growth_runtime.py','arbor_growth_runtime');sys.modules['arbor_growth_runtime']=lineage
            lineage_tests=load(source/SCRIPTS/'test_arbor_growth_runtime.py','arbor_growth_lineage_unit_tests');lineage_log=io.StringIO()
            checked=unittest.TextTestRunner(stream=lineage_log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(lineage_tests))
            (out/'growth-lineage-tests.log').write_text(lineage_log.getvalue(),encoding='utf-8')
            need(checked.wasSuccessful() and checked.testsRun==14 and not checked.skipped,'growth_lineage_unit_tests')
            foundation=json.loads(first[BASE+'protocols/'+lineage.FOUNDATIONS+'.json'])
            need(len(gate.declared_tests(foundation,'','all'))==120 and set(foundation['expected_test_ids'])==set(lineage.foundation_tests(source)),
                'growth_full_foundation_inventory')
            result['checks'].append({'id':'fourteen_lineage_role_and_native_selection_guards','passed':True,'tests':14,
                'native_foundation_checks_declared':120,'native_foundation_checks_executed':0,
                'runtime_conditions_bound':0,'neuronal_models_executed':False})
        if a.mechanism_checks:
            sys.path.insert(0,str(source/SCRIPTS))
            mechanism=load(source/SCRIPTS/'local_feedback_mechanism.py','local_feedback_mechanism')
            sys.modules['local_feedback_mechanism']=mechanism
            unit_mechanism=load(source/SCRIPTS/'test_local_feedback_mechanism.py','local_feedback_mechanism_tests');mechanism_log=io.StringIO()
            checked=unittest.TextTestRunner(stream=mechanism_log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(unit_mechanism))
            (out/'mechanism-tests.log').write_text(mechanism_log.getvalue(),encoding='utf-8')
            need(checked.wasSuccessful() and checked.testsRun==8 and not checked.skipped,'local_mechanism_analytic_tests')
            result['checks'].append({'id':'local_trace_update_analytic_identities','passed':True,'tests':8,'model_traces_generated':False})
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
        seal=runtime.h.load('transfer_runtime_source_seal',source/(SCRIPTS+'Seal-Server15Attempt.py'))
        codec=runtime.h.load('transfer_runtime_source_codec',source/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        cold=DATA/'Seals/p5-all-spans-cold-full-0a8795fa-01-analysis-01/pointer.archive.json'
        audits=[];mechanisms=[];mechanism_curves={};mechanism_parents=[]
        for span in a.parent_spans:
            version='03' if span==25 else '01'
            native=DATA/f'Seals/p5-local-span{span}-full-0a8795fa-01/pointer.archive.json'
            analysis=DATA/f'Seals/p5-local-span{span}-full-0a8795fa-01-analysis-{version}/pointer.archive.json'
            with redirect_stdout(io.StringIO()):parent=runtime.e.parent(DATA,native,analysis,cold,seal)
            need(parent['span']==span,'transfer_runtime_actual_parent_span')
            if a.mechanism_checks:
                mechanism_parents.append({'span_ms':span,'native':runtime.e.pointer_record(DATA,native,parent['native']['pointer']),
                    'analysis':runtime.e.pointer_record(DATA,analysis,parent['analysis_pointer']),
                    'registered_raw_reader':parent['reader_provenance']})
            for case in (case for case in runtime.design.ids() if case.startswith(f'span{span}_')):
                item=runtime.e.training_entry(DATA,parent,case,codec);archive=json.loads(item['archive_raw'])
                nodes=unit.audit.archive(archive,item['condition']['source_isi_s'],True)
                audits.append({'id':case,'training_complete':item['entry']['training_complete'],'training_state':item['entry']['training_state'],
                    'archive_raw_sha256':hashlib.sha256(item['archive_raw']).hexdigest(),'graph_nodes':len(nodes),
                    'native_manifest_sha256':parent['native']['pointer']['manifest']['sha256'],
                    'analysis_manifest_sha256':parent['analysis_pointer']['manifest']['sha256']})
                if a.growth_audit_checks:
                    b=archive['bindings'];receiver={'id':'r1','receiver':b['receiver'],'paths':b['paths']}
                    tree_sha=growth_audit.canonical(growth_audit.tree_model(archive))
                    receiver_sha=growth_audit.canonical(growth_audit.receiver_model(archive,receiver))
                    need(tree_sha==archive['physical_identity']['tree_sha256'] and
                        receiver_sha==archive['physical_identity']['receiver_sha256'],'growth_actual_parent_semantic_identity_reconstruction')
                    audits[-1].update(independently_reconstructed_tree_sha256=tree_sha,independently_reconstructed_receiver_sha256=receiver_sha)
                if a.mechanism_checks and item['condition']['method']!='managed':
                    accepted=next(row for row in parent['analysis']['conditions'] if row['id']==case)
                    summary,curve=mechanism.analyze_report(json.loads(item['report_raw']),item['condition'],
                        accepted['initial_ticks'],accepted['final_ticks'])
                    summary['training_report_sha256']=hashlib.sha256(item['report_raw']).hexdigest()
                    mechanisms.append(summary);mechanism_curves[case]=curve
        need(len(audits)==len(a.parent_spans)*10,'transfer_runtime_actual_P5_archive_inventory')
        result['actual_parent_archive_inspections']=audits
        result['checks'].append({'id':'read_real_M4_P5_archives_with_registered_independent_readers','passed':True,
            'archives':len(audits),'spans_ms':a.parent_spans})
        if a.growth_audit_checks:result['checks'].append({'id':'actual_P5_tree_and_receiver_identities_reconstructed_from_whole_graphs',
            'passed':True,'archives':len(audits),'native_sha256_matches':2*len(audits),'models_executed':False})
        if a.mechanism_checks:
            need(len(mechanisms)==8*len(a.parent_spans),'local_mechanism_all_local_cases_required')
            explanation={'kind':'axone_local_feedback_mechanism_analysis','schema_version':1,'analysis_complete':True,
                'scope':'posthoc event/edit journal decomposition; raw waveforms rely on the registered accepted independent P5 audits',
                'root_commit':a.root_commit,'spans_ms':a.parent_spans,'conditions':mechanisms,'parents':mechanism_parents,
                'models_executed':False,'raw_waveforms_reaudited':False,'classification_evaluated':False,
                'threshold_bootstrap_cause_isolated':False}
            (out/'mechanism-result.json').write_bytes(runtime.e.encoded(explanation))
            (out/'mechanism-curves.json').write_bytes(runtime.e.encoded(mechanism_curves))
            result['checks'].append({'id':'actual_P5_local_event_edit_decomposition','passed':True,'conditions':len(mechanisms),
                'spans_ms':a.parent_spans,'new_model_executed':False})
        after={p.relative_to(source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
        need(before==after,'transfer_runtime_source_namespace_changed')
        result.update(source_files=len(before),python_AST_files=parsed,analysis_complete=True)
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','root_commit','runtime_conditions_bound','error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
