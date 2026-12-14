"""Bound a finite queue to retained OwnedWorker handles; never admit science.

The caller supplies an already limited aggregate parent Job, published cases,
capacity tickets and immutable runtimes. Starts are deliberately sequential:
OwnedWorker temporarily marks standard-stream handles inheritable at spawn.
Only waiting/polling is concurrent. A case is never retried by this scheduler.
"""
import json
from pathlib import Path
import time

from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def need(condition,reason):
    if not condition:raise ValueError('p8_owned_cohort_'+reason)


def start_failure_receipt(spec):
    path=Path(spec['worker']['output'])/'result.json'
    if not path.is_file():return None
    need(path.stat().st_size<=65536,'bounded_start_failure_receipt')
    value=json.loads(path.read_bytes())
    need(value['kind']=='axone_windows_owned_worker_result','owned_start_failure_receipt')
    return value


class OwnedCohort:
    def __init__(self,*,root,maximum_parallel,maximum_wall_seconds,
                 cancellation_grace_seconds=30.,poll_seconds=.05,factory=OwnedWorker,
                 on_tick=None,request_cancel=None,clock=time.monotonic,pause=time.sleep):
        self.root=Path(root).resolve(strict=True)
        need(self.root.is_dir() and not self.root.is_symlink() and not self.root.is_junction(),'private_existing_root')
        need(type(maximum_parallel) is int and 1<=maximum_parallel<=16,'finite_parallelism')
        need(type(maximum_wall_seconds) in (int,float) and 0<maximum_wall_seconds<=604800,'finite_wall')
        need(0<=cancellation_grace_seconds<=120 and .01<=poll_seconds<=1.,'bounded_poll_and_cancel_grace')
        self.parallel=maximum_parallel;self.wall=maximum_wall_seconds;self.grace=cancellation_grace_seconds
        self.interval=poll_seconds;self.factory=factory;self.on_tick=on_tick;self.request_cancel=request_cancel
        self.clock=clock;self.pause=pause;self.consumed=False

    def run(self,specifications):
        need(not self.consumed,'instance_cannot_replay_cases');self.consumed=True
        need(type(specifications) is list and 1<=len(specifications)<=128,'bounded_declared_queue')
        ids=[s['id'] for s in specifications]
        need(all(type(i) is str and i and len(i)<=160 for i in ids) and len(ids)==len(set(ids)),'unique_declared_case_ids')
        outputs=[]
        for spec in specifications:
            need(set(spec)=={'id','worker'},'explicit_case_fields')
            path=Path(spec['worker']['output']).resolve()
            need(path.is_relative_to(self.root) and path!=self.root and not path.exists(),'fresh_owned_case_output')
            outputs.append(path)
        need(len(outputs)==len(set(outputs)) and all(not a.is_relative_to(b) for a in outputs for b in outputs if a!=b),
            'disjoint_case_outputs')
        active={};finished=[];cursor=0;started=self.clock();stop_launching=False;fatal=None;peak=0;cancelled=[]

        def finish(case_id,row,closed):
            finished.append(dict(id=case_id,started=True,identity=dict(row['job'].identity,
                pid=int(row['job'].process.pid),job_name=row['job'].name),result=closed,
                cancellation_requested=row['cancelled'],cancellation_reason=row['reason']))
            del active[case_id]

        def cancel(case_id,reason):
            row=active[case_id]
            if row['cancelled']:return
            row.update(cancelled=True,reason=reason,cancel_at=self.clock());cancelled.append(case_id)
            if self.request_cancel is not None:
                try:self.request_cancel(row['spec'],reason)
                except Exception as error:row['reason']+='; cancel_request_error='+repr(error)
            else:row['cancel_at']-=self.grace

        try:
            while cursor<len(specifications) or active:
                # Do not place this loop in an executor/thread pool. Process
                # starts must not overlap standard-handle inheritance windows.
                while not stop_launching and cursor<len(specifications) and len(active)<self.parallel:
                    if self.clock()-started>=self.wall:
                        stop_launching=True;break
                    spec=specifications[cursor];cursor+=1
                    try:job=self.factory(**spec['worker'])
                    except Exception as error:
                        receipt=start_failure_receipt(spec)
                        known=(receipt is not None and receipt['all_processes_closed'] is True)
                        finished.append(dict(id=spec['id'],started=False,start_error=repr(error),result=receipt,
                            start_cleanup_proven=known,cancellation_requested=False))
                        if not known:
                            fatal='start_cleanup_unproven';stop_launching=True
                            for case_id in list(active):cancel(case_id,fatal)
                        continue
                    active[spec['id']]=dict(spec=spec,job=job,cancelled=False,reason=None,cancel_at=None)
                    peak=max(peak,len(active))
                view={key:dict(identity=dict(row['job'].identity,pid=int(row['job'].process.pid),job_name=row['job'].name),output=str(row['job'].output),
                    cancellation_requested=row['cancelled']) for key,row in active.items()}
                if self.clock()-started>=self.wall:
                    stop_launching=True
                    for case_id in list(active):cancel(case_id,'aggregate_wall_budget')
                if self.on_tick is not None:
                    commands=self.on_tick(view,tuple(finished)) or {}
                    need(set(commands)<=set(active),'cancel_only_current_owned_cases')
                    for case_id,reason in commands.items():
                        need(type(reason) is str and 0<len(reason)<=1024,'explicit_cancellation_reason')
                        cancel(case_id,reason)
                for case_id,row in list(active.items()):
                    closed=row['job'].poll()
                    if closed is None and row['cancelled'] and self.clock()-row['cancel_at']>=self.grace:
                        closed=row['job'].cancel()
                    if closed is not None:
                        finish(case_id,row,closed)
                        if closed['all_processes_closed'] is not True:
                            fatal='owned_case_closure_unproven';stop_launching=True
                            for other in list(active):cancel(other,fatal)
                if stop_launching and not active:break
                if active:self.pause(self.interval)
        except Exception as error:
            fatal='coordinator_error='+repr(error);stop_launching=True
        finally:
            # The exact retained objects own cleanup, including exceptional
            # callback paths. Neither names nor PID ages select processes.
            for case_id,row in list(active.items()):
                row.update(cancelled=True,reason=row['reason'] or fatal or 'coordinator_final_cleanup')
                finish(case_id,row,row['job'].cancel())
        closed=all(row.get('result') is not None and row['result']['all_processes_closed'] is True for row in finished)
        pending=ids[cursor:]
        return dict(kind='axone_P8_owned_cohort_orchestration',schema_version=1,
            execution_complete=not pending and fatal is None and closed,all_started_jobs_closed=closed,
            all_case_success=not pending and fatal is None and all(row['started'] and row['result']['execution']=='completed' and
                row['result']['validity']=='valid' and row['result']['returncode']==0 for row in finished),
            requested_cases=ids,pending_not_started=pending,results=finished,maximum_simultaneous_owned_cases=peak,
            cancelled_cases=cancelled,fatal=fatal,wall_seconds=self.clock()-started,
            process_start_strategy='sequential_handle_safe',case_retries_performed=0,
            aggregate_parent_Job_limits_must_be_verified_separately=True,scientific_admission_attested=False,
            scientific_results_attested=False)
