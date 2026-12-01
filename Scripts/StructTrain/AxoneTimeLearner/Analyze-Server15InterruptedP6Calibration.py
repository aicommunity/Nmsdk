"""Audit complete Cal in the closed d72d40bf negative archive; never execute models."""
import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys
import traceback
import xml.etree.ElementTree as ET

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\d72d40bf')
ROOT='d72d40bffe136ff4abfa7475309703d501ab0d88'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def need(value,reason):
    if not value:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):return json.loads(path.read_bytes())
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def packets(samples,key):
    result=[];onset=None
    for tick,row in enumerate(samples):
        need(row[key] in (0.,1.),'nonbinary_physical_event')
        if row[key]==1. and onset is None:onset=tick
        if row[key]==0. and onset is not None:
            result.append(dict(onset_tick=onset,end_tick=tick,peak=1,right_censored=False));onset=None
    if onset is not None:result.append(dict(onset_tick=onset,end_tick=len(samples)-1,peak=1,right_censored=True))
    return result


def analyze(output):
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    output=output.resolve();need(output.parent==DATA/'Experiments' and not output.exists(),'fresh_interrupted_cal_analysis');output.mkdir()
    result=dict(kind='axone_interrupted_p6_calibration_analysis',schema_version=1,analysis_complete=False,
        model_executed=False,new_training=False,classification_evaluated=False,failed_native_accepted=False,
        scientific_verdict=None,producer_sha256=sha(Path(__file__).read_bytes()),cases=[])
    try:
        sys.path.insert(0,str(SDK));sys.path.insert(0,str(SDK/SCRIPTS))
        import all_span_local_evaluation as e
        import main_evaluation_lineage as h
        seal=load('interrupted_cal_archive',SDK/SCRIPTS/'Seal-Server15Attempt.py')
        codec=load('interrupted_cal_frames',SDK/SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        checker=load('interrupted_cal_selection',SDK/SCRIPTS/'main_evaluation_audit.py')
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        seal.root_identity(DATA,ARCHIVE);parent=None;source_checked=False;dependencies={};mutations=0

        def verify(path):
            with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id=ARCHIVE,
                verify_pointer=path,maximum_bytes=64*1024**3,maximum_files=1000000))
            return read(path)

        for number in range(20,30):
            pointer_path=DATA/'Seals'/f'alme-d72d40bf-{number:03d}-01'/'pointer.archive.json'
            pointer=verify(pointer_path);status=pointer['status'];gate=h.member(DATA,pointer['attempt_relative'])
            need(status['role']=='native' and status['complete'] is True and status['native_checks_passed'] is False
                and status['validity']=='valid' and status['process_closure']=='bound_windows_job_closed'
                and status['process_evidence']['runtime_provenance']=='loaded_files_captured'
                and status['process_evidence']['cooperative_capture']=='completed','closed_captured_negative_native_required')
            verdict=read(gate/'result.json');protocol=read(gate/'source-protocol.json');runtime=read(gate/'runtime.json')
            case_id=verdict['selected_test_id'].rsplit('/',1)[-1]
            need(case_id.startswith('span25_') and protocol['protocol_id']=='P6-all-spans-local-m4-evaluation-v3'
                and verdict['expected_cases']==1 and runtime['source_closure']['root']['head']==ROOT,'exact_failed_execution_required')
            failures=list(ET.parse(gate/'native-gate/native.xml').iter('failure'))
            need(len(failures)==1,'one_native_failure_required')
            native=dict(gate=gate,protocol=protocol)
            if not source_checked:
                source,declared=h.checked_source(native);need(source==SDK,'exact_frozen_source_required');source_checked=True
            else:
                need(read(gate/'runtime.json')['source_closure']==runtime_reference and protocol['source_records']==declared_records,
                     'all_cases_same_source_profile')
            runtime_reference=runtime['source_closure'];declared_records=protocol['source_records']
            folder=gate/'native-gate/native/AxoneAllSpansLocalM4Evaluation'/case_id;study=read(folder/'study.json')
            artifacts={r['path']:r for r in study['artifacts']}
            need(len(artifacts)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*artifacts}
                and study['complete'] is False and not study.get('classification_evaluated',False),'negative_study_inventory_or_scope')
            def payload(name):
                keys=[n for n in (name,name+'.zlib') if n in artifacts];need(len(keys)==1,'missing_payload:'+name)
                return codec.payload(folder,artifacts[keys[0]])
            # Validate every stored payload, including any last partial-phase files.
            for record in artifacts.values():codec.payload(folder,record)
            traces=sorted(p for p in artifacts if p.endswith('.csv.zlib'))
            if number in (22,27):
                need(study['failure']=='bad allocation' and 'bad allocation' in failures[0].get('message','')
                    and len(traces)==44 and 'calibration.json.zlib' not in artifacts,'partial_managed_outcome_changed')
                result['cases'].append(dict(case_id=case_id,complete_calibration=False,calibration_reuse_verified=False,
                    native_manifest_sha256=pointer['manifest']['sha256'],written_windows=44,failure='bad allocation'))
                continue
            need(study['failure']=='invalid_axone_lineage: parent_training_analysis_sha256'
                and study['failure'] in failures[0].get('message','') and len(traces)==17,'exact_post_cal_lineage_failure_required')
            config=json.loads(payload('condition.json'));inputs=json.loads(payload('training-inputs.json'));corpus=json.loads(payload('corpus.json'))
            index=read(source/(e.RUNTIME+'conditions.json'));expected=h.source_document(source,declared,index['configurations'][case_id])
            checked=e.runtime_configuration(source,expected,declared)
            need(config==expected and inputs==checked['inputs'] and corpus==checked['corpus'],'executed_source_inputs_changed')
            if parent is None:
                parent=e.parent(DATA,h.member(DATA,inputs['native_pointer_relative']),h.member(DATA,inputs['analysis_pointer_relative']),
                    h.member(DATA,inputs['cold_analysis_pointer']['archive_relative']),seal)
            need(parent['span']==25 and inputs['native_manifest_sha256']==parent['native']['pointer']['manifest']['sha256']
                and inputs['analysis_manifest_sha256']==parent['analysis_pointer']['manifest']['sha256'],'original_p5_lineage_required')
            actual=e.training_entry(DATA,parent,case_id,codec)
            need(payload('source-archive.json')==actual['archive_raw'] and payload('source-training.json')==actual['report_raw']
                and actual['entry'] in inputs['cases'],'original_p5_model_required')
            archive=json.loads(actual['archive_raw']);imported=json.loads(payload('imported-identity.json'))
            need(imported==archive['physical_identity'],'imported_model_changed')
            calibration=json.loads(payload('calibration.json'));rows=[corpus['target'],*corpus['calibration_foils']]
            measured=[];previous=None;windows=[];baseline=None
            for ordinal,row in enumerate(rows):
                name=f'cal{ordinal}';trace=artifacts[name+'.csv.zlib'];observation=json.loads(payload(name+'-observation.json'))
                physical=json.loads(payload(name+'-physical.json'));identity=physical['identity']
                raw=codec.payload(folder,trace);value,samples=codec.recognition(raw,observation,row,canonical)
                need(identity==imported and observation['model_before']==canonical(identity),'calibration_changed_imported_physics')
                need(physical['source_events']==packets(samples,'source') and
                    len(physical['terminal_events'])==4,'calibration_physical_source_events_changed')
                for channel,events in enumerate(physical['terminal_events'],1):
                    need(events==packets(samples,f'path{channel}'),'calibration_physical_terminal_events_changed')
                need(physical['neuron_events']==packets(samples,'neuron_output'),'calibration_neuron_events_changed')
                for key,digest in [('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')]:
                    typed=physical[key]
                    need(typed['valid'] is True and typed['diagnostics']==[] and canonical(typed['model'])==typed['sha256']==identity[digest]
                        and typed==physical[key+'_after'],'calibration_physical_snapshot_changed')
                need(codec.snapshot_threshold(physical['receiver_model_identity'])==1.,'characterization_not_at_original_threshold')
                protected=codec.protected_receiver(physical['receiver_model_identity'])
                if baseline is None:baseline=protected
                need(protected==baseline and ((previous is None and observation['begin']==0.) or
                     (previous is not None and codec.equal(observation['begin'],previous+1/20000))),'calibration_clock_or_receiver_changed')
                previous=observation['end'];journal=calibration['external_observation_index'][ordinal]
                need(journal==dict(id=name,purpose='Characterization',threshold=1,observation_sha256=canonical(observation)),
                     'calibration_external_journal_changed')
                value.update(id=name,phase='Characterization',threshold=1.);measured.append(value)
                windows.append(dict(id=name,corpus_id=row['id'],trace=trace,observation=artifacts[name+'-observation.json.zlib'],
                    physical=artifacts[name+'-physical.json.zlib']))
                if mutations==0:
                    changed=dict(observation,model_after='changed')
                    try:codec.recognition(raw,changed,row,canonical)
                    except RuntimeError:mutations+=1
                    else:raise RuntimeError('changed_model_was_accepted')
            verdict_cal=checker.audit_calibration(calibration,measured,1.)
            need(verdict_cal['state']=='NoMeasuredGap' and verdict_cal['confirmed'] is False,'complete_no_gap_calibration_required')
            if mutations==1:
                changed=dict(calibration,proposal=dict(calibration['proposal'],lower_bound=-1))
                try:checker.audit_calibration(changed,measured,1.)
                except RuntimeError:mutations+=1
                else:raise RuntimeError('changed_threshold_proposal_was_accepted')
            case=dict(case_id=case_id,span_ms=25,complete_calibration=True,calibration_reuse_verified=True,
                native_pointer_relative=pointer_path.relative_to(DATA).as_posix(),native_manifest_sha256=pointer['manifest']['sha256'],
                parent_native_manifest_sha256=inputs['native_manifest_sha256'],parent_analysis_manifest_sha256=inputs['analysis_manifest_sha256'],
                calibration=verdict_cal,windows=17,samples=17*30001,classification_evaluated=False,
                imported_identity=imported,calibration_report_raw_sha256=sha(payload('calibration.json')),
                original_condition_sha256=sha(payload('condition.json')),corpus_sha256=sha(payload('corpus.json')))
            (output/(case_id+'.json')).write_text(json.dumps(dict(case,window_records=windows),indent=2)+'\n')
            result['cases'].append(case)
            verify(pointer_path)
        h.checked_source(native)
        for module in list(sys.modules.values()):
            name=getattr(module,'__file__',None)
            if name:
                path=Path(name).resolve()
                if path.is_relative_to(SDK):dependencies[path.relative_to(SDK).as_posix()]=sha(path.read_bytes())
        need(len(result['cases'])==10 and sum(c['calibration_reuse_verified'] for c in result['cases'])==8
            and mutations==2,'complete_interrupted_cal_inventory')
        result.update(analysis_complete=True,complete_calibrations=8,partial_managed_calibrations=2,
            verified_complete_windows=136,verified_complete_samples=136*30001,mutation_checks_passed=mutations,reader_dependencies=dependencies)
    except Exception:result['error']=traceback.format_exc()
    (output/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:result.get(k)for k in ('analysis_complete','complete_calibrations','partial_managed_calibrations','error')}))
    return 0 if result['analysis_complete']else 1


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    raise SystemExit(analyze(p.parse_args().output))
