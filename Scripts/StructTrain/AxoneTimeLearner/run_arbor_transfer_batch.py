"""Serial P8 transfer matrix, retaining actual independent audits of all P5 outcomes."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
from datetime import datetime,timezone
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
from types import SimpleNamespace
import traceback
import uuid
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_arbor_transfer_case as case
from main_capacity import record
from windows_owned_worker import _Windows,exited_process_times

t=case.t;h=t.h;CONTROL=Path(r'C:\Projects\nmsdk-axone-control');META=128*1024**2
MUTATIONS={'same_missing_last_sample_in_all_three','same_wrong_clock_in_all_three','same_wrong_source_in_all_three',
    'one_ULP_joint_waveform_change','event_metadata_disagrees_with_samples','self_consistent_archive_with_wrong_training_lineage'}


def ordered(ids):
    values=list(ids);h.need(len(values)==len(set(values)) and set(values)<=set(t.design.ids()),'arbor_batch_known_unique_ids')
    return [value for value in t.design.ids() if value in set(values)]


def attempt(index,root,condition_id):
    h.need(condition_id in index['configurations'],'arbor_batch_unknown_condition')
    return f'atx-{root[:8]}-{sorted(index["configurations"]).index(condition_id):03d}-01'


def checked_analysis(result,condition_id,root,native,binding):
    h.need(result.get('kind')=='axone_trained_arbor_transfer_analysis' and result.get('analysis_complete') is True and
        result.get('native_execution_verified') is True and result.get('model_executed') is False and
        result.get('classification_evaluated') is False and result.get('condition_id')==condition_id and
        result.get('source_closure',{}).get('root',{}).get('head')==root,'arbor_batch_analysis_scope')
    h.need(result.get('windows')==3 and result.get('samples')==90003 and result.get('signal_values')==990033 and
        result.get('all_three_raw_recordings_bytewise_equal') is True,'arbor_batch_three_complete_windows')
    h.need(result.get('native_manifest_sha256')==native['manifest']['sha256'] and
        result.get('training_complete') is binding['training_complete'] and result.get('training_state')==binding['training_state'] and
        result.get('parent_native_manifest_sha256')==binding['native_pointer']['manifest_sha256'] and
        result.get('parent_analysis_manifest_sha256')==binding['analysis_pointer']['manifest_sha256'],'arbor_batch_parent_lineage')
    mutations=result.get('mutation_checks',[])
    h.need(len(mutations)==6 and {r['id'] for r in mutations}==MUTATIONS and all(r['rejected'] is True for r in mutations),
        'arbor_batch_six_actual_data_mutations')


def completed(c,condition_id,root):
    identity=attempt(c.index,root,condition_id);primary=c.data/'Experiments'/('dispatch-'+identity)
    folders=[primary,*sorted((c.data/'Experiments').glob('dispatch-'+identity+'-audit-*'),reverse=True)]
    for folder in folders:
        pointer_path=c.data/'Seals'/folder.name/'pointer.archive.json'
        if not pointer_path.exists():continue
        pointer=h.read(pointer_path)
        if pointer['status'].get('analysis_complete') is not True:continue
        pointer=h.verified_pointer(c.data,pointer_path,c.seal,False);state=h.read(h.member(c.data,pointer['attempt_relative'])/'result.json')
        h.need(pointer['attempt_relative']=='Experiments/'+folder.name and state.get('kind')=='axone_trained_arbor_transfer_dispatch' and
            state.get('condition_id')==condition_id and state.get('root_commit')==root and state.get('attempt_id')==identity and
            all(state.get(key) is True for key in ('analysis_complete','complete','finished','native_process_closure_verified',
                'analysis_worker_closed','independent_transfer_analysis_complete')),'arbor_batch_dispatch_scope')
        native_path=c.data/'Seals'/identity/'pointer.archive.json'
        native=h.verified_pointer(c.data,native_path,c.seal,True);gate=h.member(c.data,native['attempt_relative'])
        verdict=h.read(gate/'result.json');recipe=h.read(gate/'source-protocol.json')
        h.need(native['attempt_relative']=='NativeChecks/'+identity and verdict['expected_cases']==1 and
            verdict['selected_test_id']==t.TEST_PREFIX+condition_id and recipe['protocol_id']==t.PROTOCOL,'arbor_batch_native_scope')
        tests=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'))
        h.need(len(tests)==1 and tests[0].get('classname')+'.'+tests[0].get('name')==t.TEST_PREFIX+condition_id and
            tests[0].get('status')=='run' and tests[0].get('result')=='completed' and
            not list(tests[0].iter('failure')) and not list(tests[0].iter('skipped')),'arbor_batch_native_XML')
        source,declared=h.checked_source({'gate':gate,'protocol':recipe})
        h.need(source==c.source and h.read(gate/'runtime.json')['source_closure']['root']['head']==root,'arbor_batch_native_source')
        config_record=c.index['configurations'][condition_id];config=h.source_document(source,declared,config_record)
        h.need(h.read(gate/'main-condition.json')==config,'arbor_batch_native_condition')
        # Re-read actual closed P5 parents and both admissions, not just flags.
        t.recheck(source,source,root,c.data,config,c.seal)
        analysis_record=state['analysis_pointer'];analysis_path=Path(analysis_record['path']).resolve(strict=True)
        h.need(analysis_path.is_relative_to(c.data/'Seals') and
            record(analysis_path)=={key:analysis_record[key] for key in ('bytes','sha256')},'arbor_batch_analysis_pointer_changed')
        analysis=h.verified_pointer(c.data,analysis_path,c.seal,False);result=h.read(h.member(c.data,analysis['attempt_relative'])/'result.json')
        checked_analysis(result,condition_id,root,native,config['training_binding'])
        h.need(result['native_pointer_sha256']==record(native_path)['sha256'] and
            result['producer_sha256']==record(source/(t.SCRIPTS+'arbor_transfer_audit.py'))['sha256'],'arbor_batch_reader_or_native_pointer_changed')
        dependencies=result['reader_dependencies'];h.need(dependencies,'arbor_batch_reader_dependencies_empty')
        for item in dependencies:
            raw=h.member(source,item['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            h.need(h.sha(raw)==item['canonical_lf_sha256'],'arbor_batch_reader_dependency_changed')
        return {'condition_id':condition_id,'span_ms':config['span_ms'],'training_complete':result['training_complete'],
            'training_state':result['training_state'],'native_pointer':{'path':str(native_path),**record(native_path)},
            'analysis_pointer':{'path':str(analysis_path),**record(analysis_path)},'windows':3,'samples':90003,
            'all_three_raw_recordings_bytewise_equal':True,'independent_transfer_analysis_complete':True}
    h.need(not any(folder.exists() for folder in folders) and not (c.data/'NativeChecks'/identity).exists() and
        not (c.data/'Seals'/identity).exists(),'arbor_batch_incomplete_primary_requires_analysis_or_recovery')
    return None


def guard(c,output):
    h.need(case.tree_bytes([output])<META-1024**2,'arbor_batch_metadata_stop_threshold')
    h.need(shutil.disk_usage(c.data).free>=64*t.GIB,'arbor_batch_minimum_free_space')


def run(a,c,output):
    sealed=c.data/'Seals'/output.name/'pointer.archive.json'
    if sealed.exists():
        h.need(a.resume,'arbor_batch_already_sealed')
        pointer=h.verified_pointer(c.data,sealed,c.seal,False);result=h.read(h.member(c.data,pointer['attempt_relative'])/'result.json')
        h.need(result.get('root_commit')==a.root_commit and result.get('transfer_matrix_complete') is True and
            {v['condition_id'] for v in result['conditions']}==set(t.design.ids()) and len(result['conditions'])==50,
            'arbor_batch_sealed_matrix_scope')
        for identity in t.design.ids():h.need(completed(c,identity,a.root_commit) is not None,'arbor_batch_sealed_condition_missing')
        return 0
    result={'kind':'axone_trained_arbor_transfer_matrix','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'transfer_matrix_complete':False,'new_training':False,'classification_evaluated':False,'scientific_matrix_complete':False,
        'conditions':[],'finished':False,'metadata_reservation_automatically_released':False,
        'metadata_stop_semantics':'observed_between_conditions_not_atomic_ceiling'}
    if a.resume:
        old=h.read(output/'result.json');h.need(old['kind']==result['kind'] and old['root_commit']==a.root_commit,'arbor_batch_resume_identity')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        with (output/('resume-'+stamp+'-previous-result.json')).open('xb') as stream:stream.write(t.design.encoded(old))
        result['metadata_ticket']=old['metadata_ticket']
        ticket=Path(result['metadata_ticket']['path']);h.need(record(ticket)=={k:result['metadata_ticket'][k] for k in ('bytes','sha256')},
            'arbor_batch_metadata_ticket_changed')
        c.pool.admit(ticket,case_id='p8_transfer_matrix_metadata',root_commit=a.root_commit,storage_id=h.ARCHIVE,minimum_bytes=META)
    else:
        guard(c,output)
        with c.pool.transaction() as db:quantity=c.pool.quantities(db)
        h.need(quantity['capacity_bytes']-quantity['committed_bytes']-quantity['reserved_bytes']>=META,'arbor_batch_metadata_capacity')
        ticket=c.pool.reserve('p8-transfer-matrix-'+a.root_commit[:8]+'-metadata','p8_transfer_matrix_metadata',a.root_commit,META,str(uuid.uuid4()))
        result['metadata_ticket']={'path':str(ticket),**record(ticket)}
    def save():(output/'result.json').write_bytes(t.design.encoded(result))
    save()
    try:
        for identity in ordered(t.design.ids()):
            guard(c,output);item=completed(c,identity,a.root_commit)
            if item is None:
                args=[sys.executable,'-I','-S','-B',str(c.source/(t.SCRIPTS+'run_arbor_transfer_case.py')),
                    '--source-root',str(c.source),'--data-root',str(c.data),'--runtime',str(a.runtime),'--cache',str(a.cache),
                    '--root-commit',a.root_commit,'--condition-id',identity]
                stem='case-'+str(len(result['conditions'])).zfill(3)
                with (output/(stem+'.stdout.log')).open('ab') as stdout,(output/(stem+'.stderr.log')).open('ab') as stderr:
                    child=subprocess.Popen(args,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
                    api=_Windows()
                    try:owner=api.identity(child._handle)
                    except OSError:
                        owner={'creation_filetime':exited_process_times(api,child._handle)['creation_filetime'],'exited_before_identity_query':True}
                    result['active_python_supervisor']={'condition_id':identity,'pid':child.pid,'identity':owner,
                        'native_closure_attested_by_this_record':False};save();code=child.wait()
                result['active_python_supervisor']['returncode']=code;save();guard(c,output)
                h.need(code==0,'arbor_batch_case_stopped_no_automatic_native_retry')
                item=completed(c,identity,a.root_commit);h.need(item is not None,'arbor_batch_missing_independent_case')
            result['conditions'].append(item);result.pop('active_python_supervisor',None);save()
        h.need(len(result['conditions'])==50 and {v['condition_id'] for v in result['conditions']}==set(t.design.ids()),'arbor_batch_fifty_outcomes')
        result.update(transfer_matrix_complete=True,analysis_complete=True,windows=150,samples=4500150,
            spans_ms=list(t.design.SPANS),negative_training_outcomes_retained=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;result['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    if result['analysis_complete']:
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,
                maximum_bytes=META,maximum_files=10000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=sealed,maximum_bytes=META,maximum_files=10000))
    return 0 if result['analysis_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','runtime','cache','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
    a.runtime=a.runtime.resolve(strict=True);a.cache=a.cache.resolve(strict=True)
    h.need(a.runtime.is_dir() and a.cache.is_file(),'arbor_batch_runtime_and_cache')
    c=case.context(SimpleNamespace(**vars(a),condition_id=t.design.ids()[0]));output=a.output.resolve()
    h.need(output.is_relative_to(c.data/'Experiments') and (a.resume or not output.exists()),'arbor_batch_owned_output')
    output.mkdir(parents=True,exist_ok=a.resume)
    with case.exclusive_dispatch(CONTROL/('trained-arbor-transfer-matrix-'+a.root_commit+'.lock')):return run(a,c,output)


if __name__=='__main__':raise SystemExit(main())
