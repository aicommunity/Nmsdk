"""Concrete primary requests for all 640 pinned method conditions.

Preparation starts no model. Existing scientific intents are retained and
excluded from launch requests, including the eight F resource pilots. Actual
per-condition numerical admission remains inside the scientific worker.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from .dendr_configuration import native_job
from .native_evidence import load,require

PREFIX=Path('Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2')
WORKER_FILES=('dendr_training_condition.py','dendr_postrestore.py','dendr_closed_publication.py',
    'dendr_numerics.py','dendr_frequency.py','contained_process.py','contained_runner.py')


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8')


def load_matrix(sdk):
    root=Path(sdk)/PREFIX/'method-matrix-source-v1';index=load(root/'index.json')
    records=index['conditions'];rows=[]
    require(len(records)==640,'condition_requests_full_matrix_required')
    for identity,record in sorted(records.items()):
        require(record['path']==identity+'.json','condition_requests_matrix_path')
        raw=(root/record['path']).read_bytes()
        require((len(raw),hashlib.sha256(raw).hexdigest())==(record['bytes'],record['sha256']),
            'condition_requests_matrix_bytes_changed')
        row=json.loads(raw);require(row['id']==identity,'condition_requests_matrix_identity');rows.append(row)
    require(Counter(r['variant'] for r in rows)=={'B':520,'F':40,'F1':40,'F5':40} and
        Counter(r['nominal_span_ms'] for r in rows)=={n:128 for n in (25,50,100,200,480)},
        'condition_requests_matrix_coverage')
    return rows


def concrete_job(condition,corpus,kernel,archive,job_id):
    primary=2000 if condition['receiver_capacity_f']==1e-9 else 20000
    require(corpus['frequency_hz']==primary,'condition_requests_wrong_primary_frequency')
    job=native_job(condition,corpus,kernel,archive,job_id)
    training=condition['training'];limit=training['physical_packet_limit'];reserve=training['reserved_final_and_restore_presentations']
    require((4+job['configuration']['search']['maximum_probes'])*6+reserve<=limit and
        reserve==(0 if condition['variant']=='B' else 60) and
        job['configuration']['search']['tolerances']==dict(amplitude_absolute=1e-5,
            amplitude_relative={'B':0.,'F':0.,'F1':.01,'F5':.05}[condition['variant']],
            sync=training['synchronization_tolerance_s']), 'condition_requests_search_contract')
    return job


def stage_primary(sdk,context,mass_admission,campaign):
    from .external_archive import resolve
    sdk=Path(sdk).resolve(strict=True);root=context.checked();gate=load(resolve(mass_admission,context))
    require(gate['kind']=='dendr_timelearner2_eight_profile_resource_admission' and gate['validity']=='valid' and
        gate['mass_series_admitted'] is True and len(gate['pilot_terminals'])==8,
        'condition_requests_eight_pilots_not_admitted')
    require(type(campaign) is str and campaign and len(campaign)<=32 and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign),'condition_requests_campaign_tag')
    sources=Path(__file__).parent
    workers={name:(sources/name).read_bytes() for name in WORKER_FILES}
    matrix=load_matrix(sdk);rows=[];corpora={};templates={}
    for condition in matrix:
        frequency=2000 if condition['receiver_capacity_f']==1e-9 else 20000
        key=(condition['nominal_span_ms'],frequency)
        if key not in corpora:corpora[key]=load(sdk/PREFIX/'measured-corpus-v1'/f'span{key[0]}-f{key[1]}.json')
        cap='1000' if condition['receiver_capacity_f']==1e-9 else '25'
        profile=(condition['method'],condition['normalization'],cap)
        if profile not in templates:
            pilot='resource-pilot-'+profile[0]+'-'+profile[1]+'-c'+cap+'pf-f'+str(frequency)+'-20261207-a1'
            path=root/'incoming'/pilot
            declaration=load(path/'request.json')
            for name in ('kernel.json','receiver-archive.json'):
                require(hashlib.sha256((path/name).read_bytes()).hexdigest()==declaration['files'][name],
                    'condition_requests_profile_source_changed')
            templates[profile]=(declaration,load(path/'kernel.json'),load(path/'receiver-archive.json'))
        original,kernel,archive=templates[profile]
        intent=root/'runs/study-control/scientific-intents'/(condition['id']+'-f'+str(frequency)+'.json')
        if intent.exists():
            raw=intent.read_bytes();existing=json.loads(raw)
            require(existing['condition_id']==condition['id'] and existing['frequency_hz']==frequency,
                'condition_requests_existing_intent_identity')
            rows.append(dict(condition_id=condition['id'],frequency_hz=frequency,status='existing_intent_preserved',
                existing_job_id=existing['job_id'],intent_sha256=hashlib.sha256(raw).hexdigest()))
            continue
        job_id='train-'+condition['id']+'-f'+str(frequency)+'-'+campaign
        corpus=corpora[key];job=concrete_job(condition,corpus,kernel,archive,job_id)
        values={'condition.json':condition,'corpus.json':corpus,'kernel.json':kernel,'receiver-archive.json':archive,'job.json':job}
        files={name:encoded(value) for name,value in values.items()}
        files.update({name:raw for name,raw in workers.items() if name!='dendr_training_condition.py'})
        admissions=dict(original['admissions'],mass_resources=mass_admission)
        q=dict(kind='dendr_timelearner2_condition_Train',schema_version=1,job_id=job_id,unit='dendr-timelearner2-'+job_id,
            worker_sha256=hashlib.sha256(workers['dendr_training_condition.py']).hexdigest(),
            files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()},
            archive_id=context.archive_id,storage_id=context.storage_id,condition_id=condition['id'],
            admissions=admissions,resource_pilot=False,included_in_method_conditions_640=True,
            technical_repeat=False,technical_retry=False,actual_initial_graph_requires_private_numerical_preview=True)
        files['dendr_training_condition.py']=workers['dendr_training_condition.py'];files['request.json']=encoded(q)
        destination=root/'incoming'/job_id
        destination.mkdir(exist_ok=True)
        for name,raw in files.items():
            target=destination/name
            if target.exists():require(target.read_bytes()==raw,'condition_requests_existing_packet_changed')
            else:
                with target.open('xb') as stream:stream.write(raw)
        require({p.name for p in destination.iterdir()}==set(files),'condition_requests_extra_packet_files')
        rows.append(dict(condition_id=condition['id'],frequency_hz=frequency,status='prepared_not_launched',
            job_id=job_id,request_sha256=hashlib.sha256(files['request.json']).hexdigest(),
            native_job_sha256=job['sha256'],variant=condition['variant'],physical_budget=condition['training']['physical_packet_limit']))
    require(len(rows)==640,'condition_requests_final_coverage')
    result=dict(kind='dendr_timelearner2_full_primary_request_index',schema_version=1,campaign=campaign,
        study_id=context.study_id,archive_id=context.archive_id,mass_resource_admission=mass_admission,
        conditions=rows,prepared=sum(r['status']=='prepared_not_launched' for r in rows),
        existing_intents_preserved=sum(r['status']=='existing_intent_preserved' for r in rows),
        scientific_trains_launched=0,automatic_retry=False,scientific_verdict=None)
    destination=root/'incoming'/('matrix-primary-'+campaign+'.json');raw=encoded(result)
    if destination.exists():require(destination.read_bytes()==raw,'condition_requests_index_changed')
    else:
        with destination.open('xb') as stream:stream.write(raw)
    return result


def stage_control(sdk,context,source_job_id,mass_admission,campaign):
    """One cold 20000 Hz request, bound to a valid pre-Test primary decision."""
    from .external_archive import resolve
    from .dendr_frequency import require_same_physical_corpus
    root=context.checked();sdk=Path(sdk).resolve(strict=True)
    require(source_job_id and '/' not in source_job_id and '\\' not in source_job_id and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign) and 0<len(campaign)<=32,
        'condition_control_request_scope')
    published=root/'runs'/source_job_id
    terminal_ref=load(published/'terminal.json.archive.json')
    result_ref=load(published/'scientific-result.json.archive.json')
    terminal=load(resolve(terminal_ref,context));previous=load(resolve(result_ref,context))
    require(terminal['execution']=='completed' and terminal['validity']=='valid' and
        previous['frequency_hz']==2000 and previous['frequency_control_20000_eligible'] is True and
        previous['frequency_decision_before_cal_or_test'] is True and previous['calibration_or_test_executed'] is False and
        previous['study_converged'] is False and previous['scientific_trains'] in (0,1),
        'condition_control_requires_valid_primary_decision')
    source=root/'incoming'/source_job_id
    condition=load(source/'condition.json');original=load(source/'request.json')
    old_corpus=load(source/'corpus.json');kernel=load(source/'kernel.json');archive=load(source/'receiver-archive.json')
    require(condition['id']==previous['condition_id'] and condition['receiver_capacity_f']==1e-9,
        'condition_control_wrong_preserved_condition')
    corpus=load(sdk/PREFIX/'measured-corpus-v1'/f"span{condition['nominal_span_ms']}-f20000.json")
    require_same_physical_corpus(old_corpus,corpus)
    intent=root/'runs/study-control/scientific-intents'/(condition['id']+'-f20000.json')
    if intent.exists():
        return dict(status='existing_control_intent_preserved',condition_id=condition['id'],intent=load(intent),scientific_trains_launched=0)
    gate=load(resolve(mass_admission,context))
    require(gate['kind']=='dendr_timelearner2_eight_profile_resource_admission' and gate['mass_series_admitted'] and
        gate['validity']=='valid','condition_control_resource_gate')
    job_id='control-'+condition['id']+'-f20000-'+campaign
    job=native_job(condition,corpus,kernel,archive,job_id)
    values={'condition.json':condition,'corpus.json':corpus,'original-corpus.json':old_corpus,
        'kernel.json':kernel,'receiver-archive.json':archive,'job.json':job}
    files={name:encoded(value) for name,value in values.items()}
    workers={name:(Path(__file__).parent/name).read_bytes() for name in WORKER_FILES}
    files.update({name:raw for name,raw in workers.items() if name!='dendr_training_condition.py'})
    q=dict(kind='dendr_timelearner2_condition_frequency_control',schema_version=2,job_id=job_id,
        unit='dendr-timelearner2-'+job_id,condition_id=condition['id'],archive_id=context.archive_id,storage_id=context.storage_id,
        worker_sha256=hashlib.sha256(workers['dendr_training_condition.py']).hexdigest(),
        files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()},
        admissions=dict(original['admissions'],mass_resources=mass_admission),resource_pilot=False,
        included_in_method_conditions_640=True,technical_repeat=False,technical_retry=False,
        primary_result=result_ref,primary_terminal=terminal_ref,
        primary_job=load(published/('training-job.json.archive.json' if previous['scientific_trains'] else 'numerical-job.json.archive.json')),
        decision='Mandatory cold control after valid numerical rejection or valid algorithm stop without declared convergence; decision uses no Cal/Test data.')
    files['dendr_training_condition.py']=workers['dendr_training_condition.py'];files['request.json']=encoded(q)
    destination=root/'incoming'/job_id;destination.mkdir(exist_ok=True)
    for name,raw in files.items():
        target=destination/name
        if target.exists():require(target.read_bytes()==raw,'condition_control_existing_packet_changed')
        else:
            with target.open('xb') as stream:stream.write(raw)
    require({p.name for p in destination.iterdir()}==set(files),'condition_control_extra_packet_files')
    return dict(status='prepared_not_launched',condition_id=condition['id'],frequency_hz=20000,job_id=job_id,
        native_job_sha256=job['sha256'],scientific_trains_launched=0)


if __name__=='__main__':
    from .dendr_study import contexts
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('sdk',type=Path)
    parser.add_argument('storage_configuration',type=Path);parser.add_argument('mass_admission_reference',type=Path)
    parser.add_argument('campaign');parser.add_argument('--source-job-id');a=parser.parse_args()
    context=contexts(load(a.storage_configuration))['primary'];reference=load(a.mass_admission_reference)
    result=(stage_control(a.sdk,context,a.source_job_id,reference,a.campaign) if a.source_job_id else
        stage_primary(a.sdk,context,reference,a.campaign))
    print(json.dumps({k:v for k,v in result.items() if k!='conditions'}))
