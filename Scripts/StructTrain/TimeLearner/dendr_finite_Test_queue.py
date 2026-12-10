"""Finite .14 dispatcher of an immutable locked Test inventory; never select variants."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,os,subprocess,time,traceback
from pathlib import Path
from .dendr_finite_matrix_queue import Manager,atomic,fits,HOSTS,GIB
from .dendr_evaluation_requests import stage_Test
from .dendr_evaluation_lock import check,key
from .dendr_execution_profiles import test_profile
from .dendr_study import contexts
from .dendr_case_replication import replicate_case
from .external_archive import resolve
from .native_evidence import load,require


def check_result(result,request):
    require(result['kind']=='dendr_timelearner2_locked_Test_result' and result['schema_version']==1,
        'Test_queue_wrong_result_kind')
    for result_key,request_key in [('condition_id','condition_id'),('frequency_hz','frequency_hz'),
        ('preTest_lock','preTest_lock'),('variant_proposal','variant_proposal'),('Cal_result','Cal_result'),('frozen_model','physical_model')]:
        require(result[result_key]==request[request_key],'Test_queue_result_source_changed')
    require(result['new_physical_windows']==266 and result['Cal_physical_windows'] in (17,51) and
        result['total_evaluation_physical_windows']==result['Cal_physical_windows']+266 and
        result['total_evaluation_physical_windows']<=317 and result['scientific_trains']==0 and
        result['threshold_or_variant_changed'] is False and result['original_Train_or_Cal_changed'] is False,
        'Test_queue_result_budget_or_immutable_source_changed')
    return {k:result[k] for k in ('condition_id','frequency_hz','new_physical_windows',
        'total_evaluation_physical_windows','diagnostic_training','calibration_success','cold_replay')}


class TestManager(Manager):
    def __init__(self,sdk,configuration,output,campaign,lock_reference,proposal_reference,contract_admission,*,resume=False):
        require(os.name=='nt','Test_queue_management_host_required')
        self.sdk=Path(sdk).resolve(strict=True);self.output=Path(output);self.campaign=campaign
        require(0<len(campaign)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign),'Test_queue_campaign')
        self.contexts=contexts(load(configuration));self.primary=self.contexts['primary'];self.root=self.primary.checked()
        self.lock_reference=lock_reference;self.proposal_reference=proposal_reference;self.contract=contract_admission
        lock=load(resolve(lock_reference,self.primary))
        require(lock.get('kind')=='dendr_timelearner2_preTest_model_lock' and lock.get('schema_version')==1,
            'Test_queue_complete_global_lock_required')
        proposal=load(resolve(proposal_reference,self.primary))
        require(lock['proposal_reference']==proposal_reference,'Test_queue_proposal_changed')
        require(160<=len(lock['inventory'])<=1280,'Test_queue_incomplete_locked_inventory')
        self.entries={}
        for entry in lock['inventory']:
            row=entry['selection_row'];sources=entry['sources'];identity=row['condition_id'];frequency=row['frequency_hz']
            checked=check(lock,proposal,identity=identity,frequency=frequency,Cal_result=sources['Cal_result'],frozen_model=sources['frozen_model'])
            require(checked==entry,'Test_queue_entry_changed');self.entries[key(identity,frequency)]=entry
        require(len(self.entries)==len(lock['inventory']),'Test_queue_duplicate_locked_model')
        if resume:require(self.output.is_dir(),'Test_queue_resume_output_missing')
        else:self.output.mkdir()
        self.jobs={};self.errors=[];self.cleanup={};self.pool=ThreadPoolExecutor(max_workers=4)
        self.remote_source='\n'.join((Path(__file__).parent/n).read_text(encoding='utf8')
            for n in ('dendr_retire_case.py','dendr_remote_campaign.py'))
        compile(self.remote_source,'frozen-Test-remote','exec');self.flags=getattr(subprocess,'CREATE_NO_WINDOW',0);self.started=time.time()
        if resume:
            previous=load(self.output/'state.json')
            require(previous['preTest_lock']==lock_reference and previous['variant_proposal']==proposal_reference,
                'Test_queue_resume_cannot_change_lock_or_variant')
            self.jobs=previous['jobs'];self.errors=previous['errors'];self.started=previous['started_unix']
        self.lock=(self.root/'runs/study-control/Test-manager.lock').open('a+b')
        import msvcrt
        self.lock.seek(0)
        if not self.lock.read(1):self.lock.write(b'0');self.lock.flush()
        self.lock.seek(0);msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
        atomic(self.output/'owner.json',dict(pid=os.getpid(),started_unix=time.time(),phase='locked_Test_inventory',
            preTest_lock=lock_reference,variant_proposal=proposal_reference,locked_frequency_models=len(self.entries),
            automatic_scientific_retry=False,criterion_adoption_performed=False,goal_complete=False))

    def save(self):
        atomic(self.output/'state.json',dict(kind='dendr_timelearner2_finite_Test_manager',schema_version=1,
            started_unix=self.started,preTest_lock=self.lock_reference,variant_proposal=self.proposal_reference,
            jobs=self.jobs,errors=self.errors,goal_complete=False,criterion_adoption_performed=False))

    def describe_Test(self,job):
        if job in self.jobs:return self.jobs[job]
        raw=(self.root/'incoming'/job/'request.json').read_bytes();q=json.loads(raw)
        require(q['kind']=='dendr_timelearner2_locked_condition_Test' and q['schema_version']==2,'Test_queue_foreign_request')
        inventory_key=key(q['condition_id'],q['frequency_hz']);require(inventory_key in self.entries,'Test_queue_unlocked_request')
        sources=self.entries[inventory_key]['sources']
        require(q['variant_proposal']==self.proposal_reference and q['Cal_result']==sources['Cal_result'] and
            q['physical_model']==sources['frozen_model'],'Test_queue_existing_request_changed_sources')
        require(all(d['key']!=inventory_key for d in self.jobs.values()),'Test_queue_duplicate_actual_job')
        d=dict(job_id=job,worker_host=q['worker_host'],request_sha256=hashlib.sha256(raw).hexdigest(),
            condition_id=q['condition_id'],frequency_hz=q['frequency_hz'],key=inventory_key,phase='Test',
            state='known',submitted={},cleanup_done=False)
        self.jobs[job]=d;self.save();return d

    def discover_Test(self):
        for identity in self.entries:
            path=self.root/'runs/study-control/evaluation-intents'/(identity+'-Test.json')
            if path.exists():self.describe_Test(load(path)['job_id'])
        directory=self.root/'runs/study-control/Test-dispatch-intents';directory.mkdir(exist_ok=True)
        for path in directory.glob('*.json'):
            binding=load(path)
            if binding['inventory_key'] in self.entries:
                self.prepare(binding['inventory_key'],binding['worker_host'])

    def prepare(self,inventory_key,host):
        if any(d['key']==inventory_key for d in self.jobs.values()):return
        require(host in HOSTS,'Test_queue_unknown_host');row=self.entries[inventory_key]['selection_row']
        require(host!='Worker4' or row['frequency_hz']==2000,'Test_queue_Worker4_20000_not_admitted')
        binding_path=self.root/'runs/study-control/Test-dispatch-intents'/(inventory_key+'.json')
        binding=dict(inventory_key=inventory_key,worker_host=host,variant_proposal=self.proposal_reference,
            campaign=self.campaign,preTest_lock=self.lock_reference)
        if binding_path.exists():require(load(binding_path)==binding,'Test_queue_existing_host_binding_changed')
        else:
            with binding_path.open('xb') as stream:stream.write((json.dumps(binding,indent=2)+'\n').encode())
        r=stage_Test(self.sdk,self.primary,self.lock_reference,self.proposal_reference,row['condition_id'],row['frequency_hz'],host,self.campaign,self.contract)
        job=r['intent']['job_id'] if r['status']=='existing_Test_intent_preserved' else r['job_id']
        self.describe_Test(job)

    def finish_source(self,d,r):
        reply=self.remote(d['worker_host'],'publish_lookups',d);published=self.root/'runs'/d['job_id']
        require(reply['state'] in ('lookups_retained','deferred_resources'),'Test_queue_lookup_retention_failed')
        names=['terminal.json','scientific-result.json','Test-result.json','Historical-result.json','ColdTarget-result.json','cold-replay-comparison.json']
        if not all((published/(n+'.archive.json')).exists() for n in names):return
        ref=load(published/'scientific-result.json.archive.json');result=load(resolve(ref,self.primary))
        request=load(self.root/'incoming'/d['job_id']/'request.json');summary=check_result(result,request)
        replication=replicate_case(self.contexts,d['job_id'])
        d.update(state='complete',result_reference=ref,result=summary,replication=replication['status'])
        self.event(job_id=d['job_id'],state='retained_and_completed',phase='Test',replication=replication['status']);self.save()

    def schedule_Test(self,resources):
        busy=set(self.cleanup)|{d['worker_host'] for d in self.jobs.values() if d['state'] not in ('complete','failed')}
        covered={d['key'] for d in self.jobs.values()}
        for inventory_key,entry in sorted(self.entries.items()):
            if inventory_key in covered:continue
            frequency=entry['selection_row']['frequency_hz']
            for host in HOSTS:
                if host in busy or host not in resources or host=='Worker4' and frequency==20000:continue
                p=test_profile(host,frequency);need=dict(memory=p['worker_memory_bytes'],disk=p['worker_disk_bytes'],primary=p['primary_disk_bytes'])
                if fits(resources[host],host,need):self.prepare(inventory_key,host);busy.add(host);break

    def run(self):
        deadline=self.started+len(self.entries)*25200+172800
        try:
            while time.time()<deadline:
                if (self.output/'STOP').exists():self.event(state='stopped_before_further_submissions');return
                self.discover_Test()
                for d in list(self.jobs.values()):
                    try:self.advance(d)
                    except (ConnectionError,subprocess.TimeoutExpired) as e:self.event(job_id=d['job_id'],state='observation_unavailable',error=repr(e))
                    except Exception as e:
                        d.update(state='failed',failure=dict(error=repr(e),traceback=traceback.format_exc(),automatic_retry=False))
                        self.event(job_id=d['job_id'],state='manager_operation_failed',**d['failure'])
                futures={self.pool.submit(self.remote,h,'resources'):h for h in HOSTS};resources={}
                for f,h in futures.items():
                    try:resources[h]=f.result()
                    except Exception as e:self.event(worker_host=h,state='resource_observation_unavailable',error=repr(e))
                self.clean_derivatives(resources);self.schedule_Test(resources);self.save()
                if len(self.jobs)==len(self.entries) and all(d['state'] in ('complete','failed') for d in self.jobs.values()) and not self.cleanup:
                    atomic(self.output/'terminal.json',dict(execution='completed',locked_frequency_models_considered=len(self.entries),
                        failed_jobs=[j for j,d in self.jobs.items() if d['state']=='failed'],
                        replica_pending_jobs=[j for j,d in self.jobs.items() if d.get('replication')!='verified'],
                        criterion_adoption_performed=False,goal_complete=False));return
                time.sleep(30)
            raise RuntimeError('Finite locked Test management ceiling exhausted; no scientific restart')
        except BaseException as e:
            atomic(self.output/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),automatic_retry=False));raise
        finally:self.save();self.pool.shutdown(wait=True);self.lock.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sdk',type=Path);p.add_argument('configuration',type=Path)
    p.add_argument('output',type=Path);p.add_argument('campaign');p.add_argument('lock_reference',type=Path)
    p.add_argument('proposal_reference',type=Path);p.add_argument('contract_admission',type=Path);p.add_argument('--resume',action='store_true');a=p.parse_args()
    TestManager(a.sdk,a.configuration,a.output,a.campaign,load(a.lock_reference),load(a.proposal_reference),load(a.contract_admission),resume=a.resume).run()
