"""Independently audit the complete external-graph probe fixture from closed primary traces."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)

def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def module(path,expected,name):
    require(sha(path)==expected,'axone_probe_analysis_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','auditor','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','auditor-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'axon_probe_analysis_archive')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_axone_probe_analysis_required')
    output.mkdir(parents=True)
    result={'kind':'axone_external_probe_analysis','schema_version':1,'analysis_complete':False,
            'scientific_verdict':None,'model_executed':False,'training':False,'full_P2_accepted':False,
            'producer_sha256':sha(Path(__file__)),'auditor_sha256':sha(args.auditor)}
    try:
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.gate_pointer);status=pointer['status']
        require(status['role']=='native' and status['validity']=='valid' and status['native_checks_passed'] is True and
                status['process_closure']=='bound_windows_job_closed' and status['process_evidence']['runtime_provenance']=='loaded_files_captured' and
                status['process_evidence']['cooperative_capture']=='completed','full_closed_captured_axone_probe_gate_required')
        gate=data/pointer['attempt_relative'];runtime=read(gate/'runtime.json');protocol=read(gate/'source-protocol.json');verdict=read(gate/'result.json')
        expected={'axone_external_probe_contract':10,'axone_native_readout_v2_contract':17,'axone_network_archive_contract':47,
                  'axone_learned_readout_contract':58,'axone_threshold_calibration_contract':63}
        require(protocol['kind'] in expected and verdict['expected_cases']==expected[protocol['kind']] and
                len(protocol['expected_test_ids'])==expected[protocol['kind']],
                'full_external_probe_inventory_required')
        source=Path(runtime['windows_source_root']).resolve(strict=True);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
        require(source_closure(source)==runtime['source_closure'],'axone_probe_sdk_changed')
        auditor=module(args.auditor,args.auditor_sha256,'axon_full_external_measurement_auditor')
        folder=gate/'native-gate/native/AxoneNativeProbe'
        names={name.split('.',1)[1] for name in protocol['expected_test_ids'] if name.startswith('AxoneNativeProbeCheck.')}
        require(len(names)==10,'ten_training_probe_regressions_required')
        captures=sorted(path for name in names for path in (folder/name).glob('*.csv'))
        require(len(captures)==5,'five_declared_complete_primary_captures_required')
        rows=[];trials=set();revisions={}
        for index,primary in enumerate(captures):
            metadata=primary.with_suffix('.json');value=read(metadata);packet=value['evidence']
            require(value['kind']=='axone_external_probe_check' and value['capture_complete'] is True and value['packet_preserved'] is True,
                    'external_probe_physical_packet_incomplete')
            require(value['source_onset_ticks']==[20,180] and len(value['terminal_onset_ticks'])==2 and
                    all(len(events)==2 for events in value['terminal_onset_ticks']),'external_probe_packet_event_inventory')
            identity=value['identity'];revision=canonical_model_sha256(identity);prepared=packet['prepared']
            require(prepared['base_model_revision']==prepared['effective_model_revision']==revision,'external_probe_combined_identity_mismatch')
            snapshots={}
            for key,revision_key in (('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
                if key in value:
                    snapshot=value[key]
                    require(snapshot['valid'] is True and snapshot['diagnostics']==[] and
                            snapshot['sha256']==canonical_model_sha256(snapshot['model'])==identity[revision_key],
                            'external_probe_typed_snapshot_mismatch')
                    snapshots[key]=snapshot['sha256']
            revisions.setdefault(primary.parent.name,set()).add(revision)
            admission=value['integration_admission'];require(admission['valid'] is True and admission['reason']=='' and admission['channels'] and
                all(math.isfinite(c['maximum_step_gain']) and 0<=c['maximum_step_gain']<2 and
                    math.isfinite(c['conductance_bound']) and c['conductance_bound']>=0 for c in admission['channels']),
                'external_probe_channel_admission_invalid')
            projection=output/f'projection{index}.csv';samples=[]
            with primary.open(encoding='utf-8',newline='') as stream,projection.open('x',encoding='utf-8',newline='') as target:
                reader=csv.DictReader(stream)
                require(reader.fieldnames==['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output'],'external_probe_raw_columns')
                writer=csv.writer(target);writer.writerow(['time','stimulus','soma0','soma1'])
                for row in reader:
                    require(int(row['tick'])==len(samples) and all(math.isfinite(float(v)) for v in row.values()),'external_probe_nonfinite_or_duplicate_tick')
                    require(abs(float(row['time'])-len(samples)/2000)<=1e-12,'external_probe_primary_clock')
                    writer.writerow([row[name] for name in ('time','source','soma1','soma2')]);samples.append(row)
            require(len(samples)==601,'external_probe_primary_window')
            for column,expected in [('source',[20,180]),*zip(('path1','path2'),value['terminal_onset_ticks'])]:
                actual=[];high=False
                for tick,row in enumerate(samples):
                    level=float(row[column]);require(level in (0.,1.),'external_probe_nonbinary_terminal_or_source')
                    if level>.5 and not high:actual.append(tick)
                    high=level>.5
                require(actual==expected and not high,'external_probe_raw_event_mismatch_or_censoring')
            audit=auditor.audit_axone_probe(packet,projection)
            require(audit['valid_observation'] is True and audit['trace_checked'] is True and audit['evaluation_verdict'] is None,'external_probe_shared_audit_failed')
            spec=packet['observation']['specification'];key=(spec['run_id'],spec['trial_id']);require(key not in trials,'external_probe_reused_trial');trials.add(key)
            rows.append({'primary_relative':primary.relative_to(gate).as_posix(),'primary_sha256':sha(primary),
                         'metadata_sha256':sha(metadata),'run_id':key[0],'trial_id':key[1],
                         'model_revision':revision,'samples':601,'actual_full_packet_checked':True,'shared_wave_audit_passed':True,
                         'typed_snapshot_sha256':snapshots})
        result['primary_trials']=rows
        require(set(revisions)=={'CapturesCompletePacketsAndMeasuredWavesWithoutRoutingOrOwnershipEdits',
                                'FreshPhysicalVerificationRejectsUnsynchronizedSelectedResponses'} and
                all(len(values)==1 for values in revisions.values()),'external_probe_revision_changed_within_fixture')
        invalid=[]
        for metadata in sorted(path for name in names for path in (folder/name).glob('*.json')):
            value=read(metadata)
            if value.get('kind')!='axone_external_probe_check' or value['evidence']['observation']['valid'] is True:continue
            require(value['training'] is False and value['scientific_verdict'] is None,'external_probe_invalid_claim')
            invalid.append({'metadata_relative':metadata.relative_to(gate).as_posix(),'sha256':sha(metadata),
                            'observation_reasons':value['evidence']['observation']['reasons']})
        require(len(invalid)==8,'eight_declared_invalid_observations_required')
        diagnostic=read(folder/'FreshPhysicalVerificationRejectsUnsynchronizedSelectedResponses/final_diagnostic.json')
        require(diagnostic['exact'] is False and len(diagnostic['residuals'])==2,'external_probe_negative_fresh_certificate_required')
        result.update(analysis_complete=True,full_native_cases=verdict['expected_cases'],audited_training_probe_cases=10,
            primary_trials=rows,invalid_observations=invalid,
            fresh_diagnostic_exact=False,input_manifest_sha256=pointer['manifest']['sha256'],
            fixture_revisions={name:sorted(values) for name,values in revisions.items()},
            fixture_identity_scope='Each test registers its own named neuron and LT class images. Identity must match within each physical fixture; class-dependent hashes across distinct fixtures are not asserted equal.',
            identity_scope='Combined revisions are independently regenerated. Embedded full typed tree/receiver snapshots, when present, are also hashed and linked; older captures without them retain the narrower combined-hash scope. Separate readout fixtures are outside this training-probe analysis.',
            scope='Full physical observation fixture and negative fresh verification, not training, classification or global nonlinear stability.')
    except BaseException as error:result['error']=str(error);result['traceback']=traceback.format_exc()
    write(output/'result.json',result)
    print(json.dumps({'analysis_complete':result['analysis_complete'],'primary_trials':len(result.get('primary_trials',[])), 'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
