"""Check real accepted span25 lineage and adversarial metadata on .15 only."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import socket
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import all_span_local_evaluation as binding
import p5_reader_registration as registry


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();h=binding.h
    h.need(socket.gethostname().upper()=='AQUA3060','reader_registration_server15_required')
    control=Path(r'C:\Projects\nmsdk-axone-control').resolve(strict=True)
    output=a.output.resolve();h.need(output.is_relative_to(control) and not output.exists(),'fresh_reader_check_output_required')
    output.parent.mkdir(parents=True,exist_ok=True)
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    native=data/'Seals/p5-local-span25-full-0a8795fa-01/pointer.archive.json'
    analysis=data/'Seals/p5-local-span25-full-0a8795fa-01-analysis-03/pointer.archive.json'
    cold=data/'Seals/p5-all-spans-cold-full-0a8795fa-01-analysis-01/pointer.archive.json'
    seal=h.load('registered_reader_seal',control/'Seal-Server15Attempt-arbor-attachment-v1.py')
    parent=binding.parent(data,native,analysis,cold,seal)
    h.need(parent['reader_provenance']['kind']=='registered_p5_history_cache_reader','actual_repaired_parent_not_accepted')
    checks=[{'id':'actual_sealed_span25_parent_accepted_with_native_and_cold_lineage','passed':True}]
    original=parent['analysis'];source=parent['source'];folder=parent['analysis_folder'];pointer_sha=binding.record(native)['sha256']
    with tempfile.TemporaryDirectory(prefix='p5-reader-fixtures-',dir=output.parent) as tmp:
        fixture=Path(tmp).resolve(strict=True);h.need(fixture.is_relative_to(control),'reader_fixture_escape')
        for label in ('unknown_reader_revision','borrowed_reader_commit','changed_native_revision','borrowed_parent_pointer',
                      'unknown_history_scope','changed_native_fingerprint','missing_mutation_proof','false_source_coverage',
                      'false_teacher_coverage','changed_actual_reader_copy','changed_actual_controller_copy','claimed_old_sdk_reader'):
            case=fixture/label;case.mkdir()
            for name in ('analysis-producer.py','controller-producer.ps1','reader-registration.json'):
                shutil.copyfile(folder/name,case/name)
            value=deepcopy(original);closure=deepcopy(value['source_closure']);registration=h.read(case/'reader-registration.json')
            if label=='unknown_reader_revision':value['producer_sha256']='0'*64
            elif label=='borrowed_reader_commit':value['reader_source_commit']='0'*40
            elif label=='changed_native_revision':closure['root']['head']='0'*40
            elif label=='borrowed_parent_pointer':registration['native_pointer_sha256']='0'*64
            elif label=='unknown_history_scope':value['history_cache_semantics']['scope']='cumulative_history'
            elif label=='changed_native_fingerprint':value['history_cache_semantics']['code_records'][next(iter(registry.LEGACY_SOURCES))]='0'*64
            elif label=='missing_mutation_proof':value['mutation_checks'].pop()
            elif label=='false_source_coverage':value['history_cache_semantics']['source_rows_validated']-=1
            elif label=='false_teacher_coverage':value['history_cache_semantics']['teacher_rows_validated']-=1
            elif label=='changed_actual_reader_copy':(case/'analysis-producer.py').write_bytes(b'changed actual reader\n')
            elif label=='changed_actual_controller_copy':(case/'controller-producer.ps1').write_bytes(b'changed controller\n')
            elif label=='claimed_old_sdk_reader':value['producer_sha256']=registry.sha((source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalM4Study.py').read_bytes())
            (case/'reader-registration.json').write_text(json.dumps(registration),encoding='utf-8')
            try:registry.validate_reader_provenance(value,case,source,closure,pointer_sha)
            except RuntimeError as error:checks.append({'id':'reject_'+label,'passed':True,'reason':str(error)})
            else:raise RuntimeError('reader_registration_mutation_accepted:'+label)
        legacy=fixture/'legacy';legacy.mkdir()
        value={'producer_sha256':registry.sha((source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LocalM4Study.py').read_bytes())}
        h.need(registry.validate_reader_provenance(value,legacy,source,{},pointer_sha)['kind']=='frozen_sdk_reader','legacy_reader_rule_removed')
        checks.append({'id':'historical_exact_sdk_reader_rule_retained_unit_fixture','passed':True})
    result={'kind':'axone_p5_registered_reader_lineage_check','schema_version':1,'analysis_complete':True,
        'models_executed':False,'actual_parent_span_ms':25,'other_four_real_parent_audits_checked':False,
        'native_pointer_sha256':pointer_sha,'analysis_pointer_sha256':binding.record(analysis)['sha256'],
        'reader_provenance':parent['reader_provenance'],'checks':checks,'fixture_directory_removed':True}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'analysis_complete':True,'checks':len(checks),'actual_parent_span_ms':25,'models_executed':False}))


if __name__=='__main__':main()
