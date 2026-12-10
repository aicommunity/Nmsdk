"""Finite snapshot of closed Cal galleries on Worker4, with two-copy retirement.

Windows orchestrates opaque transfers and compact metadata only. Every full
source reader, renderer and deletion verifier runs in its own positive Main
reservation on Worker4. This program never launches Native or unseals Test.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from .dendr_study import contexts
from .dendr_gallery_requests import stage_phase_figures
from .dendr_case_replication import replicate_case
from .external_archive import resolve
from .native_evidence import load,require


def encoded(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def atomic(path,value):
    temporary=path.with_name(path.name+'.next');temporary.write_bytes(encoded(value));os.replace(temporary,path)


def retained_gallery_key(publication_job,result,root,primary):
    # Two explicitly named early publications predate the typed gallery schema.
    # Reuse their exact terminal binding only after checking the archived packet
    # index; do not infer identity from a similar condition or model name.
    legacy={'first-cal-gallery-publication-20261210-a1':'first-cal-gallery-20261210-a1',
        'cal-gallery-classic-rs1nf-publication-20261210-a1':'cal-gallery-classic-rs1nf-20261210-a1'}
    if result.get('kind')!='dendr_timelearner2_closed_gallery_publication' and publication_job not in legacy:return None
    require(result['execution']=='completed' and result['validity']=='valid' and result['native_model_calls']==0 and
        result['packing']['verification']['all_original_bytes_verified'] is True and
        result['restoration']['archive_members_verified']==result['packing']['verification']['files'],
        'gallery_batch_invalid_existing_publication')
    source=result.get('source_job',legacy.get(publication_job))
    require(source and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in source),'gallery_batch_existing_source_identity')
    raw=(root/'incoming'/source/'request.json').read_bytes();q=json.loads(raw)
    index=load(resolve(result['references']['bundle/bundle.json'],primary))
    require(index['members']['controls/request.json']==dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
        'gallery_batch_existing_controls_not_archived')
    terminal=q.get('source_terminal',q.get('Cal_terminal'))
    require(terminal is not None,'gallery_batch_existing_terminal_not_bound')
    return terminal['sha256'],q.get('source_phase','characterisation')


def prepare(configuration,matrix_state,campaign):
    require(0<len(campaign)<=20 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign),'gallery_batch_campaign_identity')
    c=contexts(configuration);root=c['primary'].checked();done=set()
    for path in (root/'runs').glob('*/publication.json.archive.json'):
        ref=load(path);require(ref['bytes']<=65536,'gallery_batch_compact_publication_required')
        result=load(resolve(ref,c['primary']))
        key=retained_gallery_key(path.parent.name,result,root,c['primary'])
        if key is not None:done.add(key)
    selected=[]
    for job in matrix_state['jobs'].values():
        if job['phase']!='Cal' or job['state']!='complete':continue
        r=load(resolve(job['result_reference'],c['primary']))
        require(r['kind']=='dendr_timelearner2_Cal_result' and r['physical_windows'] in (17,51) and
            r['scientific_trains']==0 and r['Test_launched'] is False,'gallery_batch_source_not_closed_Cal')
        phases=('characterisation',) if r['physical_windows']==17 else ('characterisation','candidate','confirmation')
        terminal=load(root/'runs'/job['job_id']/'terminal.json.archive.json')
        selected.extend((job['job_id'],phase) for phase in phases if (terminal['sha256'],phase) not in done)
    require(0<len(selected)<=80 and len(set(selected))==len(selected),'gallery_batch_finite_nonduplicate_snapshot')
    source=Path(__file__).parent;entries=[]
    for i,(cal,phase) in enumerate(selected,1):
        tail=campaign+'-'+str(i).zfill(3)+'-worker4'
        producer='cal-gallery-'+tail;publisher='cal-gallery-publication-'+tail;retirement='cal-gallery-retirement-'+tail
        staged=stage_phase_figures(c['primary'],cal,phase,producer,worker_host='Worker4')
        pub=root/'incoming'/publisher;pub.mkdir();raw=(source/'dendr_gallery_publication.py').read_bytes();(pub/'publisher.py').write_bytes(raw)
        files={n:(source/p).read_bytes() for n,p in [('worker.py','dendr_gallery_retirement_worker.py'),
            ('retirement.py','dendr_gallery_retirement.py'),('tests.py','tests/test_dendr_gallery_retirement.py')]}
        q=dict(kind='dendr_timelearner2_gallery_retirement_request',schema_version=2,job_id=retirement,worker_host='Worker4',
            archive_id=c['primary'].archive_id,primary_storage_id=c['primary'].storage_id,replica_storage_id=c['replica'].storage_id,
            source_job=producer,publication_job=publisher,files={n:hashlib.sha256(r).hexdigest() for n,r in files.items()},native_model_calls=0)
        files['request.json']=encoded(q);out=root/'incoming'/retirement;out.mkdir()
        for n,r in files.items():(out/n).write_bytes(r)
        entries.append(dict(source_Cal=cal,source_phase=phase,producer_job=producer,publisher_job=publisher,
            retirement_job=retirement,producer_request_sha256=staged['request_sha256'],publisher_sha256=hashlib.sha256(raw).hexdigest(),
            retirement_request_sha256=hashlib.sha256(files['request.json']).hexdigest()))
    return dict(kind='dendr_timelearner2_finite_Cal_gallery_batch',schema_version=1,campaign=campaign,configuration=configuration,
        entries=entries,maximum_wall_seconds=86400,native_model_calls=0,Test_launched=False,
        scientific_training_retry_consumed=False,visual_review_automatic=False)


class Batch:
    def __init__(self,declaration,output,matrix_state):
        require(os.name=='nt','gallery_batch_management_host_required')
        self.d=declaration;self.output=Path(output);self.matrix_state=Path(matrix_state)
        require(self.d['kind']=='dendr_timelearner2_finite_Cal_gallery_batch' and self.d['schema_version']==1 and
            0<len(self.d['entries'])<=80 and self.d['maximum_wall_seconds']==86400 and self.d['native_model_calls']==0,'gallery_batch_declaration')
        self.c=contexts(self.d['configuration']);self.root=self.c['primary'].checked();self.output.mkdir(exist_ok=True)
        self.source=(Path(__file__).parent/'dendr_gallery_remote.py').read_text(encoding='utf8')
        compile(self.source,'frozen-gallery-remote','exec')
        self.state=load(self.output/'state.json') if (self.output/'state.json').exists() else dict(started_unix=time.time(),entries={},errors=[])

    def remote(self,entry,mode,action):
        p=dict(archive_id=self.c['primary'].archive_id,storage_id=self.c['primary'].storage_id,mode=mode,action=action)
        if mode=='plot':p.update(job_id=entry['producer_job'],request_sha256=entry['producer_request_sha256'])
        elif mode=='publish':p.update(job_id=entry['publisher_job'],publisher_sha256=entry['publisher_sha256'],producer_job=entry['producer_job'])
        else:p.update(job_id=entry['retirement_job'],request_sha256=entry['retirement_request_sha256'])
        code=self.source+'\nprint(json.dumps(execute(json.loads('+repr(json.dumps(p))+'))))\n'
        r=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12',
            'user@10.245.1.4','python3','-B','-'],input=code.encode(),capture_output=True,timeout=120,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if r.returncode==255:raise ConnectionError(r.stderr.decode(errors='replace'))
        require(r.returncode==0,'gallery_batch_remote_failure: '+r.stderr.decode(errors='replace'))
        return json.loads(r.stdout)

    def cal_waiting(self):
        # Give currently declared scientific Worker4 jobs the first opportunity.
        state=load(self.matrix_state)
        return any(j['worker_host']=='Worker4' and j['phase'] in ('Cal','Test') and
            j['state'] not in ('complete','failed') for j in state['jobs'].values())

    def save(self):
        self.state['recorded_unix']=time.time();atomic(self.output/'state.json',self.state)

    def wait(self,entry,mode):
        key=entry['producer_job'];row=self.state['entries'].setdefault(key,{})
        while time.time()<self.state['started_unix']+self.d['maximum_wall_seconds']:
            if (self.output/'STOP').exists():raise RuntimeError('Gallery batch stopped before further submission')
            try:
                result=self.remote(entry,mode,'observe')
                if result['state']=='absent' and not self.cal_waiting():result=self.remote(entry,mode,'start')
                row[mode]=result;self.save()
                if result['state']=='complete':return
                require(result['state']!='failed','gallery_batch_derivative_failed_no_automatic_retry')
            except (ConnectionError,subprocess.TimeoutExpired) as e:
                row['observation_unavailable']=repr(e);self.save()
            time.sleep(30)
        raise RuntimeError('Finite gallery wall budget exhausted; no models restarted')

    def replicate(self,job,label):
        receipt=replicate_case(self.c,job);require(receipt['status']=='verified','gallery_batch_replica_not_verified')
        atomic(self.output/(label+'.json'),receipt)

    def run(self,*,qualify_first=False):
        import msvcrt
        lock_path=self.root/'runs/study-control/gallery-manager.lock'
        with lock_path.open('a+b') as lock:
            if lock_path.stat().st_size==0:lock.write(b'0');lock.flush()
            lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            try:
                for i,entry in enumerate(self.d['entries'],1):
                    key=entry['producer_job']
                    if self.state['entries'].get(key,{}).get('completed'):continue
                    self.wait(entry,'plot');self.wait(entry,'publish')
                    self.replicate(entry['publisher_job'],str(i)+'-publication-replication')
                    # Preserve the producer controls and exact terminal separately.
                    published=self.root/'runs'/entry['publisher_job'];target=self.root/'runs'/key;target.mkdir(exist_ok=True)
                    raw=(published/'producer-terminal.json.archive.json').read_bytes();path=target/'terminal.json.archive.json'
                    if path.exists():require(path.read_bytes()==raw,'gallery_batch_producer_sidecar_changed')
                    else:path.write_bytes(raw)
                    self.replicate(key,str(i)+'-producer-replication')
                    self.wait(entry,'dry');self.replicate(entry['retirement_job'],str(i)+'-dry-replication')
                    self.wait(entry,'execute');self.replicate(entry['retirement_job'],str(i)+'-retirement-replication')
                    self.replicate(entry['publisher_job'],str(i)+'-final-publication-replication')
                    self.state['entries'][key]['completed']=True;self.save()
                    if qualify_first:
                        atomic(self.output/'qualification.json',dict(execution='completed',validity='valid',
                            qualified_first_gallery=key,declared_galleries=len(self.d['entries']),
                            publication_and_two_copy_retirement_complete=True,visually_reviewed=False,
                            native_model_calls=0,Test_launched=False,goal_complete=False))
                        return
                atomic(self.output/'terminal.json',dict(execution='completed',validity='valid',galleries=len(self.d['entries']),
                    all_two_copy_retirements_complete=True,visually_reviewed=False,native_model_calls=0,Test_launched=False,goal_complete=False))
            except BaseException as e:
                self.state['errors'].append(repr(e));self.save()
                atomic(self.output/'failure.json',dict(error=repr(e),native_model_calls=0,automatic_retry=False));raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('declaration',type=Path);p.add_argument('output',type=Path)
    p.add_argument('matrix_state',type=Path);p.add_argument('--qualify-first',action='store_true');a=p.parse_args()
    Batch(load(a.declaration),a.output,a.matrix_state).run(qualify_first=a.qualify_first)
