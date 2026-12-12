"""Read retained740 traces despite cleanup refusal; no execution or claim reset."""
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer743-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_retained740_trace_reading743' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_reservations_allowed')),'read_only743')
ctx=support.PeerControl(743,Path(__file__),P,source_files=9)
OUT=D/'Reviews/p8-conduction743-retained-reading-01';PRIMARY=D/'Reviews/p8-conduction740-first-reference-01'
def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,cleanup_accepted=False,
        new_claims_created=False,quantity_settled=False,causal_localization_attested=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        controller=C/'p8-peer740-aqua3060-01'
        owner=support.read(controller/'owner.json');native=support.read(PRIMARY/'native-gate/process/result.json')
        for closed,created in ((owner,'134415289060772133'),(native,'134415289553898288')):
            support.need(closed['returncode']==1 and closed['validity']=='valid' and closed['all_processes_closed'] is True and
                closed['descendants_terminated'] is False and closed['process_times']['creation_filetime']==created,'same_closed_failed740')
        source=C/'p8-peer740-source-01';descriptor=support.read(source/'source.json')
        support.need(descriptor['root_commit']=='3dcd8cc0613aa16e397292505e6414c902afe50d' and len(descriptor['files'])==5,'original740_source')
        for row in descriptor['files']:support.need(support.record(source/row['name'])=={k:row[k] for k in ('bytes','sha256')},'original_source_bytes')
        support.need((source/'run-conduction-D1-740.py').read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer740/run-conduction-D1-740.py'),'Git_pinned_original_execution')
        before,total=transport.inventory(PRIMARY,512*1024**2,10000)
        support.save(OUT/'closed-primary-inventory.json',before)
        import p8_cohort_independent_reading as loader
        context=C/'p8-reader607-context-frozen-01';proof=support.read(context/'verification.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
            support.natural(support.read(context/'owner.json')),'qualified607_context')
        loader.load_reader_context(context/'modules',proof['records'])
        from p8_scientific_artifact_reading import Study
        from p8_scientific_dense_reading import read_window
        import p8_conduction_passive_reading as passive
        original=D/'NativeChecks/p8-local596-n8-span50-r01-hetero-teacher-plastic-01/native-gate/native/P8ScientificTrainCal'
        baseline=Study(original);current=Study(PRIMARY/'native-gate/native/P8ConductionPassiveDiagnostic')
        support.need(current.summary['complete'] is False and current.summary['reason']==
            'invalid_axone_arbor_source: explicit quiescent Reset required','retained_cleanup_refusal_not_success')
        old=baseline.json('train0.json');new=current.json('train0.json')
        condition=current.json('case.json');support.need(condition==baseline.json('case.json'),'same_original_case')
        ticks=condition['training_binding']['receiver_targets'][0]['original_row']['expected_source_ticks']
        readings=[read_window(study.root,window['traces'],['R01'],ticks) for study,window in ((baseline,old),(current,new))]
        header=['tick','time','source']+['R01_terminal'+str(n) for n in range(4)]+['R01_soma'+str(n) for n in range(4)]+[
            'R01_lt_input','R01_output','R01_lt_output','R01_lt_potential']
        dense=passive.compare_scalars(original,old['traces']['dense'],current.root,new['traces']['dense'],header)
        feedback=passive.compare_scalars(original,old['traces']['feedback'],current.root,new['traces']['feedback'],
            ['tick','time','feedback_origin','feedback0','feedback1','feedback2','feedback3'])
        fault=passive.compare_scalars(current.root,new['traces']['dense'],current.root,new['traces']['dense'],header,perturb_current=(0,7))
        support.need(fault['differing_scalars']==1,'one_ULP_detected')
        fingerprints_equal=baseline.json('initial-fingerprints.json')==current.json('initial-fingerprints.json')
        equivalent=dense['differing_scalars']==feedback['differing_scalars']==0 and fingerprints_equal and readings[0]['receivers']==readings[1]['receivers']
        support.save(OUT/'comparison.json',dict(complete=True,dense=dense,feedback=feedback,one_ULP_fault=fault,
            initial_fingerprints_equal=fingerprints_equal,baseline_numerical_equivalence_for_recorded_window=equivalent,
            cleanup_accepted=False,whole_D1_execution_accepted=False))
        detail=passive.read_intermediate(current.root,current.json('intermediate-trace.json'),current.json('passive-sites.json'),new['traces']['dense'])
        detail['interpretable_against_baseline']=equivalent
        transport.save(OUT/'intermediate-reading.json',detail,maximum=64*1024**2)
        support.save(OUT/'study-byte-reading.json',current.remaining_bytes())
        support.need(transport.inventory(PRIMARY,512*1024**2,10000)[0]==before and
            all(support.record(context/'modules'/name)==row for name,row in proof['records'].items()),'primary_and_context_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],baseline_numerical_equivalence_for_recorded_window=equivalent,
            dense_scalars_compared=dense['scalars'],feedback_scalars_compared=feedback['scalars'],intermediate_sites=len(detail['sites']),
            count_changing_sites=detail['count_changing_sites'],whole_D1_execution_accepted=False,
            comparison=support.ref(OUT/'comparison.json'),intermediate_reading=support.ref(OUT/'intermediate-reading.json'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())