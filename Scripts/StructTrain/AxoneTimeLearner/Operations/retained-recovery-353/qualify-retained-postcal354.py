"""Qualify the metadata auditor against the actual immutable published corpus."""
import io
import json
import os
from pathlib import Path
import sys
import unittest

OWN=Path(r'C:\Projects\nmsdk-axone-control\retained-postcal354-source-01')
sys.dont_write_bytecode=True;sys.path.insert(0,str(OWN))
import retained_recovery353 as control

OUT=control.D/'Reviews/retained-postcal354-source-01'


def worker(b):
    own,policy=control.publication(b,OWN,__file__)
    assert policy['kind']=='axone_retained_postcal_actual_corpus_qualification_protocol'
    assert policy['expected_source_tests']==18 and policy['archive_audit_execution_allowed'] is False
    before=b.source_closure(b.SDK)
    h=b.load('postcal354_actual_lineage',b.SDK/b.SCRIPTS/'main_evaluation_lineage.py')
    gate=control.D/'NativeChecks/peer-main-b80d969b-060-01'
    source,declared=h.checked_source(dict(gate=gate,protocol=b.read(gate/'source-protocol.json')))
    assert source==b.SDK
    selector=h.read(source/(h.BASE+'P6/main-axone-evaluation-index.json'))
    case='axone_span200_c1000pf_ns_hetero_s05_b2048'
    bound=h.source_document(source,declared,selector['configurations'][case])
    corpus=h.source_document(source,declared,bound['corpus_record'])
    path=source/bound['corpus_record']['workspace_path']
    assert corpus['nominal_span_ms']==200 and corpus['frequency_hz']==20000
    os.environ['AXONE_RETAINED_REAL_CORPUS']=str(path)
    os.environ['AXONE_RETAINED_REAL_CORPUS_SHA256']=control.record(path)['sha256']
    sys.path.insert(0,str(OWN))
    module=b.load('test_retained_postcal_parent',OWN/'test_retained_postcal_parent.py')
    assert Path(module.p.__file__).resolve().parent==OWN
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
    (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
    tests=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
    assert tests==dict(tests_run=18,failures=0,errors=0,skipped=0),tests
    # Real metadata capsules catch interface mistakes that mutually consistent
    # synthetic fixtures cannot. This is not a full Native/Train seal audit.
    old,recipe=b.publication()
    codec=b.load('postcal354_actual_codec',old['dependencies']['codec']['path'])
    graphs=b.load('postcal354_actual_graphs',b.SDK/b.SCRIPTS/'main_training_audit.py')
    checks=[]
    for row in recipe['cases']:
        try:
            folder=control.D/'NativeChecks'/f"peer-main-b80d969b-{row['ordinal']:03d}-01"/'native-gate/native/AxoneMainEvaluation'/row['case_id']
            study=b.read(folder/'study.json');records=study['artifacts']
            def raw(name):return codec.payload(folder,module.p.artifact(records,name))
            def document(name):return json.loads(raw(name))
            record=row['analysis_result'];assert control.record(record['path'])=={k:record[k] for k in ('bytes','sha256')}
            partial=b.read(record['path']);physical=document('test0-physical.json');corpus=document('corpus.json')
            archive=document('evaluation-archive.json')
            result=module.p.audit_documents(document('condition.json'),corpus,study,document('imported-identity.json'),
                document('pre-test-lock.json'),archive,document('calibration.json'),partial,physical,records,
                b.canonical,codec.snapshot_threshold(physical['receiver_model_identity']))
            graph=dict(final_identity=physical['identity'],final_tree=physical['tree_model_identity'],
                       final_receiver=physical['receiver_model_identity'])
            graphs.audit_archive(archive,raw('source-training.json'),graph,dict(source_isi_s=corpus['target']['isi_s']),b.canonical)
            checks.append(dict(ordinal=row['ordinal'],case_id=row['case_id'],metadata_checks_passed=True,
                whole_native_seals_reverified=False,p7_parent_admitted=False))
        except Exception:
            checks.append(dict(ordinal=row['ordinal'],case_id=row['case_id'],metadata_checks_passed=False,error=b.traceback.format_exc()))
    b.save(OUT/'metadata-preflight.json',dict(kind='axone_actual_retained_metadata_preflight',cases=checks,
        complete=all(row['metadata_checks_passed'] for row in checks),full_native_archive_audit=False,
        models_executed=False,numeric_trace_audit_repeated=False,p7_parent_admitted=False))
    assert len(checks)==10 and all(row['metadata_checks_passed'] for row in checks)
    assert b.source_closure(b.SDK)==before
    b.save(OUT/'verification.json',dict(kind='axone_retained_postcal_actual_corpus_source_qualification',
        complete=True,producer_root=own['root_commit'],tests=tests,actual_published_corpus=dict(path=str(path),**control.record(path)),
        published_corpus_record=bound['corpus_record'],actual_nominal_span_ms=corpus['nominal_span_ms'],
        actual_absent_span_ms_preserved='span_ms' not in corpus,actual_metadata_capsules_checked=10,
        whole_native_archive_seals_reverified=False,compiled_sdk_unchanged=True,
        models_executed=False,numeric_trace_audit_repeated=False,full_native_archive_audit_executed=False,p7_parent_admitted=False))
    return 0


def main():
    b=control.base()
    if sys.argv[1:]==['--worker']:return worker(b)
    assert not sys.argv[1:]
    own=control.read(OWN/'source.json');assert control.record(__file__)==own['entry_record']
    return control.run_owned(b,Path(__file__),control.C/'retained-postcal354-owner-01',OUT,
        control.D/'Reviews/retained-postcal354-source-job-01',memory=1024**3,wall=1800,maximum_bytes=16*1024**2)


if __name__=='__main__':raise SystemExit(main())
