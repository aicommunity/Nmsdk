"""Test the new reader on closed Train data; never start a neural model."""
from __future__ import annotations
import argparse
import ast
import copy
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\6d672d96')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def git(repo,*args):
    p=subprocess.run([GIT,'-C',str(repo),*args],capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace'))
    return p.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--test-output',required=True,type=Path)
    a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060' and len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out=a.output.resolve();tests=a.test_output.resolve()
    assert out.is_relative_to(CONTROL) and tests.is_relative_to(DATA/'Experiments') and not out.exists() and not tests.exists()
    out.mkdir();tests.mkdir();state={'kind':'axone_main_training_reader_preparation','schema_version':1,
        'complete':False,'models_executed':False,'native_execution_verified':False,
        'main_condition_training_executed':False,'source_root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        branch='work/axone_timelearner/24-main-training-audit'
        git(ROOT,'fetch','--no-recurse-submodules','origin',branch)
        source=out/'source';source.mkdir()
        for name in ('main_training_audit.py','Prepare-Server15MainTrainingAudit.py','Analyze-Server15MainTraining.py'):
            raw=git(ROOT,'show',a.root_commit+':'+SCRIPTS+name);ast.parse(raw,filename=name);(source/name).write_bytes(raw)
        sys.path.insert(0,str(SDK));audit=load('main_training_reader',source/'main_training_audit.py')
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        from Scripts.StructTrain.TimeLearner import native_evidence as evidence
        adapter_path=CONTROL/'Seal-Server15Attempt-foundation-v2.py'
        assert hashlib.sha256(adapter_path.read_bytes()).hexdigest()=='8f19dfb23e69689a91b45b2a1f2ce561acab2dfba7a764dace3a6e35671975df'
        adapter=load('main_reader_archive',adapter_path)
        pointer=DATA/'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
        adapter.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        native=json.loads(pointer.read_bytes())
        assert native['manifest']['sha256']=='e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02'
        declaration=json.loads((SDK/('Bin/'+BASE+'protocols/P2-P8-foundation-integration-v2.json')).read_bytes())
        helper_path=SDK/(SCRIPTS+'Analyze-Server15CanonicalStudy.py')
        record=next(r for r in declaration['source_records'] if r['workspace_path']==SCRIPTS+helper_path.name)
        assert hashlib.sha256(helper_path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==record['canonical_lf_sha256']
        helper=load('main_reader_payload',helper_path)
        folder=DATA/native['attempt_relative']/'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128'
        study=json.loads((folder/'study.json').read_bytes());records={r['path']:r for r in study['artifacts']}
        assert study['complete'] is True and native['status']['native_checks_passed'] is True
        def raw(name):return helper.payload(folder,records[name if name in records else name+'.zlib'])
        report=json.loads(raw('training.json'));condition=json.loads(raw('condition.json'))
        projected=tests/'primary-projection';projected.mkdir();comparison=tests/'comparison';comparison.mkdir()
        train=[r for r in study['index'] if r['phase']=='Train'];negative=False
        for i,r in enumerate(train):
            assert r['id']==f'train{i}'
            value=json.loads(helper.payload(folder,r['evidence']));value['kind']='axone_managed_native_probe'
            negative=not(value['packet_preserved'] and value['evidence']['observation']['valid'])
            (projected/f'probe{i}.json').write_text(json.dumps(value)+'\n',encoding='utf-8')
            primary=helper.payload(folder,r['trace'])
            rows=list(csv.DictReader(primary.decode('utf-8').splitlines()))
            fields=[n for n in helper.FIELDS if n not in ('lt_decision','lt_output')]
            with (projected/f'probe{i}.csv').open('x',encoding='utf-8',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows({k:row[k] for k in fields} for row in rows)
        projected_report=dict(report,physical_negative_observation=negative,saved_trials=len(train))
        (projected/'attempt.json').write_text(json.dumps(projected_report)+'\n',encoding='utf-8')
        case={'scope':'accepted_canonical_regression','id':report['run_id'],'frequency_hz':20000,
            'maximum_presentations':128,'maximum_synapses':128,'maximum_delay_ticks':12000,
            'normalization':'synapse_count','minimum_resistance':report['minimum_resistance'],'maximum_resistance':report['maximum_resistance'],
            'initial_delay_ticks':[40]*4,'initial_delay_seconds':[.002]*4,'source_isi_s':report['source_isi_s'],
            'expected_source_ticks':[11,94,261,511],'receiver':{'channel_capacity_f':25e-12},'tolerances':[0.,.01,.0001]}
        result=audit.audit_case(projected,case,comparison,evidence,canonical)
        assert result['presentations']==result['completed_observations']==14 and result['exact'] is True and result['state']=='Exact'
        archive=audit.audit_archive(json.loads(raw('learned-archive.json')),raw('training.json'),result,case,canonical)
        reference=DATA/'NativeChecks/common-conditions-full-89d084b1-01/native-gate/native/AxoneReceiverKernel/independent_c25pf/receiver-archive.json'
        assert hashlib.sha256(reference.read_bytes()).hexdigest()=='577c04fa3014f970f7c7e23d7aa1e4e64bd6303ab8be85d43b43a5459572b726'
        state['receiver_reference']=audit.audit_receiver_reference(json.loads(reference.read_bytes()),result,canonical)
        state['closed_pilot_regression']={k:v for k,v in result.items() if k not in ('trials','initial_receiver','final_tree','final_receiver','final_identity')}
        state['closed_pilot_archive']=archive
        # Meaningful negative controls alter semantic claims and rehash them,
        # rather than testing only that a stale digest is noticed.
        archive_mutations=[]
        learned=json.loads(raw('learned-archive.json'))
        for label,edit in [('wrong_final_physics',lambda v:v['physical_identity'].__setitem__('tree_sha256','0'*64)),
                           ('wrong_lineage',lambda v:v['lineage'].__setitem__('training_report_sha256','0'*64))]:
            changed=copy.deepcopy(learned);edit(changed);changed['sha256']=canonical({k:v for k,v in changed.items() if k!='sha256'})
            try:audit.audit_archive(changed,raw('training.json'),result,case,canonical)
            except RuntimeError as error:archive_mutations.append({'name':label,'rejected':True,'reason':str(error)})
            else:raise AssertionError('changed archive accepted')
        changed_reference=json.loads(reference.read_bytes())
        node=next(n for n in changed_reference['graph']['identity']['model']['nodes'] if n['path']=='$.Dendrite1_1.ExcSynapse1')
        node['parameters']['Resistance']['data']['value']=audit.struct.pack('>d',43e6).hex()
        changed_reference['graph']['identity']['sha256']=canonical(changed_reference['graph']['identity']['model'])
        changed_reference['sha256']=canonical({k:v for k,v in changed_reference.items() if k!='sha256'})
        try:audit.audit_receiver_reference(changed_reference,result,canonical)
        except RuntimeError as error:archive_mutations.append({'name':'changed_reference_resistance','rejected':True,'reason':str(error)})
        else:raise AssertionError('changed receiver reference accepted')
        state['semantic_archive_mutations']=archive_mutations
        bad_report=copy.deepcopy(projected_report);bad_report['actual_presentations']-=1
        (projected/'attempt.json').write_text(json.dumps(bad_report)+'\n',encoding='utf-8')
        try:audit.audit_case(projected,case,comparison,evidence,canonical)
        except RuntimeError as error:state['counter_mutation']={'rejected':True,'reason':str(error)}
        else:raise AssertionError('false actual count accepted')
        finally:(projected/'attempt.json').write_text(json.dumps(projected_report)+'\n',encoding='utf-8')
        # All 260 domains are source fixtures, never executable native evidence.
        bin_commit=git(ROOT,'ls-tree',a.root_commit,'Bin').decode().split()[2]
        git(ROOT/'Bin','fetch','--no-recurse-submodules','origin',branch)
        names=git(ROOT/'Bin','ls-tree','-r','--name-only',bin_commit,'--',BASE+'P4/main-axone-training-source-v1').decode().splitlines()
        corpus_cache={};counts={'ns':0,'rs':0};mutants=[];rs_mutants=[]
        for name in names:
            config=json.loads(git(ROOT/'Bin','show',bin_commit+':'+name))
            def declared(record):
                relative=record['workspace_path'][4:]
                if relative not in corpus_cache:corpus_cache[relative]=git(ROOT/'Bin','show',bin_commit+':'+relative)
                content=corpus_cache[relative].replace(b'\r\n',b'\n')
                assert len(content)==record['canonical_lf_bytes'] and hashlib.sha256(content).hexdigest()==record['canonical_lf_sha256']
                return json.loads(content)
            inp=declared(config['source_condition_record']);corpus=declared(config['corpus_record'])
            try:audit.main_domain(config,inp,corpus)
            except RuntimeError:pass
            else:raise AssertionError('unbound prototype admitted')
            synthetic=copy.deepcopy(config);synthetic.update(kind='axone_main_training_configuration',runtime_execution_allowed=True)
            audit.main_domain(synthetic,inp,corpus);counts[inp['normalization']]+=1
            if inp['normalization']=='rs' and not rs_mutants:
                altered=copy.deepcopy(synthetic);altered['limits']['minimum_resistance_ohm']=86e6
                try:audit.main_domain(altered,inp,corpus)
                except RuntimeError as error:rs_mutants.append({'mutation':'rs_range','rejected':True,'reason':str(error)})
                else:raise AssertionError('changed Rs range accepted')
                altered_input=copy.deepcopy(inp);altered_input['training']['amplitude_relative_tolerance']=.01
                try:audit.main_domain(synthetic,altered_input,corpus)
                except RuntimeError as error:rs_mutants.append({'mutation':'pilot_relative_tolerance_in_main','rejected':True,'reason':str(error)})
                else:raise AssertionError('main accepted old relative tolerance')
            if len(mutants)<4:
                for key,change in [('delay',lambda c:c['limits'].__setitem__('maximum_delay_ticks',12000)),
                    ('normalizer',lambda c:c['limits'].__setitem__('maximum_synapses',17))]:
                    altered=copy.deepcopy(synthetic);change(altered)
                    try:audit.main_domain(altered,inp,corpus)
                    except RuntimeError:mutants.append({'case':inp['id'],'mutation':key,'rejected':True})
                    else:raise AssertionError('changed main domain accepted')
        assert counts=={'ns':130,'rs':130} and len(mutants)==4 and len(rs_mutants)==2
        state['source_domain_fixtures']={'domains':260,'normalizers':counts,'unbound_prototypes_rejected':260,
            'synthetic_binding_scope':'domain validation only; no executable configurations published','mutation_controls':mutants+rs_mutants}
        api=load('main_training_analysis_cli',source/'Analyze-Server15MainTraining.py')
        rejected=tests/'wrong-real-gate';rc=api.analyze(DATA,pointer,ARCHIVE,adapter,rejected)
        wrong_gate=json.loads((rejected/'analysis.json').read_bytes())
        assert rc==1 and wrong_gate['analysis_complete'] is False and 'main_training_wrong_gate_scope' in wrong_gate['error']
        state['wrong_real_native_gate_rejected']=True
        state['complete']=True
    except Exception:state['failure']=traceback.format_exc()
    (out/'preparation.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:state.get(k) for k in ('complete','closed_pilot_regression','closed_pilot_archive','source_domain_fixtures','failure')}))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
