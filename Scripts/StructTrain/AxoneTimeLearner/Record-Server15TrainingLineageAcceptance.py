"""Record actual engineering evidence; not an M4 classification reader."""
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
import xml.etree.ElementTree as ET

DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\a08a37e9')
ID='training-lineage-a08a37e9-01'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
TESTS=['ExternalJournalPreservesEveryTraceDecisionAndArchiveLineage',
       'SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation']


def need(value,reason):
    if not value:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):return json.loads(path.read_bytes())


def main(output):
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    need(output.parent.resolve()==Path(r'C:\Projects\nmsdk-axone-control') and not output.exists(),'fresh_control_receipt_required')
    spec=importlib.util.spec_from_file_location('lineage_engineering_seal',SDK/SCRIPTS/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    pointer_path=DATA/'Seals'/ID/'pointer.archive.json'
    with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        verify_pointer=pointer_path,maximum_bytes=64*1024**3,maximum_files=1000000))
    pointer=read(pointer_path);status=pointer['status'];gate=DATA/pointer['attempt_relative']
    need(status['native_checks_passed'] is True and status['process_closure']=='bound_windows_job_closed'
        and status['process_evidence']['runtime_provenance']=='loaded_files_captured','actual_closed_native_checks_required')
    tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
    need(len(tests)==2 and {t.get('name')for t in tests}==set(TESTS) and
        all(t.get('status')=='run' and t.get('result')=='completed' and not list(t.iter('failure'))
            and not list(t.iter('skipped')) for t in tests),'exact_two_engineering_cases_required')
    sys.path.insert(0,str(SDK))
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    runtime=read(gate/'runtime.json')
    need(source_closure(SDK)==runtime['source_closure'] and
        runtime['source_closure']['root']['head']=='a08a37e916d8f899f86e66faa23abd04e2c6578a',
        'exact_acceptance_source_required')
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    case=gate/'native-gate/native/AxoneManagedTraining'/TESTS[0]
    full=read(case/'retained-calibration.json');external=read(case/'external-calibration.json')
    need(full['actual_presentations']==external['actual_presentations']==9 and full['calibration_complete'] is True
        and external['calibration_complete'] is True,'complete_real_calibration_required')
    normalized=dict(full);journal=[]
    for row in full['journal']:
        value=dict(row);value['observation_sha256']=canonical(value.pop('observation'));journal.append(value)
    normalized['journal']=journal;need(normalized==external,'calibration_decisions_or_metadata_changed')
    traces=[]
    for number in range(9):
        name=f'calibration-probe{number}.csv';first=(case/('retained-'+name)).read_bytes();second=(case/('external-'+name)).read_bytes()
        need(first==second and len(first.splitlines())==602,'all_actual_calibration_samples_must_match')
        traces.append(dict(window=number,sha256=sha(first),samples=601))
    archive=read(case/'evaluation-archive.json');unsigned=dict(archive);digest=unsigned.pop('sha256')
    need(canonical(unsigned)==digest and archive['training_attested'] is False and archive['dynamic_checkpoint'] is False
        and archive['lineage_role']=='external_reference_only'
        and archive['lineage']['parent_training_manifest_sha256']=='a'*64
        and archive['lineage']['parent_training_analysis_sha256']=='b'*64
        and archive['lineage']['source_input_fingerprint_sha256']=='c'*64
        and 'training_exact' not in archive['lineage'],'strict_external_archive_lineage_required')
    receipt=dict(kind='axone_training_lineage_sdk_engineering_receipt',schema_version=1,
        analysis_complete=True,model_executed_by_recorder=False,classification_evaluated=False,
        main_M4_evaluation_performed=False,engineering_M=2,native_cases=2,
        matched_calibration_window_pairs=9,samples_per_window=601,all_calibration_samples_equal=True,
        all_calibration_decisions_equal=True,threshold=external['expected_current_threshold'],
        strict_parent_lineage_roundtrip_and_rejections_checked_by_native_test=True,
        archive_pointer=pointer,trace_pairs=traces,producer_sha256=sha(Path(__file__).read_bytes()),
        canonical_reader_sha256=sha((SDK/'Scripts/StructTrain/TimeLearner/model_identity.py').read_bytes()),scientific_verdict=None)
    output.write_bytes((json.dumps(receipt,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps({k:receipt[k]for k in ['native_cases','matched_calibration_window_pairs','all_calibration_samples_equal']}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    main(p.parse_args().output)
