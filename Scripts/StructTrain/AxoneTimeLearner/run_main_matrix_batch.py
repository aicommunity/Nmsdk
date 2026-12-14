"""Run all 60 canonical then 200 heterogeneous P4 outcomes, preserving failures."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import traceback
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_canonical_phase as phase
import run_main_matrix_case as case
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,exited_process_times

h=phase.h

def ordered(ids):
    h.need(set(ids)<=phase.all_ids(),'main_batch_unknown_condition')
    def key(value):
        parts=value.split('_');return (int(parts[1][4:]),int(parts[2][1:-2]),('ns','rs').index(parts[3]),
            0 if parts[4]=='canonical' else int(parts[5][1:]),int(parts[-1][1:]))
    return sorted(ids,key=key)

def completed(c,case_id,root_commit):
    attempt=f'am-{root_commit[:8]}-{list(c.index["configurations"]).index(case_id):03d}-01'
    primary=c.data/'Seals'/('pipeline-'+attempt)/'pointer.archive.json'
    candidates=[primary,*sorted((c.data/'Seals').glob('pipeline-'+attempt+'-audit-*/pointer.archive.json'))]
    for path in reversed(candidates):
        if not path.exists():continue
        preview=h.read(path)
        if preview['status'].get('analysis_complete') is not True:continue
        pointer=h.verified_pointer(c.data,path,c.seal,False);folder=h.member(c.data,pointer['attempt_relative']);state=h.read(folder/'result.json')
        h.need(state['kind']=='axone_main_case_pipeline' and state['condition_id']==case_id and state['root_commit']==root_commit and
            state['analysis_complete'] is True and state['finished'] is True,'main_batch_closed_case_scope')
        native_path=Path(state['native_pointer']['path']);analysis_path=Path(state['analysis_pointer']['path'])
        native=h.native_case(c.data,native_path,c.seal,'training',case_id);analysis=h.training_analysis(c.data,analysis_path,c.seal,native)
        config,_=phase.checked_configuration(c.source,c.index,case_id)
        h.need(h.read(native['gate']/'main-condition.json')==config and
            h.read(native['gate']/'runtime.json')['source_closure']['root']['head']==root_commit and
            analysis['result']['training']['exact'] is state['training_complete'],'main_batch_previous_case_changed')
        return {'case_id':case_id,'native_pointer':str(native_path),'analysis_pointer':str(analysis_path),
            'training_complete':state['training_complete'],'training_state':state['training_state'],'presentations':state['presentations']}
    h.need(not (c.data/'Experiments'/('pipeline-'+attempt)).exists() and not (c.data/'NativeChecks'/attempt).exists(),
        'main_batch_existing_incomplete_case_requires_analysis_or_recovery')
    return None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','runtime','cache','data-root','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
    # context validates the whole bound index and exact source before mutation.
    sample=SimpleNamespace(**vars(a),condition_id=ordered(phase.canonical_ids())[0],canonical_phase_pointer=None)
    c=case.context(sample);output=a.output.resolve()
    h.need(output.is_relative_to(c.data/'Experiments') and (a.resume or not output.exists()),'main_batch_owned_output')
    output.mkdir(parents=True,exist_ok=a.resume)
    with case.exclusive_dispatch(case.CONTROL/('main-matrix-batch-'+a.root_commit+'.lock')):
        return run_locked(a,c,output)

def run_locked(a,c,output):
    accepted=c.data/'Seals'/output.name/'pointer.archive.json'
    if accepted.exists():
        h.need(a.resume,'main_batch_already_sealed')
        pointer=h.verified_pointer(c.data,accepted,c.seal,False);prior=h.read(h.member(c.data,pointer['attempt_relative'])/'result.json')
        h.need(prior['root_commit']==a.root_commit and prior['training_matrix_complete'] is True and
            len(prior['cases'])==260 and {v['case_id'] for v in prior['cases']}==phase.all_ids(),'main_batch_sealed_matrix_scope')
        for case_id in phase.all_ids():h.need(completed(c,case_id,a.root_commit) is not None,'main_batch_sealed_case_missing')
        return 0
    progress={'kind':'axone_main_matrix_dispatch','schema_version':1,'analysis_complete':False,'root_commit':a.root_commit,
        'training_matrix_complete':False,'classification_evaluated':False,'scientific_matrix_complete':False,'cases':[],'finished':False}
    if a.resume:
        old=h.read(output/'result.json');h.need(old['kind']==progress['kind'] and old['root_commit']==a.root_commit,'main_batch_resume_wrong_campaign')
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        with (output/('resume-'+stamp+'-previous-result.json')).open('x',encoding='utf-8') as stream:
            json.dump(old,stream,ensure_ascii=False,indent=2);stream.write('\n')
    def save():(output/'result.json').write_text(json.dumps(progress,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    save();phase_path=None
    try:
        for label,ids in (('canonical',phase.canonical_ids()),('heterogeneous',phase.all_ids()-phase.canonical_ids())):
            progress['phase']=label;save()
            for case_id in ordered(ids):
                item=completed(c,case_id,a.root_commit)
                if item is None:
                    args=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'run_main_matrix_case.py')),
                        '--source-root',str(c.source),'--runtime',str(c.runtime),'--cache',str(c.cache),'--data-root',str(c.data),
                        '--root-commit',a.root_commit,'--condition-id',case_id]
                    if phase_path is not None:args+=['--canonical-phase-pointer',str(phase_path)]
                    stem=f'case-{len(progress["cases"]):03d}'
                    with (output/(stem+'.stdout.log')).open('ab') as stdout,(output/(stem+'.stderr.log')).open('ab') as stderr:
                        child=subprocess.Popen(args,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
                        api=_Windows()
                        try:identity=api.identity(child._handle)
                        except OSError:identity={'creation_filetime':exited_process_times(api,child._handle)['creation_filetime'],'exited_before_identity_query':True}
                        progress['current_case']={'id':case_id,'supervisor_pid':child.pid,'identity':identity,
                            'scope':'Python supervisor identity; native proof remains separate'};save();code=child.wait()
                    h.need(code==0,'main_batch_case_stopped_without_automatic_retry:'+case_id)
                    item=completed(c,case_id,a.root_commit);h.need(item is not None,'main_batch_case_has_no_closed_analysis')
                progress['cases'].append(item);progress['current_case']=None;save()
            if label=='canonical':
                phase_id='main-canonical-phase-'+a.root_commit[:8]+'-01';phase_path=c.data/'Seals'/phase_id/'pointer.archive.json'
                if phase_path.exists():phase.admit(c.source,a.root_commit,c.data,phase_path,c.seal)
                else:
                    phase_out=c.data/'Experiments'/phase_id
                    phase.collect(c.source,a.root_commit,c.data,[Path(v['analysis_pointer']) for v in progress['cases']],c.seal,phase_out)
                    with redirect_stdout(io.StringIO()):
                        c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=phase_out,role='analysis',seal_id=phase_id,
                            maximum_bytes=64*1024**2,maximum_files=64))
                    phase.admit(c.source,a.root_commit,c.data,phase_path,c.seal)
                progress['canonical_phase_pointer']=str(phase_path);save()
        h.need({v['case_id'] for v in progress['cases']}==phase.all_ids() and len(progress['cases'])==260,'main_batch_all_260_actual_outcomes_required')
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
if __name__=='__main__':raise SystemExit(main())
