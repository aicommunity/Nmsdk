"""All 260 P4 conditions: ten native jobs, then their independent readers."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from datetime import datetime,timezone
import io
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_main_matrix_case as case
import run_main_matrix_batch as serial
import main_canonical_phase as phase
from Scripts.StructTrain.AxoneTimeLearner import main_native_group_state as native_group
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times

h=phase.h


def partitions(recovered_ids=(),*,canonical_complete=False):
    recovered_ids=set(recovered_ids)
    if recovered_ids:
        from Scripts.StructTrain.AxoneTimeLearner.main_physical_recovery import IDS
        h.need(recovered_ids==set(IDS),'main_group_batch_only_accepted_ten_recoveries')
    result=[]
    h.need(type(canonical_complete) is bool,'main_group_batch_canonical_complete_boolean')
    for label,ids in (('canonical',set() if canonical_complete else phase.canonical_ids()-recovered_ids),
                      ('heterogeneous',phase.all_ids()-phase.canonical_ids())):
        ordered=serial.ordered(ids)
        h.need(len(ordered)%10==0,'main_group_batch_declared_complete_groups')
        result.extend((label,i//10,ordered[i:i+10]) for i in range(0,len(ordered),10))
    return result


def initial_context_arguments(a):
    # Validate the frozen SDK through a canonical sample. The separately
    # supplied phase is admitted in run() before any heterogeneous dispatch.
    values=vars(a).copy()
    values.update(condition_id=serial.ordered(phase.canonical_ids())[0],canonical_phase_pointer=None)
    return SimpleNamespace(**values)


def run_child(command,stem,c,output,progress,save):
    h.need(case.tree_bytes([output])<case.META_BYTES-case.STOP_MARGIN,'main_group_batch_metadata_preflight')
    with (output/(stem+'.stdout.log')).open('ab') as stdout,(output/(stem+'.stderr.log')).open('ab') as stderr:
        child=subprocess.Popen(command,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
        api=_Windows()
        try:identity=api.identity(child._handle)
        except OSError:identity={'creation_filetime':exited_process_times(api,child._handle)['creation_filetime'],'exited_before_identity_query':True}
        progress['current_supervisor']={'pid':child.pid,'identity':identity,'stage':stem,
            'scope':'retained Python supervisor handle, not a native execution attestation'};save()
        while child.poll() is None:
            if case.tree_bytes([output])>=case.META_BYTES-case.STOP_MARGIN:
                child.terminate();child.wait();raise RuntimeError('main_group_batch_metadata_threshold')
            time.sleep(.25)
        code=child.wait()
    progress['current_supervisor']=None;save()
    h.need(code==0,'main_group_batch_child_failed_without_retry:'+stem)


def run(a,c,output):
    recovery_path=getattr(a,'recovery_analysis_pointer',None)
    phase_path=getattr(a,'canonical_phase_pointer',None)
    h.need(phase_path is None or recovery_path is None,'main_group_batch_conflicting_retained_inputs')
    recovered=[]
    retained=[];canonical_admission=None
    if phase_path is not None:
        canonical_admission=phase.admit(c.source,a.root_commit,c.data,phase_path,c.seal)
        pointer=h.read(phase_path);value=h.read(h.member(c.data,pointer['attempt_relative'])/'result.json')
        h.need(value['schema_version']==3,'main_group_batch_retained_canonical_schema_required')
        retained=value['parents'];recovered=[r for r in retained if r.get('provenance_kind')=='physical_reconstruction_v1']
    elif recovery_path is not None:
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_training import collect as recover
        recovered=recover(c.source,c.data,c.seal,recovery_path)
    initial=retained or recovered
    excluded_ids={r['case_id'] for r in initial};groups=partitions({r['case_id'] for r in recovered},canonical_complete=bool(retained))
    accepted=c.data/'Seals'/output.name/'pointer.archive.json'
    if accepted.exists():
        h.need(a.resume,'main_group_batch_already_sealed')
        ptr=h.verified_pointer(c.data,accepted,c.seal,False);prior=h.read(h.member(c.data,ptr['attempt_relative'])/'result.json')
        h.need(prior['kind']=='axone_main_group_matrix_dispatch' and prior['root_commit']==a.root_commit and
            prior['training_matrix_complete'] is True and len(prior['cases'])==260 and
            {v['case_id'] for v in prior['cases']}==phase.all_ids() and len(prior['native_groups'])==len(groups) and
            prior.get('recovered_cases',[])==recovered and prior.get('retained_canonical_cases',[])==retained and
            prior.get('retained_canonical_admission')==canonical_admission,'main_group_batch_sealed_scope')
        for group in prior['native_groups']:
            native_group.verify(c.data,Path(group['group_pointer']['path']),c.seal,a.root_commit,c.source)
        for selected in phase.all_ids()-excluded_ids:h.need(serial.completed(c,selected,a.root_commit) is not None,'main_group_batch_sealed_case_missing')
        return 0
    progress={'kind':'axone_main_group_matrix_dispatch','schema_version':1,'analysis_complete':False,
        'root_commit':a.root_commit,'training_matrix_complete':False,'scientific_matrix_complete':False,
        'classification_evaluated':False,'cases':list(initial),'recovered_cases':recovered,
        'retained_canonical_cases':retained,'retained_canonical_admission':canonical_admission,'native_groups':[],'finished':False,
        'native_groups_started_this_invocation':0,'reader_parallelism':1,'target_native_parallelism':10}
    if a.resume:
        old=h.read(output/'result.json')
        h.need(old['kind']==progress['kind'] and old['root_commit']==a.root_commit and
            old.get('recovered_cases',[])==recovered and old.get('retained_canonical_cases',[])==retained and
            old.get('retained_canonical_admission')==canonical_admission,'main_group_batch_resume_scope')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        with (output/('resume-'+stamp+'-previous-result.json')).open('x',encoding='utf-8') as stream:
            json.dump(old,stream,ensure_ascii=False,indent=2);stream.write('\n')
        ticket=Path(old['metadata_ticket']['path'])
        h.need(case.record(ticket)=={k:old['metadata_ticket'][k] for k in ('bytes','sha256')},'main_group_batch_metadata_ticket_changed')
        progress['metadata_ticket']=old['metadata_ticket']
    else:
        ticket=c.pool.reserve('group-matrix-'+a.root_commit[:8]+'-meta-01','main_group_matrix',a.root_commit,
            case.META_BYTES,str(uuid.uuid4()),purpose='analysis')
        progress['metadata_ticket']={'path':str(ticket),**case.record(ticket)}
    def save():(output/'result.json').write_text(json.dumps(progress,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if phase_path is not None:progress['canonical_phase_pointer']=str(phase_path)
    save()
    try:
        for label,ordinal,ids in groups:
            progress.update(phase=label,phase_group=ordinal);save()
            native_id='main-native-'+a.root_commit[:8]+'-'+label[0]+f'{ordinal:02d}-01'
            native_out=c.data/'Experiments'/native_id;native_pointer=c.data/'Seals'/native_id/'pointer.archive.json'
            if not native_pointer.exists():
                h.need(not native_out.exists(),'main_group_batch_partial_native_group_requires_recovery')
                command=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_main_native_group.py')),
                    '--source-root',str(c.source),'--runtime',str(a.runtime),'--cache',str(a.cache),'--data-root',str(c.data),
                    '--root-commit',a.root_commit,'--output',str(native_out),'--condition-ids',*ids]
                if phase_path is not None:command+=['--canonical-phase-pointer',str(phase_path)]
                progress['native_groups_started_this_invocation']+=1;save()
                run_child(command,'native-'+label[0]+f'{ordinal:02d}',c,output,progress,save)
            group=native_group.verify(c.data,native_pointer,c.seal,a.root_commit,c.source)
            h.need(set(h.read(native_out/'result.json')['cases'])==set(ids),'main_group_batch_changed_group_members')
            progress['native_groups'].append(group);save()
            for selected in ids:
                attempt=f'am-{a.root_commit[:8]}-{list(c.index["configurations"]).index(selected):03d}-01'
                previous=c.data/'Experiments'/('pipeline-'+attempt)
                item=serial.completed(c,selected,a.root_commit) if previous.exists() else None
                if item is None:
                    command=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_main_matrix_case.py')),
                        '--source-root',str(c.source),'--runtime',str(a.runtime),'--cache',str(a.cache),'--data-root',str(c.data),
                        '--root-commit',a.root_commit,'--condition-id',selected,'--native-preexecuted','--native-group-pointer',str(native_pointer)]
                    if phase_path is not None:command+=['--canonical-phase-pointer',str(phase_path)]
                    run_child(command,'reader-'+f'{len(progress["cases"]):03d}',c,output,progress,save)
                    item=serial.completed(c,selected,a.root_commit)
                    h.need(item is not None,'main_group_batch_no_independent_case_analysis')
                progress['cases'].append(item);save()
            if label=='canonical' and ordinal==sum(label0=='canonical' for label0,_,_ in groups)-1:
                phase_id='main-canonical-phase-'+a.root_commit[:8]+'-01'
                phase_path=c.data/'Seals'/phase_id/'pointer.archive.json'
                if not phase_path.exists():
                    phase_out=c.data/'Experiments'/phase_id
                    phase.collect(c.source,a.root_commit,c.data,
                        [Path(v['analysis_pointer']) for v in progress['cases'] if v['case_id'] not in excluded_ids],
                        c.seal,phase_out,recovery_path)
                    with redirect_stdout(io.StringIO()):
                        c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=phase_out,role='analysis',seal_id=phase_id,
                            maximum_bytes=64*1024**2,maximum_files=64))
                phase.admit(c.source,a.root_commit,c.data,phase_path,c.seal)
                progress['canonical_phase_pointer']=str(phase_path);save()
        h.need(len(progress['cases'])==260 and {v['case_id'] for v in progress['cases']}==phase.all_ids() and
            len(progress['native_groups'])==len(groups),'main_group_batch_all_actual_cases_required')
        progress.update(analysis_complete=True,training_matrix_complete=True)
    except Exception:progress['error']=traceback.format_exc()
    progress['finished']=True;save()
    if progress['analysis_complete']:
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=output,role='analysis',seal_id=output.name,
                maximum_bytes=case.META_BYTES,maximum_files=1000000))
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=accepted,
                maximum_bytes=case.META_BYTES,maximum_files=1000000))
    print(json.dumps({k:progress.get(k) for k in ('analysis_complete','training_matrix_complete','phase','error')}))
    return 0 if progress['analysis_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','runtime','cache','data-root','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--resume',action='store_true')
    p.add_argument('--recovery-analysis-pointer',type=Path,
        help='Accepted ten-case physical recovery; excludes those permanent Train claims from the new queue.')
    p.add_argument('--canonical-phase-pointer',type=Path,
        help='Fully verified retained sixty-case phase; execute only the 200 heterogeneous conditions.')
    a=p.parse_args()
    c=case.context(initial_context_arguments(a))
    output=a.output.resolve();h.need(output.is_relative_to(c.data/'Experiments') and (a.resume or not output.exists()),'main_group_batch_owned_output')
    output.mkdir(parents=True,exist_ok=a.resume)
    with case.exclusive_dispatch(case.CONTROL/('main-matrix-batch-'+a.root_commit+'.lock')):return run(a,c,output)
if __name__=='__main__':raise SystemExit(main())
