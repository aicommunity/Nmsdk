"""Check all 317 retained Cal/Test/history/cold frames; never run a model."""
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

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\6d672d96')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--data-output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    assert socket.gethostname().upper()=='AQUA3060' and len(a.root_commit)==40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out=a.output.resolve();data_out=a.data_output.resolve()
    assert out.is_relative_to(CONTROL) and data_out.is_relative_to(DATA/'Experiments') and not out.exists() and not data_out.exists()
    out.mkdir();data_out.mkdir();state={'kind':'axone_main_evaluation_reader_preparation','schema_version':1,'complete':False,
        'models_executed':False,'new_main_native_execution_verified':False,'source_root_commit':a.root_commit,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        subprocess.run([GIT,'-C',str(ROOT),'fetch','--quiet','--no-recurse-submodules','origin','work/axone_timelearner/26-main-evaluation-audit'],check=True)
        source=out/'source';source.mkdir()
        for name in ('main_evaluation_audit.py','main_training_audit.py','Prepare-Server15MainEvaluationAudit.py'):
            raw=subprocess.run([GIT,'-C',str(ROOT),'show',a.root_commit+':'+SCRIPTS+name],check=True,capture_output=True).stdout
            ast.parse(raw,filename=name);(source/name).write_bytes(raw)
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        checker=load('main_evaluation_primary_checker',source/'main_evaluation_audit.py')
        archive_checker=load('main_evaluation_graph_checker',source/'main_training_audit.py')
        adapter_path=CONTROL/'Seal-Server15Attempt-foundation-v2.py'
        assert hashlib.sha256(adapter_path.read_bytes()).hexdigest()=='8f19dfb23e69689a91b45b2a1f2ce561acab2dfba7a764dace3a6e35671975df'
        adapter=load('main_evaluation_archive',adapter_path)
        pointer=DATA/'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
        adapter.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,verify_pointer=pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        native=json.loads(pointer.read_bytes())
        assert native['manifest']['sha256']=='e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02' and native['status']['native_checks_passed'] is True
        gate=DATA/native['attempt_relative'];runtime=json.loads((gate/'runtime.json').read_bytes());original=Path(runtime['windows_source_root'])
        protocol=json.loads((SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-P8-foundation-integration-v2.json').read_bytes())
        dependency=SCRIPTS+'Analyze-Server15CanonicalStudy.py';record=next(r for r in protocol['source_records'] if r['workspace_path']==dependency)
        assert hashlib.sha256((SDK/dependency).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==record['canonical_lf_sha256']
        codec=load('main_evaluation_primary_codec',SDK/dependency)
        folder=gate/'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128'
        study=json.loads((folder/'study.json').read_bytes());records={r['path']:r for r in study['artifacts']}
        def raw(name):return codec.payload(folder,records[name if name in records else name+'.zlib'])
        def document(name):return json.loads(raw(name))
        config=document('condition.json');corpus_raw=(original/config['corpus_workspace_path']).read_bytes()
        assert hashlib.sha256(corpus_raw).hexdigest()==config['corpus_sha256'];corpus=json.loads(corpus_raw)
        learned=document('learned-archive.json');evaluated=document('evaluation-archive.json');calibration=document('calibration.json')
        frames=[r for r in study['index'] if r['phase']!='Train']
        assert study['complete'] is True and len(frames)==317
        result=checker.audit_frames(folder,records,frames,corpus,calibration,learned['physical_identity'],evaluated['physical_identity'],
            study['evaluation_threshold'],codec,canonical,legacy_label_correction=True)
        assert result['independent_counts']=={'TP':1,'FP':7,'FN':0,'TN':249,'target_trials_with_outside_spikes':0}
        assert result['historical_counts']=={'TP':1,'FP':0,'FN':0,'TN':7,'target_trials_with_outside_spikes':0}
        assert result['actual_windows']==317 and result['actual_samples']==9510317 and result['terminal_packet_extra_test_windows']==85
        archives=[]
        case={'source_isi_s':corpus['target']['isi_s']}
        for archive,physical in [(learned,result['initial_physical']),(evaluated,result['first_test_physical'])]:
            identity={'final_identity':physical['identity'],'final_tree':physical['tree_model_identity'],'final_receiver':physical['receiver_model_identity']}
            archives.append(archive_checker.audit_archive(archive,raw('training.json'),identity,case,canonical))
        mutations=[]
        first=next(r for r in frames if r['phase']=='independent_Test');row=corpus['target'];primary=codec.payload(folder,first['trace'])
        observation=json.loads(codec.payload(folder,first['observation']));physical=json.loads(codec.payload(folder,first['physical']))
        bad_observation=copy.deepcopy(observation);bad_observation['samples'][0]['stimulus_history']=[123.]
        bad_lines=primary.splitlines(keepends=True);cells=bad_lines[1].decode().strip().split(',')
        cells[codec.FIELDS.index('lt_decision')]=str(float(cells[codec.FIELDS.index('lt_decision')])+1.);bad_lines[1]=(','.join(cells)+'\n').encode()
        bad_record=dict(first,threshold=first['threshold']+.001)
        bad_cal=copy.deepcopy(calibration);bad_cal['proposal']['foil_maximum_full']+=.001
        measured=[r for r in result['checked_windows'] if r['phase'] in ('Characterization','Candidate','Confirmation')]
        bad_order=list(frames);bad_order[-1],bad_order[-2]=bad_order[-2],bad_order[-1]
        for label,call in [
            ('false_source_history',lambda:codec.recognition(primary,bad_observation,row,canonical)),
            ('false_comparator_sample',lambda:codec.recognition(b''.join(bad_lines),observation,row,canonical)),
            ('false_sampling_threshold',lambda:codec.window_threshold_record(bad_record,physical,calibration,False)),
            ('false_measured_threshold_proposal',lambda:checker.audit_calibration(bad_cal,measured,study['evaluation_threshold'])),
            ('evaluation_reordered',lambda:checker.audit_frames(folder,records,bad_order,corpus,calibration,learned['physical_identity'],
                evaluated['physical_identity'],study['evaluation_threshold'],codec,canonical))]:
            try:call()
            except (RuntimeError,ValueError) as error:mutations.append({'name':label,'rejected':True,'reason':str(error)})
            else:raise AssertionError('bad evaluation accepted:'+label)
        acceptance=[]
        for trained in (False,True):
            for confirmed in (False,True):
                accepted=trained and confirmed
                lock={'training_complete':trained,'calibration_complete':confirmed,'classifier_accepted_before_test':accepted,'diagnostic_evaluation':not accepted}
                claims=dict(lock,source_training_complete=trained)
                assert checker.audit_acceptance(claims,lock,trained,{'confirmed':confirmed})==accepted
                claims['classifier_accepted_before_test']=not accepted
                try:checker.audit_acceptance(claims,lock,trained,{'confirmed':confirmed})
                except RuntimeError:acceptance.append({'training_complete':trained,'calibration_confirmed':confirmed,'false_claim_rejected':True})
                else:raise AssertionError('false acceptance claim admitted')
        result['archives']=archives
        detail=data_out/'analysis.json';detail.write_text(json.dumps({k:v for k,v in result.items() if k not in ('initial_physical','first_test_physical')},indent=2)+'\n',encoding='utf-8')
        state.update(complete=True,scope='All original pilot evaluation data; one declared old label correction. No new-main execution or neurophysiological condition is claimed.',
            native_manifest_sha256=native['manifest']['sha256'],actual_windows=result['actual_windows'],actual_samples=result['actual_samples'],
            independent_counts=result['independent_counts'],historical_counts=result['historical_counts'],calibration=result['calibration'],
            terminal_packet_extra_test_windows=result['terminal_packet_extra_test_windows'],cold_target_replay_all_samples_equal=True,
            old_label_corrections=result['label_corrections'],archive_checks=archives,mutation_controls=mutations,
            synthetic_acceptance_controls=acceptance,details={'path':str(detail),'bytes':detail.stat().st_size,'sha256':hashlib.sha256(detail.read_bytes()).hexdigest()})
    except Exception:state['failure']=traceback.format_exc()
    (out/'preparation.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:state.get(k) for k in ('complete','actual_windows','actual_samples','independent_counts','historical_counts','mutation_controls','failure')}))
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
