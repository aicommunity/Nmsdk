"""Exercise the Evaluation Store relocation adapter on accepted peer data.

Audits sealed Store accounting/paths, not new Evaluation sample semantics.
No model, new primary, threshold, claim, reservation or archive rewrite.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer621-source-01'
spec=importlib.util.spec_from_file_location('P8_relocation621_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_Evaluation_store_relocation_qualification' and P['schema_version']==1 and
    P['node']=='AQUA3060' and P['Native_allowed'] is P['models_allowed'] is P['new_claims_allowed'] is
    P['new_tickets_allowed'] is P['primary_rewrite_allowed'] is False and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite621_scope')
ctx=support.PeerControl(621,Path(__file__),P,source_files=8)


def need(condition,reason):
    if not condition:raise ValueError('p8_relocation621_'+reason)


def checked_json(path,reference):
    need(support.record(path)=={k:reference[k] for k in ('bytes','sha256')},'exact_accepted_metadata')
    return support.read(path)


def worker():
    result=dict(complete=False,finished=False,Native_executed=False,models_executed=False,
        new_claims_created=False,new_reservations_created=False,primary_rewritten=False,
        whole_Evaluation_data_read=False)
    try:
        own,_=ctx.declaration();sys.path.insert(0,str(OWN))
        import p8_cohort_independent_reading as context_reader
        inventory=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],P['reader_inventory_workspace']))
        frozen=C/'p8-reader607-context-frozen-01'
        need(support.record(frozen/'verification.json')==P['frozen607_proof'] and
            support.read(frozen/'verification.json')['complete'] is True,'exact_original_frozen_reader_context')
        records={r['name']:{k:r[k] for k in ('bytes','sha256')} for r in inventory['files']}
        context_reader.load_reader_context(frozen/'modules',records)
        import p8_scientific_evaluation_reading as evaluation
        from p8_scientific_artifact_reading import Study
        scopes=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],P['parent_scopes_workspace']))
        scope=next(r for r in scopes['cases'] if r['span_ms']==50)
        proof=checked_json(D/scope['review_relative']/'verification.json',scope['reader_proof'])
        need(proof['complete'] is proof['whole_TrainCal_semantics_read'] is True,'accepted_original_whole_TrainCal')
        pointer=checked_json(proof['pointer']['path'],proof['pointer'])
        manifest=checked_json(D/pointer['manifest_relative'],pointer['manifest'])
        primary=D/scope['attempt_relative'];transport_path=primary/'peer-transport542.json'
        transport=checked_json(transport_path,manifest['files']['peer-transport542.json'])
        origin=str(Path(transport['origin'])/'native-gate/native/P8ScientificCalStore')
        store=primary/'native-gate/native/P8ScientificCalStore'
        study=Study(primary/'native-gate/native/P8ScientificTrainCal')
        report=study.json('calibration-store.json')
        expected={r['window_reference']:(r['phase'],r['ordinal']) for r in report['declarations']}
        positive=evaluation.audit_final_store(store,report,expected,original_root=origin)
        need(positive['complete'] is positive['explicit_relocation'] is True and
            positive['original_report_rewritten'] is False,'real_transported_store_positive')
        faults=[]
        for label in ('no_explicit_origin','wrong_origin','missing_expected_window','dishonest_written_bytes'):
            changed=copy.deepcopy(report);wanted=dict(expected);original=origin
            if label=='no_explicit_origin':original=None
            elif label=='wrong_origin':original=origin+'-wrong'
            elif label=='missing_expected_window':wanted.pop(next(iter(wanted)))
            else:changed['written_bytes']+=1
            try:evaluation.audit_final_store(store,changed,wanted,original_root=original)
            except ValueError:faults.append(label)
            else:raise ValueError('p8_relocation621_incorrect_store_accepted_'+label)
        need(support.record(transport_path)==manifest['files']['peer-transport542.json'],'origin_binding_unchanged')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_accepted_case=scope['attempt_relative'],actual_relocated_store=positive,
            negative_controls_rejected=faults,report_root_before=report['root'],report_root_after=study.json('calibration-store.json')['root'],
            original_report_bytes_and_all_relocated_members_audited=True,
            full_new_Evaluation_and_closed_provenance_still_required=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
