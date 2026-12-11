"""Retire only two exact idle metadata readers before a corrected successor.

No Native, scientific parent, claims, allocations or old source files change.
The qualified fence resumes a target on any pre-termination refusal.
"""
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer644-source-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('retirement644_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_idle_reader_dispatch_repair' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['claims_change_allowed'] is P['allocations_change_allowed'] is False and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite628_scope')
ctx=support.PeerControl(644,Path(__file__),P,source_files=7)
TARGETS=[dict(stage=633,pid=13072,creation_filetime='134414873871406129',
    job='Local\\AxoneWorker-53c1d22a-060a-4c5c-a669-aec796e0d544',root='1230ba81b4baea4c6ae0650689e3b557bb4020ca',
    output='p8-whole-span480-TrainCal633-reading-01',memory_bytes=4*1024**3,maximum_wall_seconds=172800)]

def worker():
    state=dict(complete=False,finished=False,Native_stopped=False,claims_changed=False,allocations_changed=False,retirements=[])
    try:
        own,_=ctx.declaration()
        failed=C/'p8-peer642-aqua3060-01'
        value=support.read(failed/'verification.json');closed=support.read(failed/'owner.json')
        support.need(value['complete'] is False and value['models_executed'] is value['new_reservations_created'] is False and
            'p8_peer_store_relocation_explicit_original_root' in value['error'] and closed['returncode']==1 and
            closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and
            closed['process_times']['creation_filetime']=='134414907580906759' and
            closed['process_times']['exit_filetime']=='134414910551793861','actual_closed642_string_API_failure')
        import windows_metadata_fence as fence
        import p8_server15_cohost_resources as actors
        for target in TARGETS:
            old=C/f'p8-peer{target["stage"]}-source-01';out=C/f'p8-peer{target["stage"]}-aqua3060-01';job=out/'owned-job'
            source=support.read(old/'source.json');protocol=support.read(old/'protocol.json')
            support.need(source['root_commit']==target['root'] and protocol['Native_allowed'] is False and
                protocol['new_claims_allowed'] is protocol['new_reservations_allowed'] is False,'exact_model_free_original_reader')
            for row in source['files']:
                support.need((old/row['name']).read_bytes()==ctx.blob(old/'git-receiver',target['root'],row['workspace_path']),
                    'every_original_reader_Git_source_byte')
            support.need(support.record(source['entry_record']['path'])==
                {k:source['entry_record'][k] for k in ('bytes','sha256')},'actual_unchanged_reader_entry')
            def documents():
                support.need(not (job/'result.json').exists(),'reader_already_terminal_do_not_terminate')
                expected={k:target[k] for k in ('pid','creation_filetime','job')}
                limits={k:target[k] for k in ('memory_bytes','maximum_wall_seconds')};limits['maximum_processes']=16
                observed=actors.actor(job,expected,limits)
                support.need(observed['state']=='running','exact_original_reader_still_running')
                output=D/'Reviews'/target['output']
                support.need(output.is_dir() and not any(p.is_dir() for p in output.iterdir()),'idle_reader_no_case_started')
                # Both readers are waiting for cases; no metadata computation
                # or Native descendant is allowed at this retirement point.
                support.need((output/'waiting-for-existing-publication.json').is_file() and
                    not (output/'actual-closed-archive-status.json').exists() and not (output/'quantity-settlement.json').exists() and
                    not (output/'verification.json').exists(),'original633_still_pre_archive_and_pre_quantity')
                support.need(not (D/'NativeChecks/p8-traincal583-n14-span480-r01-seq-01/publication590/closed-publication.json').exists(),
                    'original480_publication_not_yet_started_reading')
                support.need(not (output/'cohort-reader-result.json').exists() and
                    not (output/'frozen-reader-result.json').exists(),'no_terminal_reading_to_replace')
                return dict(original_source_root=target['root'],original_actor=observed,
                    idle_output=str(output),no_case_reading_started=True,Native_allowed=False,
                    claims_modified=False,allocations_modified=False)
            receipt=fence.fence(target['pid'],target['creation_filetime'],sys.executable,documents)
            support.save(ctx.out/f'reader{target["stage"]}-retirement.json',receipt)
            state['retirements'].append(dict(stage=target['stage'],receipt=support.ref(ctx.out/f'reader{target["stage"]}-retirement.json')))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
