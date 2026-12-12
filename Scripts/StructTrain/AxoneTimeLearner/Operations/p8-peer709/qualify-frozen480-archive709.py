"""Actual708 binding/claim controls and sealer routing; no model replay."""
import copy
from pathlib import Path
import sys
import traceback
import unittest
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer709-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_frozen480_archive as archive
import p8_server15_cohost_resources as host
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_standalone_frozen480_archive_qualification' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['models_allowed'] is P['new_reservations_allowed'] is P['claims_change_allowed'] is False,
    'model_free_metadata_qualification')
ctx=support.PeerControl(709,Path(__file__),P,source_files=11)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-binding708/'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/frozen480-execution-bindings-v1/actual707.json'


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        claims_changed=False,whole_closed_archive_qualified=False,scientific_reading_attested=False)
    try:
        own,_=ctx.declaration();base=C/'p8-peer708-aqua3060-01'
        for name in ('verification.json','owner.json','bindings.json'):
            support.need((base/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),
                'exact_published708_'+name)
        proof=support.read(base/'verification.json')
        support.need(proof['complete'] is True and support.natural(support.read(base/'owner.json')) and
            proof['source_files_verified']==11 and proof['startup_records_verified']==16 and
            len(proof['claim_faults_rejected'])==7,'actual_closed708_binding_audit')
        support.need((base/'bindings.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG),
            'exact_Git_binding_config')
        binding=archive.bindings(base/'bindings.json');primary=Path(binding['original_primary'])
        archive.frozen_context(primary,binding);first=archive.claim_scope(primary,binding)
        actors=[host.actor(row['directory'],row['expected'],row['limits']) for row in binding['actors']]
        faults=[]
        for key,bad in [('scientific_producer_root','0'*40),('models_executed_by_binding',True),
            ('scientific_reading_attested',True),('loaded_runtime_provenance_attested',True),('runtime_fingerprint','0'*64)]:
            changed=copy.deepcopy(binding);changed[key]=bad
            try:archive.validate_binding(changed)
            except ValueError:faults.append('binding_'+key)
            else:raise ValueError('bad_binding_accepted_'+key)
        for key,bad in [('physical_execution_sha256','0'*64),('producer_root','0'*40),('execution_node','MINIPC'),
            ('Train_allowed',True),('Cal_allowed',True),('automatic_native_retry_allowed',True),('capacity_admission',{})]:
            changed=copy.deepcopy(first);changed[key]=bad
            try:archive.claim_scope(primary,binding,changed)
            except ValueError:faults.append('claim_'+key)
            else:raise ValueError('bad_claim_accepted_'+key)
        suite=unittest.defaultTestLoader.loadTestsFromName('test_archive_sealer_dispatch')
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        support.need(result.wasSuccessful() and result.testsRun==5,'new_and_legacy_sealer_dispatch_controls')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            exact_actual_binding=True,all_startup_sources_and_claim_rechecked=True,actors=actors,
            actual_metadata_faults_rejected=faults,dispatch_tests_run=result.testsRun,
            dispatch_fixtures_are_not_archive_acceptance=True,
            full_terminal_capture_publication_and_quantity_still_required=True,
            archive_contract=support.ref(OWN/'p8_frozen480_archive.py'),
            reused_capture_module=support.ref(OWN/'p8_frozen_evaluation_archive.py'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
