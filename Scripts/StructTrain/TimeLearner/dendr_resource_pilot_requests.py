"""Prepare the three remaining 25pF resource pilots for admitted Jump12.

They are existing F/480ms/2048 conditions inside the 640, never extra models.
Preparation neither starts Native nor replaces an existing scientific intent.
"""
import argparse
import hashlib
from pathlib import Path

from .dendr_configuration import native_job
from .dendr_condition_requests import encoded
from .native_evidence import load,require


def stage_remaining_Jump12(context,profile):
    require(profile in ('classic-rs','branch-ns','branch-rs'),'resource_pilot_remaining_profile')
    root=context.checked();old='resource-pilot-'+profile+'-c25pf-f20000-20261207-a1'
    source=root/'incoming'/old;q=load(source/'request.json')
    for name in ('condition.json','corpus.json','kernel.json','receiver-archive.json'):
        require(hashlib.sha256((source/name).read_bytes()).hexdigest()==q['files'][name],
            'resource_pilot_original_profile_changed')
    condition,corpus,kernel,archive=[load(source/n) for n in
        ('condition.json','corpus.json','kernel.json','receiver-archive.json')]
    require(condition['variant']=='F' and condition['nominal_span_ms']==480 and
        condition['method']+'-'+condition['normalization']==profile and
        condition['receiver_capacity_f']==25e-12 and corpus['frequency_hz']==20000 and
        condition['training']['physical_packet_limit']==2048,'resource_pilot_wrong_existing_condition')
    intent=root/'runs/study-control/scientific-intents'/(condition['id']+'-f20000.json')
    if intent.exists():return dict(status='existing_scientific_intent_preserved',intent=load(intent),scientific_trains_launched=0)
    template=load(root/'incoming/resource-pilot-classic-ns-c25pf-f20000-20261210-a1/request.json')
    require(template['schema_version']==3 and template['worker_host']=='Jump12' and
        template['verified_restoration_location']=='executor_local','resource_pilot_Jump12_layout_not_declared')
    job='resource-pilot-'+profile+'-c25pf-f20000-20261210-a1'
    q=dict(q,schema_version=3,worker_host='Jump12',verified_restoration_location='executor_local',
        job_id=job,unit='dendr-timelearner2-'+job,runtime_admission=template['runtime_admission'],
        resource_pilot=True,technical_repeat=False,technical_retry=False,
        included_in_method_conditions_640=True,original_unexecuted_preparation=old)
    names=('dendr_resource_pilot.py','dendr_postrestore.py','dendr_closed_publication.py',
        'contained_process.py','contained_runner.py')
    files={name:(Path(__file__).parent/name).read_bytes() for name in names}
    files.update({name:(source/name).read_bytes() for name in
        ('condition.json','corpus.json','kernel.json','receiver-archive.json')})
    actual_job=native_job(condition,corpus,kernel,archive,job);files['job.json']=encoded(actual_job)
    q['worker_sha256']=hashlib.sha256(files['dendr_resource_pilot.py']).hexdigest()
    q['files']={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items() if name!='dendr_resource_pilot.py'}
    files['request.json']=encoded(q);destination=root/'incoming'/job;destination.mkdir(exist_ok=True)
    for name,raw in files.items():
        target=destination/name
        if target.exists():require(target.read_bytes()==raw,'resource_pilot_prepared_packet_changed')
        else:
            with target.open('xb') as stream:stream.write(raw)
    require({p.name for p in destination.iterdir()}==set(files),'resource_pilot_extra_prepared_file')
    return dict(status='prepared_not_launched',job_id=job,condition_id=condition['id'],frequency_hz=20000,
        request_sha256=hashlib.sha256(files['request.json']).hexdigest(),native_job_sha256=actual_job['sha256'],
        initial_model_revision=q['initial_model_revision'],scientific_trains_launched=0)


def stage_M40_control(context):
    """The already required cold control of the first real 1nF resource pilot."""
    root=context.checked();old='frequency-control-classic-ns-c1000pf-f20000-20261207-a1'
    source=root/'incoming'/old;q=load(source/'request.json')
    require(q['kind']=='dendr_timelearner2_frequency_control' and q['schema_version']==2,
        'M40_control_requires_existing_cold_preparation')
    for name,sha in q['files'].items():
        require(hashlib.sha256((source/name).read_bytes()).hexdigest()==sha,'M40_control_original_packet_changed')
    condition,corpus,kernel,archive=[load(source/n) for n in ('condition.json','corpus.json','kernel.json','receiver-archive.json')]
    require(condition['id']=='dtl2_classic_span480_c1000pf_ns_canonical_b2048_f' and corpus['frequency_hz']==20000,
        'M40_control_wrong_declared_condition')
    intent=root/'runs/study-control/scientific-intents'/(condition['id']+'-f20000.json')
    if intent.exists():return dict(status='existing_scientific_intent_preserved',intent=load(intent),scientific_trains_launched=0)
    from .external_archive import resolve
    previous=load(resolve(q['primary_result'],context));closed=load(resolve(q['primary_terminal'],context))
    require(closed['execution']=='completed' and closed['validity']=='valid' and previous['full_source_join_verified'] and
        previous['study_converged'] is False and previous['frequency_control_20000_eligible'] is True and
        previous['frequency_decision_before_cal_or_test'] is True and previous['calibration_or_test_executed'] is False,
        'M40_control_not_bound_to_preCal_stop')
    job='frequency-control-classic-ns-c1000pf-f20000-m40-20261210-a1'
    names=('dendr_resource_pilot.py','dendr_postrestore.py','dendr_closed_publication.py','contained_process.py','contained_runner.py')
    files={name:(Path(__file__).parent/name).read_bytes() for name in names}
    files.update({name:(source/name).read_bytes() for name in
        ('condition.json','corpus.json','original-corpus.json','kernel.json','receiver-archive.json')})
    actual_job=native_job(condition,corpus,kernel,archive,job);files['job.json']=encoded(actual_job)
    q=dict(q,schema_version=4,worker_host='M40',verified_restoration_location='executor_local',job_id=job,
        unit='dendr-timelearner2-'+job,runtime_admission=load(root/'runs/m40-relocated-runtime-gate-20261210-a1/admission.json.archive.json'),
        original_unexecuted_preparation=old,resource_pilot=False,technical_repeat=False,technical_retry=False,
        worker_sha256=hashlib.sha256(files['dendr_resource_pilot.py']).hexdigest(),
        files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items() if name!='dendr_resource_pilot.py'},
        resource_layout=dict(Main_memory_GiB=24,Main_disk_GiB=96,primary_disk_GiB=1,
            source_ceiling_GiB=32,primary_archive_ceiling_bytes=1024**3-16*1024**2,local_floor_GiB=64))
    files['request.json']=encoded(q);destination=root/'incoming'/job;destination.mkdir(exist_ok=True)
    for name,raw in files.items():
        target=destination/name
        if target.exists():require(target.read_bytes()==raw,'M40_control_existing_preparation_changed')
        else:
            with target.open('xb') as stream:stream.write(raw)
    require({p.name for p in destination.iterdir()}==set(files),'M40_control_extra_preparation_file')
    return dict(status='prepared_not_launched',job_id=job,condition_id=condition['id'],frequency_hz=20000,
        request_sha256=hashlib.sha256(files['request.json']).hexdigest(),native_job_sha256=actual_job['sha256'],
        resource_layout=q['resource_layout'],initial_model_revision=q['initial_model_revision'],scientific_trains_launched=0)


if __name__=='__main__':
    import json
    from .dendr_study import contexts
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('storage_configuration',type=Path)
    parser.add_argument('profile',choices=('classic-rs','branch-ns','branch-rs'));a=parser.parse_args()
    print(json.dumps(stage_remaining_Jump12(contexts(load(a.storage_configuration))['primary'],a.profile)))
