"""One declared main P6 group or its readers; reuse closed work, never replay Native."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

sys.path[:0]=[str(Path(__file__).resolve().parents[3]),str(Path(__file__).parent)]
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_group_state as native_group
from Scripts.StructTrain.AxoneTimeLearner import run_main_evaluation_pipeline as pipeline
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

CTL=Path(r'C:\Projects\nmsdk-axone-control')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT=pipeline.binder.GIT


def published(producer_root):
    matrix.h.need(re.fullmatch('[0-9a-f]{40}',producer_root),'main_eval_batch_exact_producer')
    for name in (Path(__file__).name,'main_evaluation_matrix.py','run_main_evaluation_pipeline.py'):
        raw=subprocess.check_output([GIT,'-C',str(CACHE),'show',producer_root+':'+matrix.h.SCRIPTS+name],creationflags=0x08000000)
        matrix.h.need(Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n')==raw,'main_eval_batch_unpublished_actor:'+name)


def declared_plan(path,bin_commit):
    matrix.h.need(re.fullmatch('[0-9a-f]{40}',bin_commit),'main_eval_batch_exact_plan_commit')
    raw=subprocess.check_output([GIT,'-C',str(CACHE/'Bin'),'show',bin_commit+':'+matrix.PLAN],creationflags=0x08000000)
    matrix.h.need(Path(path).read_bytes().replace(b'\r\n',b'\n')==raw,'main_eval_batch_plan_not_published')
    plan=json.loads(raw);matrix.validate(plan)
    return plan,dict(bin_commit=bin_commit,workspace_path=matrix.PLAN,canonical_lf_bytes=len(raw),canonical_lf_sha256=matrix.h.sha(raw))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','runtime','cache','output','plan'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--producer-root',required=True);p.add_argument('--plan-bin-commit',required=True)
    p.add_argument('--group',type=int,choices=range(26),required=True);p.add_argument('--phase',choices=('native','readers'),required=True)
    p.add_argument('--first-group-review',type=Path);a=p.parse_args()
    matrix.h.need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','main_eval_batch_server15')
    sys.dont_write_bytecode=True;os.environ['PATH']=str(Path(GIT).parent)+os.pathsep+os.environ.get('PATH','')
    published(a.producer_root);plan,plan_record=declared_plan(a.plan,a.plan_bin_commit)
    ids=plan['groups'][a.group]['condition_ids']
    contexts={selected:pipeline.context(SimpleNamespace(source_root=a.source_root,root_commit=a.root_commit,
        data_root=a.data_root,condition_id=selected))for selected in ids}
    first=contexts[ids[0]];data=first.data;source=first.source
    out=a.output.resolve();matrix.h.need(out.is_relative_to(CTL) and not out.exists(),'main_eval_batch_fresh_controller');out.mkdir()
    state=dict(kind='axone_main_evaluation_batch_controller',schema_version=1,root_commit=a.root_commit,producer_root=a.producer_root,
        group=a.group,phase=a.phase,plan_record=plan_record,finished=False,complete=False,training_repeated=False,
        native_repeated=False,cases=[])
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save();target,pointer=matrix.locations(data,a.root_commit,a.group)
    try:
        if a.group:
            matrix.h.need(a.first_group_review is not None,'main_eval_batch_first_group_review_required')
            state['first_group_review']=matrix.verify_review(data,a.first_group_review,first.seal,a.root_commit,plan_record);save()
        if a.phase=='native':
            if target.exists() or pointer.exists():
                # Missing or incomplete closure raises; it never creates another attempt.
                state['native_group_admission']=native_group.verify(data,pointer,first.seal,a.root_commit,source)
                state['existing_closed_native_reused']=True
            else:
                with OwnedWorker(python=sys.executable,entry=source/matrix.h.SCRIPTS/'run_main_evaluation_native_group.py',
                    arguments=['--source-root',str(source),'--data-root',str(data),'--runtime',str(a.runtime.resolve(strict=True)),
                        '--cache',str(a.cache.resolve(strict=True)),'--root-commit',a.root_commit,
                        '--output',str(target),'--condition-ids',*ids],
                    output=data/'Reviews'/(target.name+'-matrix-controller-01'),memory_bytes=14*1024**3,
                    maximum_processes=64,maximum_wall_seconds=90000) as w:job=w.wait()
                state['native_group_owned_job']=job;save()
                matrix.h.need(job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'],
                    'main_eval_batch_native_failed_no_retry')
                state['native_group_admission']=native_group.verify(data,pointer,first.seal,a.root_commit,source)
        else:
            state['native_group_admission']=native_group.verify(data,pointer,first.seal,a.root_commit,source);save()
            for selected in ids:
                c=contexts[selected];row=matrix.completed(c,a.root_commit)
                if row is None:
                    with OwnedWorker(python=sys.executable,entry=Path(__file__).with_name('run_main_evaluation_pipeline.py'),
                        arguments=['--source-root',str(source),'--data-root',str(data),'--root-commit',a.root_commit,
                            '--condition-id',selected,'--native-preexecuted','--native-group-pointer',str(pointer),
                            '--auxiliary-producer-root',a.producer_root],
                        output=data/'Reviews'/('main-eval-reader-'+c.attempt+'-matrix-01'),memory_bytes=10*1024**3,
                        maximum_processes=16,maximum_wall_seconds=15000) as w:job=w.wait()
                    state['last_reader_job']=job;save()
                    matrix.h.need(job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'],
                        'main_eval_batch_reader_failed_without_native_replay')
                    row=matrix.completed(c,a.root_commit);matrix.h.need(row is not None,'main_eval_batch_missing_completed_reader')
                state['cases'].append(row);save()
            if a.group==0:
                review=data/'Experiments'/('main-eval-first-group-review-'+a.root_commit[:8]+'-01')
                review_pointer=data/'Seals'/review.name/'pointer.archive.json'
                if not review.exists() and not review_pointer.exists():
                    matrix.review_first(source,data,a.root_commit,pointer,first.seal,contexts,review,plan_record,a.producer_root)
                state['first_group_review']=matrix.verify_review(data,review_pointer,first.seal,a.root_commit,plan_record)
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
