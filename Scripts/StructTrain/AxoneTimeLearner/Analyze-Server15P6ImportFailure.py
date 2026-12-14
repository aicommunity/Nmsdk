"""Read the closed failed P6 group; preserve primary data and every claim."""
import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
import xml.etree.ElementTree as ET

ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
ROOT='da0e2350bad3766eef2d2d7a580d4944b3498038'
PREFIX='P6AllSpansLocalM4/AxoneLocalM4Evaluation.ImportsCalibratesAndEvaluatesEveryDeclaredOutcome/'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'


def need(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(Path(path).read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True;need(socket.gethostname().upper()=='AQUA3060','p6_import_review_server15_only')
    sdk=Path(r'C:\Projects\nmsdk-axone-sdks')/ROOT[:8]
    seal=module('p6_failed_import_archive',sdk/(SCRIPTS+'Seal-Server15Attempt.py'))
    codec=module('p6_failed_import_codec',sdk/(SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
    data,_,_=seal.root_identity(a.data_root,ARCHIVE);output=a.output.resolve()
    need(output.is_relative_to(data/'Reviews')and not output.exists(),'p6_import_review_fresh_scope')
    def verified(name):
        path=data/'Seals'/name/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=path,maximum_bytes=64*1024**3,maximum_files=1000000))
        ptr=read(path);return ptr,data/ptr['attempt_relative']
    gp,folder=verified('local-p6-native-da0e2350-span25-01');group=read(folder/'result.json')
    need(gp['status']['analysis_complete']is False and group['finished']is True and group['root_commit']==ROOT and
        group['native_group_complete']is False and group['all_owned_worker_jobs_closed']is True and len(group['cases'])==10,
        'p6_import_review_closed_negative_group_required')
    closed=read(folder/'group-run.json');need(closed['all_owned_worker_jobs_closed']is True,'p6_import_review_outer_closure')
    rows=[]
    for case,entry in sorted(group['cases'].items()):
        pointer,gate=verified(entry['attempt_id']);result=read(gate/'result.json');process=read(gate/'native-gate/process/result.json')
        need(pointer['status']['native_checks_passed']is False and result['source_commit']==ROOT and result['expected_cases']==1 and
            result['selected_test_id']==PREFIX+case and process['all_processes_closed']is True and process['validity']=='valid'and
            process['runtime_provenance']=='loaded_files_captured'and process['cooperative_capture']=='completed'and
            process['job_pids_after_main_signal']==[],'p6_import_review_native_scope_or_closure')
        tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==PREFIX+case,'p6_import_review_selected_test')
        failures=[f.get('message','')for f in tests[0].findall('failure')];need(failures,'p6_import_review_failure_required')
        artifacts=gate/'native-gate/native/AxoneAllSpansLocalM4Evaluation'/case
        traces=[x for x in artifacts.rglob('*')if x.is_file()and(x.name.endswith('.csv')or x.name.endswith('.csv.zlib'))]
        need(not traces,'p6_import_review_found_signal_window_requires_separate_audit')
        row=dict(case_id=case,native_manifest_sha256=pointer['manifest']['sha256'],failures=failures,
            completed_signal_windows=0,native_process_closed=True,calculate_start_established=False,
            execution_status='failed; no accepted calibration or Test')
        if(artifacts/'study.json').exists():
            study=read(artifacts/'study.json');records={r['path']:r for r in study['artifacts']}
            required=('imported-identity.json.zlib','source-archive.json.zlib')
            if all(name in records for name in required):
                imported=read_payload=json.loads(codec.payload(artifacts,records[required[0]]))
                archive=json.loads(codec.payload(artifacts,records[required[1]]));expected=archive['physical_identity']
                same={key:imported[key]==expected[key]for key in ('tree_sha256','receiver_sha256')}
                row.update(physical_identity_hashes_equal=same,source_tree_sha256=expected['tree_sha256'],
                    imported_tree_sha256=imported['tree_sha256'],source_receiver_sha256=expected['receiver_sha256'],
                    imported_receiver_sha256=imported['receiver_sha256'])
        rows.append(row)
    value=dict(kind='axone_local_evaluation_import_failure_review',schema_version=1,analysis_complete=True,
        scope='technical postmortem of closed negative archives; no scientific verdict or new execution',
        source_root_commit=ROOT,producer_sha256=sha(Path(__file__).read_bytes()),models_executed_by_review=False,
        p5_retrained=False,primary_data_or_claims_modified=False,standard_analysis_seal_created=False,
        source_group_manifest_sha256=gp['manifest']['sha256'],cases=rows,native_cases=10,
        completed_signal_windows=0,accepted_calibration_or_test_cases=0,
        matching_captured_identity_cases=sum(all(r.get('physical_identity_hashes_equal',{}).values())and
            bool(r.get('physical_identity_hashes_equal'))for r in rows),
        seh_case_ids=[r['case_id']for r in rows if any('0xc0000005'in f for f in r['failures'])],
        calculate_start_for_seh='not established; do not infer no partial calculation from missing complete windows',scientific_verdict=None)
    output.mkdir(parents=True);(output/'result.json').write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:value[k]for k in ('analysis_complete','native_cases','matching_captured_identity_cases','seh_case_ids','completed_signal_windows')}));return 0


if __name__=='__main__':raise SystemExit(main())
