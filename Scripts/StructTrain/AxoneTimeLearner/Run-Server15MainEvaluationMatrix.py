"""One Native group and one reader group at a time; first group is reviewed first."""
from __future__ import annotations
import argparse
from contextlib import ExitStack
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

sys.path[:0]=[str(Path(__file__).resolve().parents[3]),str(Path(__file__).parent)]
from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_matrix as matrix
from Scripts.StructTrain.AxoneTimeLearner import run_main_evaluation_pipeline as pipeline
from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_shutdown import drain_started_children
from Scripts.StructTrain.TimeLearner.windows_process import _Windows

CTL=Path(r'C:\Projects\nmsdk-axone-control')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','runtime','cache','output','plan'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('root-commit','producer-root','plan-bin-commit'):p.add_argument('--'+name,required=True)
    p.add_argument('--last-group',type=int,choices=range(26),default=25);a=p.parse_args()
    matrix.h.need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','main_eval_matrix_server15')
    sys.dont_write_bytecode=True;os.environ['PATH']=str(Path(pipeline.binder.GIT).parent)+os.pathsep+os.environ.get('PATH','')
    own=Path(__file__).parent
    batch=matrix.h.load('main_eval_matrix_batch_actor',own/'Run-Server15MainEvaluationBatch.py')
    batch.published(a.producer_root)
    raw=subprocess.check_output([pipeline.binder.GIT,'-C',str(batch.CACHE),'show',
        a.producer_root+':'+matrix.h.SCRIPTS+Path(__file__).name],creationflags=0x08000000)
    matrix.h.need(Path(__file__).read_bytes().replace(b'\r\n',b'\n')==raw,'main_eval_matrix_unpublished_controller')
    plan,plan_record=batch.declared_plan(a.plan,a.plan_bin_commit)
    source=a.source_root.resolve(strict=True);data=a.data_root.resolve(strict=True)
    index=matrix.h.read(source/pipeline.binder.INDEX)
    matrix.h.need(index.get('runtime_execution_allowed') is True and index.get('all_conditions_bound') is True and
        set(index.get('bound_condition_ids',[]))==matrix.matrix.all_ids(),'main_eval_matrix_all_260_actual_bindings_required')
    out=a.output.resolve();matrix.h.need(out.is_relative_to(CTL) and not out.exists(),'main_eval_matrix_fresh_controller');out.mkdir()
    state=dict(kind='axone_main_evaluation_matrix_controller',schema_version=1,root_commit=a.root_commit,
        producer_root=a.producer_root,plan_record=plan_record,last_group_requested=a.last_group,
        finished=False,complete=False,full_matrix_complete=False,native_finished=[],readers_finished=[],
        training_repeated=False,native_retries_allowed=False,claims_released=False)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    api=_Windows();open_process=C.WinDLL('kernel32',use_last_error=True).OpenProcess
    open_process.restype=W.HANDLE;open_process.argtypes=[W.DWORD,W.BOOL,W.DWORD]
    children={};review=None;save()
    common=['--source-root',str(source),'--data-root',str(data),'--runtime',str(a.runtime.resolve(strict=True)),
        '--cache',str(a.cache.resolve(strict=True)),'--root-commit',a.root_commit,'--producer-root',a.producer_root,
        '--plan',str(a.plan.resolve(strict=True)),'--plan-bin-commit',a.plan_bin_commit]
    def start(ordinal,phase):
        folder=out/f'g{ordinal:02}-{phase}';folder.mkdir()
        args=[sys.executable,'-I','-S','-B',str(own/'Run-Server15MainEvaluationBatch.py'),*common,
            '--group',str(ordinal),'--phase',phase,'--output',str(folder/'controller')]
        if ordinal:
            matrix.h.need(review is not None,'main_eval_matrix_first_review_before_other_groups')
            args+=['--first-group-review',str(review)]
        stdout=(folder/'stdout.log').open('xb');stderr=(folder/'stderr.log').open('xb')
        child=subprocess.Popen(args,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        children[(ordinal,phase)]=dict(child=child,stdout=stdout,stderr=stderr,path=folder/'controller/result.json')
        handle=open_process(0x1000|0x100000,False,child.pid)
        try:
            matrix.h.need(handle and api.running(handle),'main_eval_matrix_child_identity_unavailable')
            identity=api.identity(handle)
        finally:
            if handle:api.close(handle)
        state['current_'+phase]=dict(group=ordinal,pid=child.pid,identity=identity,result=str(folder/'controller/result.json'));save()
    with ExitStack() as ownership:
        try:
            ownership.enter_context(pipeline.exclusive_dispatch(CTL/('main-evaluation-matrix-'+a.root_commit[:8]+'.lock')))
            while True:
                for item,record in list(children.items()):
                    code=record['child'].poll()
                    if code is None:continue
                    record['stdout'].close();record['stderr'].close();result=matrix.h.read(record['path'])
                    matrix.h.need(code==0 and result['finished'] is True and result['complete'] is True,
                        'main_eval_matrix_child_failed_no_native_retry:'+str(item))
                    ordinal,phase=item
                    matrix.h.need(result.get('root_commit')==a.root_commit and result.get('producer_root')==a.producer_root and
                        result.get('plan_record')==plan_record and result.get('group')==ordinal and result.get('phase')==phase,
                        'main_eval_matrix_child_scope_changed')
                    if phase=='readers':
                        matrix.h.need([r['case_id']for r in result['cases']]==plan['groups'][ordinal]['condition_ids'],
                            'main_eval_matrix_ten_completed_reader_cases_required')
                    state[phase+'_finished'].append(ordinal);state['current_'+phase]=None;del children[item]
                    if item==(0,'readers'):
                        review=Path(result['first_group_review']['pointer']['path']).resolve(strict=True)
                        seal=matrix.h.load('main_eval_matrix_review_archive',source/matrix.h.SCRIPTS/'Seal-Server15Attempt.py')
                        state['first_group_review']=matrix.verify_review(data,review,seal,a.root_commit,plan_record)
                    save()
                # Only g00 may start before its complete independent review.
                for phase in ('native','readers'):
                    pending=[i for i in range(a.last_group+1) if i not in state[phase+'_finished']]
                    if not pending or any(p==phase for _,p in children):continue
                    ordinal=pending[0]
                    if ordinal and review is None:continue
                    if phase=='readers' and ordinal not in state['native_finished']:continue
                    start(ordinal,phase)
                if len(state['native_finished'])==len(state['readers_finished'])==a.last_group+1:
                    state.update(complete=True,full_matrix_complete=a.last_group==25);break
                time.sleep(2)
        except Exception:
            state['error']=traceback.format_exc()
            # Keep both the owner and dispatch lock alive until its started
            # children finish. Returning would let the outer Job wrapper kill
            # a Native batch that overlaps a failed independent reader.
            drain_started_children(children,state,save)
    state['finished']=True;save();return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
