"""Exercise explicit axonal evidence admission using actual C++ traces and corruptions."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import unittest

def require(value,reason):
    if not value:raise RuntimeError(reason)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def suite(auditor,packet,trace,output):
    class AxoneEvidenceChecks(unittest.TestCase):
        def reject(self,value):
            with self.assertRaises(auditor.EvidenceError):auditor.audit_axone_probe(value,trace)
        def test_actual_primary_projection(self):
            value=auditor.audit_axone_probe(packet,trace);self.assertTrue(value['valid_observation']);self.assertTrue(value['trace_checked']);self.assertIsNone(value['evaluation_verdict'])
        def test_owner_bound_entry_point_rejects_axonal_family(self):
            with self.assertRaises(auditor.EvidenceError):auditor.audit_probe(packet,trace)
        def test_axonal_entry_point_rejects_classic_relabelling(self):
            value=copy.deepcopy(packet);value['prepared']['routing']='classic_burst';self.reject(value)
        def test_axonal_family_requires_assigned_burst_waves(self):
            value=copy.deepcopy(packet)
            for spec in (value['requested_specification'],value['observation']['specification']):spec['peak_selection']='isolated_window'
            self.reject(value)
        def test_missing_wave_cannot_establish_measurement(self):
            value=copy.deepcopy(packet);value['observation']['burst_assignments'][0]['waves'].pop(0);self.reject(value)
        def test_later_wave_cannot_replace_selected_peak(self):
            value=copy.deepcopy(packet);peak=value['observation']['peaks'][0];wave=value['observation']['burst_assignments'][0]['waves'][-1]
            for key in ('amplitude','raw_potential','time','plateau_end'):peak[key]=wave[key]
            self.reject(value)
        def test_changed_effective_revision_is_rejected(self):
            value=copy.deepcopy(packet);value['prepared']['effective_model_revision']='changed';self.reject(value)
        def test_missing_preparation_request_is_rejected(self):
            value=copy.deepcopy(packet);value['requested_specification']=None;self.reject(value)
        def test_duplicate_primary_sample_is_rejected(self):
            rows=trace.read_text(encoding='utf-8').splitlines();bad=output/'duplicate_sample.csv'
            bad.write_text('\n'.join([rows[0],rows[1],*rows[1:]])+'\n',encoding='utf-8')
            with self.assertRaises(auditor.EvidenceError):auditor.audit_axone_probe(packet,bad)
        def test_unknown_spike_count_cannot_become_zero(self):
            value=copy.deepcopy(packet);value['observation']['spike_count']=0;self.reject(value)
        def test_unobserved_stimulus_time_is_rejected(self):
            value=copy.deepcopy(packet);event=value['observation']['stimuli'][0];event['time']+=.0015;event['relative_to_trial_start']+=.0015;self.reject(value)
    return unittest.defaultTestLoader.loadTestsFromTestCase(AxoneEvidenceChecks)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','protocol','auditor','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','auditor-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.auditor)==args.auditor_sha256,'declared_axonal_auditor_changed')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'evidence_check_adapter_changed')
    spec=importlib.util.spec_from_file_location('axon_evidence_check_archive',args.archive_adapter);adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    require(not args.output.exists() and args.output.resolve().is_relative_to(data/'Experiments'),'fresh_server_evidence_check_output_required')
    args.output.mkdir(parents=True);result={'kind':'axone_probe_evidence_checks','schema_version':1,'analysis_complete':False,
        'scientific_verdict':None,'model_executed':False,'training':False,'producer_sha256':sha(Path(__file__)),'auditor_sha256':sha(args.auditor)}
    try:
        protocol=json.loads(args.protocol.read_bytes())
        require(protocol['kind']=='axone_probe_evidence_check_contract' and protocol['expected_tests']==11,'declared_evidence_checks_required')
        paths={'Scripts/StructTrain/AxoneTimeLearner/Test-Server15AxoneProbeEvidence.py':Path(__file__),
               'Scripts/StructTrain/TimeLearner/native_evidence.py':args.auditor}
        require({r['workspace_path'] for r in protocol['source_records']}==set(paths),'evidence_check_source_inventory')
        for record in protocol['source_records']:
            payload=paths[record['workspace_path']].read_bytes().replace(b'\r\n',b'\n')
            require(len(payload)==record['canonical_lf_bytes'] and hashlib.sha256(payload).hexdigest()==record['canonical_lf_sha256'],'evidence_check_source_changed')
        adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=args.gate_pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=json.loads(args.gate_pointer.read_bytes());status=pointer['status']
        require(status['role']=='native' and status['process_closure']=='bound_windows_job_closed' and status['process_evidence']['runtime_provenance']=='loaded_files_captured','closed_captured_native_input_required')
        native_directory=data/pointer['attempt_relative']/'native-gate/native/AxoneNativeProbe'
        spec=importlib.util.spec_from_file_location('axon_measurement_auditor',args.auditor);auditor=importlib.util.module_from_spec(spec);spec.loader.exec_module(auditor)
        inputs=[]
        for metadata in sorted(native_directory.rglob('*.json')):
            trace=metadata.with_suffix('.csv')
            if not trace.is_file():continue
            value=json.loads(metadata.read_bytes());packet=value.get('evidence',{})
            if value.get('kind')=='axone_external_probe_check' and (packet.get('observation') or {}).get('valid') is True:inputs.append((metadata,trace,packet))
        require(bool(inputs),'actual_valid_native_axonal_observation_required')
        metadata,primary,packet=inputs[0];projection=args.output/'primary_projection.csv'
        with primary.open(encoding='utf-8',newline='') as stream,projection.open('x',encoding='utf-8',newline='') as target:
            reader=csv.DictReader(stream);require(reader.fieldnames==['tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output'],'unexpected_native_axonal_trace')
            writer=csv.writer(target);writer.writerow(['time','stimulus','soma0','soma1'])
            for row in reader:writer.writerow([row[name] for name in ('time','source','soma1','soma2')])
        log=io.StringIO();checks=unittest.TextTestRunner(stream=log,verbosity=2).run(suite(auditor,packet,projection,args.output))
        (args.output/'checks.log').write_text(log.getvalue(),encoding='utf-8')
        result.update(analysis_complete=checks.wasSuccessful() and checks.testsRun==11,tests_run=checks.testsRun,failures=len(checks.failures),errors=len(checks.errors),
            input_metadata=str(metadata),input_metadata_sha256=sha(metadata),input_primary=str(primary),input_primary_sha256=sha(primary),projection_sha256=sha(projection),
            input_archive_manifest_sha256=pointer['manifest']['sha256'],protocol_sha256=sha(args.protocol),input_gate_assertion_status=status['assertion_status'],
            claim_scope='Eleven admission/corruption checks against an actual C++ measured waveform. The CSV projection copies selected primary columns exactly; it is not an additional model run or acceptance of the whole native gate.')
    except BaseException as error:result['error']=str(error)
    with (args.output/'result.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'tests_run':result.get('tests_run'),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
