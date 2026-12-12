"""Finite Train/Cal campaign manager on .14; model work stays on servers.

This phase covers the complete 640-condition matrix and authorized cold
controls. It does not declare the research complete or authorize Test. Every
actual scientific operation uses an immutable packet and the server worker.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

from .dendr_condition_requests import load_matrix,stage_for_host
from .dendr_evaluation_requests import stage_Cal
from .dendr_resource_admission import build_admission
from .dendr_study import contexts
from .dendr_case_replication import replicate_case
from .dendr_execution_profiles import training_profile
from .dendr_remote_campaign import phase_resources,LAYOUTS
from .external_archive import resolve,store
from .native_evidence import load,require

HOSTS={'Elder':'10.245.1.11','M40':'10.245.1.17','Jump12':'10.245.1.12','Worker4':'10.245.1.4'}
GIB=1024**3


def encoded(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def atomic(path,value):
    temporary=path.with_name(path.name+'.next');temporary.write_bytes(encoded(value));os.replace(temporary,path)


def primary_frequency(condition):return 2000 if condition['receiver_capacity_f']==1e-9 else 20000


def case_key(identity,frequency):return identity+'-f'+str(frequency)


def priority(condition):
    comparison=condition['initial_state']['kind']=='canonical' and condition['training']['physical_packet_limit']==2048
    return (0 if comparison else 1,0 if primary_frequency(condition)==2000 else 1,
        condition['nominal_span_ms'],condition['method'],condition['normalization'],
        {'B':0,'F':1,'F1':2,'F5':3}[condition['variant']],condition['id'])


def fits(resources,host,need):
    return (resources['main_available']['slots']>=1 and
        resources['main_available']['memory_bytes']>=need['memory'] and
        resources['main_available']['disk_bytes']>=need['disk'] and
        resources['primary_available']['disk_bytes']>=need['primary'] and
        resources['actual_available_memory']>=need['memory']+GIB and
        resources['actual_local_free']>=need['disk']+LAYOUTS[host][3]*GIB and
        resources['actual_primary_free']>=need['primary']+64*GIB)


def cal_need(host,frequency,compact=False):
    if compact:
        require(host=='Worker4' and frequency==2000,'finite_compact_Cal_host_frequency')
        return dict(memory=4*GIB,disk=2*GIB+128*1024**2,primary=3*GIB+128*1024**2,parent=2*GIB)
    return phase_resources(dict(kind='dendr_timelearner2_condition_Cal',source_frequency_hz=frequency,
        executor_local_restoration=host in ('Jump12','M40')),host)


def parallel_admission_ready(host,jobs,resources,cleanup):
    """A second operation needs a live owned reservation, not just a live PID."""
    if host in cleanup:return False
    pending=[d for d in jobs.values() if d['worker_host']==host and d['state'] not in ('complete','failed','held_runtime_qualification')]
    if len(pending)>=2 or any(d['state']!='live' for d in pending):return False
    held={r['job_id']:r for r in resources.get('held',[])}
    return all(held.get('dtl2-'+d['job_id'],{}).get('owner_status')=='identity_live' for d in pending)


class Manager:
    def __init__(self,sdk,configuration,output,campaign,*,resume=False):
        require(os.name=='nt','finite_matrix_manager_requires_management_Windows_host')
        self.sdk=sdk.resolve(strict=True);self.output=output;self.campaign=campaign
        self.contexts=contexts(load(configuration));self.primary=self.contexts['primary'];self.root=self.primary.checked()
        require(campaign and len(campaign)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign),
            'finite_matrix_campaign_identity')
        self.matrix=sorted(load_matrix(self.sdk),key=priority);self.conditions={c['id']:c for c in self.matrix}
        require(len(self.conditions)==640,'finite_matrix_requires_all_640_conditions')
        if resume:require(output.is_dir(),'finite_matrix_resume_output_missing')
        else:output.mkdir()
        self.jobs={};self.errors=[];self.mass=None;self.cleanup={};self.pool=ThreadPoolExecutor(max_workers=4)
        self.remote_source='\n'.join((Path(__file__).parent/n).read_text(encoding='utf8')
            for n in ('dendr_retire_case.py','dendr_parallel_capacity.py','dendr_remote_campaign.py'))
        compile(self.remote_source,'frozen-campaign-remote','exec')
        self.flags=getattr(subprocess,'CREATE_NO_WINDOW',0);self.last_fleet=0.;self.started=time.time()
        if resume:
            state=load(output/'state.json');self.jobs=state['jobs'];self.errors=state['errors'];self.mass=state['mass_admission']
            self.started=state['started_unix']
        self.lock=(self.root/'runs/study-control/matrix-manager.lock').open('a+b')
        import msvcrt
        self.lock.seek(0)
        if not self.lock.read(1):self.lock.write(b'0');self.lock.flush()
        self.lock.seek(0);msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
        owner=dict(pid=os.getpid(),started_unix=time.time(),output=str(output),campaign=campaign,
            phase='complete_matrix_Train_Cal',maximum_primary_conditions=640,maximum_frequency_Trains=1280,
            automatic_scientific_retry=False,Test_authorized=False)
        atomic(output/'owner.json',owner);atomic(self.root/'runs/study-control/matrix-manager.json',owner)

    def event(self,**value):
        with (self.output/'events.jsonl').open('a',encoding='utf8') as stream:
            stream.write(json.dumps(dict(unix=time.time(),**value),allow_nan=False)+'\n')

    def save(self):
        value=dict(kind='dendr_timelearner2_finite_matrix_manager_state',schema_version=1,
            started_unix=self.started,jobs=self.jobs,errors=self.errors,
            mass_admission=self.mass,goal_complete=False,Test_launched=False)
        digest=hashlib.sha256(encoded(value)).hexdigest()
        if digest==getattr(self,'last_saved_digest',None):return
        atomic(self.output/'state.json',dict(value,recorded_unix=time.time()));self.last_saved_digest=digest

    def remote(self,host,action,descriptor=None,**extra):
        payload=dict(worker_host=host,action=action,archive_id=self.primary.archive_id,storage_id=self.primary.storage_id,**extra)
        if descriptor:payload.update(job_id=descriptor['job_id'],request_sha256=descriptor['request_sha256'])
        if action=='retire':payload['replica_storage_id']=self.contexts['replica'].storage_id
        program=self.remote_source+'\nprint(json.dumps(execute(json.loads('+repr(json.dumps(payload))+'))))\n'
        compile(program,'actual-campaign-remote-call','exec')
        args=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8']
        if host!='Jump12':args+=['-J','user@10.245.1.12']
        r=subprocess.run([*args,'user@'+HOSTS[host],'python3','-B','-'],input=program.encode(),
            capture_output=True,timeout=1800 if action=='retire' else 120,creationflags=self.flags)
        if r.returncode==255:raise ConnectionError(r.stderr.decode(errors='replace'))
        if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace'))
        return json.loads(r.stdout)

    def describe(self,job):
        if job in self.jobs:return self.jobs[job]
        incoming=self.root/'incoming'/job;raw=(incoming/'request.json').read_bytes();q=json.loads(raw)
        kind=q['kind'];cal=kind.endswith('_Cal');host=q.get('worker_host')
        if host is None:host='Jump12' if kind=='dendr_timelearner2_first_condition_Cal' or q['schema_version']==3 else 'Elder'
        require(host in HOSTS,'finite_matrix_unknown_existing_host')
        identity=q.get('condition_id')
        if identity is None:
            ref=load(self.root/'runs'/job/'scientific-result.json.archive.json');identity=load(resolve(ref,self.primary))['condition_id']
        require(identity in self.conditions,'finite_matrix_foreign_condition')
        frequency=load(incoming/'corpus.json')['frequency_hz'];key=case_key(identity,frequency)
        d=dict(job_id=job,worker_host=host,request_sha256=hashlib.sha256(raw).hexdigest(),
            condition_id=identity,frequency_hz=frequency,key=key,phase='Cal' if cal else 'Train',
            conditional_frequency_control=frequency!=primary_frequency(self.conditions[identity]),
            state='known',submitted={},cleanup_done=False)
        self.jobs[job]=d;return d

    def discover(self):
        for folder in ('scientific-intents','dispatch-intents','evaluation-intents','Cal-dispatch-intents',
                       'technical-retry-dispatch-intents','technical-retry-intents'):
            directory=self.root/'runs/study-control'/folder
            for path in directory.glob('*.json'):
                value=load(path)
                if 'job_id' in value:
                    job=value['job_id']
                    if job in self.jobs:continue
                    request=load(self.root/'incoming'/job/'request.json')
                    if request['kind']=='dendr_timelearner2_locked_condition_Test':continue
                    self.describe(job)

    def completed(self,phase):
        result={}
        for d in self.jobs.values():
            if d['phase']==phase and d['state']=='complete':
                require(d['key'] not in result or result[d['key']]['job_id']==d['job_id'],'finite_matrix_duplicate_actual_result')
                result[d['key']]=d
        return result

    def submit(self,d,preflight):
        if (self.output/'STOP').exists():return
        phase='preflight' if preflight else 'run';d['submitted'][phase]=True;self.save()
        try:r=self.remote(d['worker_host'],'start',d,preflight=preflight)
        except (ConnectionError,subprocess.TimeoutExpired):
            self.event(job_id=d['job_id'],state='submission_outcome_unobserved',phase=phase);return
        if r['state']=='deferred_resources':d['submitted'][phase]=False
        if r['state']!='deferred_resources' or d.get('last_submission_state')!=r['state']:
            self.event(job_id=d['job_id'],phase=phase,**r)
        d['last_submission_state']=r['state']
        self.save()

    def finish_source(self,d,r):
        reply=self.remote(d['worker_host'],'publish_lookups',d)
        published=self.root/'runs'/d['job_id']
        required=['terminal.json','scientific-result.json']
        if reply['state']=='deferred_resources':
            if not all((published/(n+'.archive.json')).exists() for n in required):return
        else:require(reply['state']=='lookups_retained','finite_matrix_lookup_retention_failed')
        ref=load(published/'scientific-result.json.archive.json')
        result=load(resolve(ref,self.primary));require(result['condition_id']==d['condition_id'] and
            result['frequency_hz']==d['frequency_hz'],'finite_matrix_retained_result_identity')
        if 'source_snapshot' in result or 'selected_frozen_model' in result:required.append('physical-model.json')
        if d['phase']=='Cal':
            phases=('characterisation','candidate','confirmation') if result['threshold_proposal_status']=='candidate' else ('characterisation',)
            required.extend(name+'-result.json' for name in phases)
        if not all((published/(n+'.archive.json')).exists() for n in required):return
        replication=replicate_case(self.contexts,d['job_id'])
        fields=('condition_id','frequency_hz','physical_windows','study_converged','scientific_trains',
            'frequency_control_20000_eligible','source_snapshot','threshold_proposal_status',
            'calibration_success','selected_model_revision','selected_threshold')
        d.update(state='complete',result_reference=ref,result={k:result[k] for k in fields if k in result},
            replication=replication['status'])
        self.event(job_id=d['job_id'],state='retained_and_completed',phase=d['phase'],
            physical_windows=result.get('physical_windows'),replication=replication['status'])
        self.save()

    def advance(self,d,*,allow_submission=True):
        if d['state'] in ('complete','failed'):return
        r=self.remote(d['worker_host'],'observe',d)
        state=r['state']
        if state in ('live','native_live_without_controller'):
            if d['state']!='live':self.event(job_id=d['job_id'],phase=d['phase'],**r)
            d['state']='live';return
        if state=='completed':
            if d['job_id']=='resource-pilot-branch-rs-c25pf-f20000-20261210-a1' and not (
                self.root/'runs'/('finalize-'+d['job_id'])/'summary.json.archive.json').exists():return
            self.finish_source(d,r);return
        if state=='stopped_without_valid_terminal':
            d.update(state='failed',failure=r);self.event(job_id=d['job_id'],**r);return
        require(state=='not_started','finite_matrix_unknown_remote_state')
        if d['submitted'].get('run'):
            d.update(state='failed',failure=dict(reason='submitted_run_handle_missing_without_terminal',automatic_retry=False))
            self.event(job_id=d['job_id'],**d['failure']);return
        if not allow_submission:return
        if d['phase']=='Train' and not self.train_frequency_admitted(d['frequency_hz']):
            if d['state']!='held_runtime_qualification':
                self.event(job_id=d['job_id'],state='held_runtime_qualification',
                    reason='Closed memory/wall failures require a new qualified runtime before unstarted 20000Hz Train')
            d['state']='held_runtime_qualification';return
        p=self.remote(d['worker_host'],'observe',d,preflight=True)
        if p['state']=='completed':self.submit(d,False)
        elif p['state']=='not_started' and not d['submitted'].get('preflight'):self.submit(d,True)
        elif p['state']=='live':d['state']='preflight_live'
        else:
            d.update(state='failed',failure=dict(reason='unresolved_preflight',observation=p,automatic_retry=False))
            self.event(job_id=d['job_id'],**d['failure'])

    def admit_mass(self):
        if self.mass is not None:return
        named=self.root/'runs/study-control/mass-resource-admission.json.archive.json'
        if named.exists():
            reference=load(named);value=load(resolve(reference,self.primary))
            require(build_admission(value['pilot_terminals'],self.primary)==value,'finite_matrix_existing_mass_gate_not_actual')
            self.mass=reference;return
        expected={'dtl2_'+method+'_span480_c'+cap+'pf_'+norm+'_canonical_b2048_f'
            for method in ('classic','branch') for cap in ('1000','25') for norm in ('ns','rs')}
        refs=[];done=self.completed('Train')
        for identity in sorted(expected):
            frequency=primary_frequency(self.conditions[identity]);d=done.get(case_key(identity,frequency))
            if d is None:return
            refs.append(load(self.root/'runs'/d['job_id']/'terminal.json.archive.json'))
        admission=build_admission(refs,self.primary);path=self.output/'mass-resource-admission.json'
        if path.exists():require(load(path)==admission,'finite_matrix_mass_admission_changed')
        else:path.write_bytes(encoded(admission))
        self.mass=store(path,self.primary)
        target=self.root/'runs/study-control/mass-resource-admission.json.archive.json'
        if target.exists():require(load(target)==self.mass,'finite_matrix_existing_mass_admission_changed')
        else:target.write_bytes(encoded(self.mass))
        self.event(state='all_eight_resource_profiles_admitted',reference=self.mass);self.save()

    def pending(self):
        train=self.completed('Train');cal=self.completed('Cal')
        reserved_train={d['key'] for d in self.jobs.values() if d['phase']=='Train'}
        reserved_cal={d['key'] for d in self.jobs.values() if d['phase']=='Cal'}
        primaries=[c for c in self.matrix if case_key(c['id'],primary_frequency(c)) not in reserved_train]
        controls=[d for d in train.values() if d['frequency_hz']==2000 and
            d['result'].get('frequency_control_20000_eligible') is True and
            case_key(d['condition_id'],20000) not in reserved_train]
        cals=[d for key,d in train.items() if key not in reserved_cal and
            d['result']['scientific_trains']==1 and 'source_snapshot' in d['result']]
        return primaries,controls,cals

    def train_frequency_admitted(self,frequency):
        from .dendr_runtime_resource_hold import training_allowed
        return training_allowed(self.primary,frequency)

    def compact_Cal(self,host,d):
        from .dendr_compact_calibration import BASELINES,INITIAL_REVISION
        if host!='Worker4' or d['frequency_hz']!=2000 or d['condition_id'] not in BASELINES:return False
        r=load(resolve(d['result_reference'],self.primary))
        return r.get('full_source_join_verified') is True and r.get('actual_model_revision')==INITIAL_REVISION

    def schedule(self,resources):
        primaries,controls,cals=self.pending()
        admitted={f:self.train_frequency_admitted(f) for f in (2000,20000)}
        primaries=[c for c in primaries if admitted[primary_frequency(c)]]
        controls=[d for d in controls if admitted[20000]]
        for host in ('Worker4','Elder','M40','Jump12'):
            if host not in resources or resources[host]['main_available']['slots']<1:continue
            if not parallel_admission_ready(host,self.jobs,resources[host],self.cleanup):continue
            ready_cal=next((d for d in cals if fits(resources[host],host,cal_need(host,d['frequency_hz'],self.compact_Cal(host,d)))),None)
            train_fits=False
            if host!='Worker4':
                profile=training_profile(host)
                train_fits=fits(resources[host],host,dict(memory=profile['worker_memory_bytes'],
                    disk=profile['worker_disk_bytes'],primary=profile['primary_disk_bytes']))
            # At most one newly bound job per worker per pass. The server
            # independently checks its entire real phase reserve before launch.
            if ready_cal is not None and (host=='Worker4' or len(cals)>=8 or self.mass is None or not train_fits or not (primaries or controls)):
                d=ready_cal;cals.remove(d);r=stage_Cal(self.sdk,self.primary,d['job_id'],host,self.campaign+'-'+host.lower(),compact=self.compact_Cal(host,d))
                if r['status']=='existing_Cal_intent_preserved':self.describe(r['intent']['job_id']);continue
                new=self.describe(r['job_id']);folder=self.root/'runs/study-control/Cal-dispatch-intents';folder.mkdir(exist_ok=True)
                path=folder/(new['key']+'.json')
                if path.exists():require(load(path)['job_id']==new['job_id'],'finite_matrix_Cal_dispatch_changed')
                else:path.write_bytes(encoded(dict(job_id=new['job_id'],key=new['key'],worker_host=host)))
                self.event(state='prepared_Cal',job_id=new['job_id'],worker_host=host);continue
            if host=='Worker4' or self.mass is None or not train_fits:continue
            comparison=[c for c in primaries if priority(c)[0]==0]
            if comparison:
                condition=comparison[0];primaries.remove(condition);source=None
            elif controls:
                previous=controls.pop(0);condition=self.conditions[previous['condition_id']];source=previous['job_id']
            elif primaries:condition=primaries.pop(0);source=None
            else:continue
            r=stage_for_host(self.sdk,self.primary,condition['id'],self.mass,host,self.campaign,source_job_id=source)
            if r['status']=='existing_scientific_intent_preserved':self.describe(r['intent']['job_id'])
            elif r['status']=='existing_dispatch_preserved':self.describe(r['binding']['job_id'])
            else:self.describe(r['job_id']);self.event(state='prepared_Train',job_id=r['job_id'],worker_host=host)
            require(len({d['key'] for d in self.jobs.values() if d['phase']=='Train'})<=1280,'finite_matrix_frequency_Train_ceiling')

    def prepare_parallel_capacity(self):
        for host in HOSTS:
            try:
                r=self.remote(host,'prepare_parallel_capacity')
                if r['state']=='idle_capacity_changed':self.event(worker_host=host,**r)
            except Exception as e:
                self.event(worker_host=host,state='parallel_capacity_preparation_unavailable',
                    error=repr(e),traceback=traceback.format_exc())

    def clean_derivatives(self,resources):
        for host,future in list(self.cleanup.items()):
            if not future.done():continue
            job_id=future.job_id;d=self.jobs[job_id]
            try:
                r=future.result()
                if r['state']=='derivatives_retired':
                    d['cleanup_done']=True;replicate_case(self.contexts,job_id)
                    self.event(job_id=job_id,state='verified_derivatives_retired',bytes=r['proof']['retired_bytes'])
            except Exception as e:
                d['cleanup_error']=repr(e);self.event(job_id=job_id,state='derivative_retirement_failed',error=repr(e))
            del self.cleanup[host]
        busy={d['worker_host'] for d in self.jobs.values() if d['state'] not in ('complete','failed')}
        for d in self.jobs.values():
            host=d['worker_host'];s=resources.get(host)
            if d['state']!='complete' or d.get('cleanup_done') or d.get('cleanup_error') or d['replication']!='verified':continue
            if host in self.cleanup or host in busy or s is None:continue
            if s['main_available']['slots']<1 or s['main_available']['disk_bytes']<64*1024**2:continue
            f=self.pool.submit(self.remote,host,'retire',d);f.job_id=d['job_id'];self.cleanup[host]=f

    def finished(self):
        primaries,controls,cals=self.pending()
        if primaries or controls or cals:return False
        return all(d['state'] in ('complete','failed') for d in self.jobs.values()) and not self.cleanup

    def qualify(self):
        """One actual metadata-only pass; never prepares or submits a model."""
        try:
            self.discover()
            for d in list(self.jobs.values()):self.advance(d,allow_submission=False)
            self.admit_mass();self.save()
            result=dict(kind='dendr_timelearner2_matrix_manager_metadata_qualification',schema_version=1,
                execution='completed',validity='valid',known_jobs=len(self.jobs),
                completed_Trains=len(self.completed('Train')),completed_Cals=len(self.completed('Cal')),
                live_jobs=[d['job_id'] for d in self.jobs.values() if d['state']=='live'],
                scientific_operations_submitted=0,all_640_declarations_checked=True,Test_launched=False)
            atomic(self.output/'qualification.json',result);return result
        finally:self.pool.shutdown(wait=True);self.lock.close()

    def run(self):
        deadline=self.started+1280*(112000+25200)+2*86400
        try:
            while time.time()<deadline:
                if (self.output/'STOP').exists():self.event(state='stopped_before_further_submissions');self.save();return
                self.primary.checked();self.discover()
                if time.monotonic()-self.last_fleet>=900:
                    name='fleet-'+str(int(time.time()))+'.json'
                    fleet=subprocess.run([sys.executable,'-B','-m','Scripts.StructTrain.TimeLearner.fleet_status',
                        '--workers','Elder','M40','Jump12','Worker4','--output',str(self.output/name)],
                        capture_output=True,timeout=60,creationflags=self.flags)
                    if fleet.returncode:self.event(state='fleet_readback_unavailable',stderr=fleet.stderr.decode(errors='replace'))
                    self.last_fleet=time.monotonic()
                for d in list(self.jobs.values()):
                    try:self.advance(d)
                    except (ConnectionError,subprocess.TimeoutExpired) as e:
                        self.event(job_id=d['job_id'],state='observation_unavailable',error=repr(e))
                    except Exception as e:
                        # No automatic scientific retry or frequency inference
                        # follows an operational failure. Other cases continue.
                        d.update(state='failed',failure=dict(error=repr(e),traceback=traceback.format_exc(),automatic_retry=False))
                        self.event(job_id=d['job_id'],state='manager_operation_failed',**d['failure'])
                self.admit_mass()
                self.prepare_parallel_capacity()
                resources={}
                futures={self.pool.submit(self.remote,h,'resources'):h for h in HOSTS}
                for f,h in futures.items():
                    try:resources[h]=f.result()
                    except Exception as e:self.event(worker_host=h,state='resource_observation_unavailable',error=repr(e))
                self.clean_derivatives(resources);self.schedule(resources);self.save()
                if self.finished():
                    atomic(self.output/'terminal.json',dict(execution='completed',validity='valid',
                        primary_conditions_considered=640,failed_jobs=[d['job_id'] for d in self.jobs.values() if d['state']=='failed'],
                        goal_complete=False,Test_launched=False,next_phase='independent_global_lock_Test_and_reports'))
                    return
                time.sleep(30)
            raise RuntimeError('Finite management wall ceiling exhausted; scientific operations are not restarted')
        except BaseException as e:
            atomic(self.output/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),automatic_scientific_retry=False));raise
        finally:self.save();self.pool.shutdown(wait=True);self.lock.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sdk',type=Path);p.add_argument('configuration',type=Path)
    p.add_argument('output',type=Path);p.add_argument('campaign');p.add_argument('--resume',action='store_true')
    p.add_argument('--qualify-only',action='store_true');a=p.parse_args()
    manager=Manager(a.sdk,a.configuration,a.output,a.campaign,resume=a.resume)
    if a.qualify_only:print(json.dumps(manager.qualify()))
    else:manager.run()
