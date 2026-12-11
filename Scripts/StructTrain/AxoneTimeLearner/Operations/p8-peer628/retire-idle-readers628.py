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
OWN=C/'p8-peer628-source-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('retirement628_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_idle_reader_dispatch_repair' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['claims_change_allowed'] is P['allocations_change_allowed'] is False and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite628_scope')
ctx=support.PeerControl(628,Path(__file__),P,source_files=7)
TARGETS=[dict(stage=608,pid=5280,creation_filetime='134414714850759620',
    job='Local\\AxoneWorker-c7376247-9c24-497b-b583-ef2fc75c0b58',root='28351d1e7ad1afd553fa1270125f8ec37ef7b8d2',
    output='p8-full-cohort608-reading-01',memory_bytes=2*1024**3,maximum_wall_seconds=172800),
    dict(stage=627,pid=13036,creation_filetime='134414853673652268',
    job='Local\\AxoneWorker-19225bbc-2110-4e1b-965c-00f46cc15833',root='33b01fb0f50d97c417e8d478c147ad18308fa5bf',
    output='p8-full-frozen-evaluation627-reading-01',memory_bytes=4*1024**3,maximum_wall_seconds=216000)]


def worker():
    state=dict(complete=False,finished=False,Native_stopped=False,claims_changed=False,allocations_changed=False,retirements=[])
    try:
        own,_=ctx.declaration()
        qualification=P['dispatch_qualification'];qualified=Path(qualification['directory'])
        support.need(support.record(qualified/'verification.json')==qualification['proof'] and
            support.record(qualified/'owner.json')==qualification['owner'] and
            support.read(qualified/'verification.json')['complete'] is True and
            support.read(qualified/'verification.json')['tests_run']==9 and support.natural(support.read(qualified/'owner.json')),
            'closed_nine_check_dispatch_qualification')
        import windows_metadata_fence as fence
        import p8_server15_cohost_resources as actors
        for target in TARGETS:
            old=C/f'p8-peer{target["stage"]}-source-01';out=C/f'p8-peer{target["stage"]}-aqua3060-01';job=out/'owned-job'
            source=support.read(old/'source.json');protocol=support.read(old/'protocol.json')
            support.need(source['root_commit']==target['root'] and protocol['Native_allowed'] is False and
                protocol['new_claims_allowed'] is protocol['new_tickets_allowed'] is False,'exact_model_free_original_reader')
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
