"""Prepare immutable figure packets for retained Cal; never run a model."""
import hashlib
import json
from pathlib import Path
from .external_archive import resolve
from .native_evidence import load,require


def stage_Cal_figures(context,Cal_job_id,job_id,*,worker_host="Elder"):
    require(worker_host in ("Elder","M40"),"Cal_figure_worker_host_not_admitted")
    for value in (Cal_job_id,job_id):
        require(type(value) is str and 0<len(value)<=180 and
            all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in value),'Cal_figure_request_identity')
    root=context.checked();published=root/'runs'/Cal_job_id
    terminal_ref=load(published/'terminal.json.archive.json');result_ref=load(published/'scientific-result.json.archive.json')
    terminal=load(resolve(terminal_ref,context));result=load(resolve(result_ref,context))
    require(terminal['execution']=='completed' and terminal['validity']=='valid' and
        result['kind']=='dendr_timelearner2_Cal_result' and result['Test_launched'] is False and
        result['scientific_trains']==0 and result['physical_windows'] in (17,51),'Cal_figures_require_real_closed_Cal')
    phase_ref=load(published/'characterisation-result.json.archive.json')
    phase=load(resolve(phase_ref,context))
    require(phase['physical_windows']==17 and phase['full_primary_checked'] and
        phase['metrics']['validity']=='valid','Cal_figures_require_complete_characterisation')
    require(terminal['condition_id']==result['condition_id'] and terminal['frequency_hz']==result['frequency_hz'],
        'Cal_figure_terminal_result_identity')
    index=load(resolve(terminal['publication']['references']['bundle/bundle.json'],context))
    for member,ref in [('controller/result.json',result_ref),
        ('controller/cases/characterisation/independent-evaluation.json',phase_ref)]:
        require(index['members'][member]==dict(bytes=ref['bytes'],sha256=ref['sha256']),
            'Cal_figure_retained_source_index_join')
    plot_environment=None
    if worker_host=='M40':
        plot_environment=load(root/'runs/m40-gallery-environment-setup-20261210-a1/environment.json.archive.json')
        environment=load(resolve(plot_environment,context))
        require(environment['validity']=='valid' and environment['versions']['matplotlib']=='3.10.9' and
            environment['source_unchanged'] and environment['native_model_calls']==0,'Cal_figure_M40_environment_not_qualified')
    source=Path(__file__).parent
    files={name:(source/relative).read_bytes() for name,relative in [
        ('worker.py','dendr_first_gallery.py'),('dendr_figure_sources.py','dendr_figure_sources.py'),
        ('dendr_figure_scales.py','dendr_figure_scales.py'),('renderer.py','publications/plot_algorithm_trials.py')]}
    q=dict(kind='dendr_timelearner2_Cal_figure_request',schema_version=1,job_id=job_id,
        unit='dendr-timelearner2-'+job_id,worker_host=worker_host,plot_environment=plot_environment,archive_id=context.archive_id,storage_id=context.storage_id,
        Cal_job_id=Cal_job_id,Cal_terminal=terminal_ref,Cal_result=result_ref,characterisation_result=phase_ref,
        condition_id=result['condition_id'],frequency_hz=result['frequency_hz'],
        files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()},
        source_phase='characterisation',maximum_observations=17,native_model_calls=0,Test_launched=False)
    files['request.json']=(json.dumps(q,indent=2,allow_nan=False)+'\n').encode()
    output=root/'incoming'/job_id;output.mkdir(exist_ok=True)
    for name,raw in files.items():
        path=output/name
        if path.exists():require(path.read_bytes()==raw,'Cal_figure_existing_packet_changed')
        else:
            with path.open('xb') as stream:stream.write(raw)
    require({p.name for p in output.iterdir()}==set(files),'Cal_figure_packet_extra_files')
    return dict(job_id=job_id,request_sha256=hashlib.sha256(files['request.json']).hexdigest(),
        status='prepared_not_launched',native_model_calls=0)


def stage_phase_figures(context,source_job_id,phase,job_id,*,worker_host='M40'):
    """Bind one real closed phase; never invent missing Test or Cal windows."""
    from .dendr_gallery_phases import profile,check_phase,source_is_compatible
    resources=profile(phase,worker_host)
    require(worker_host in ('Elder','M40','Worker4'),'phase_figure_worker_host_not_admitted')
    for value in (source_job_id,job_id):
        require(type(value) is str and 0<len(value)<=180 and
            all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in value),'phase_figure_request_identity')
    root=context.checked();published=root/'runs'/source_job_id
    terminal_ref=load(published/'terminal.json.archive.json');result_ref=load(published/'scientific-result.json.archive.json')
    terminal=load(resolve(terminal_ref,context));result=load(resolve(result_ref,context))
    require(terminal['execution']=='completed' and terminal['validity']=='valid','phase_gallery_source_not_closed')
    source_is_compatible(result,phase)
    require(terminal['condition_id']==result['condition_id'] and terminal['frequency_hz']==result['frequency_hz'],
        'phase_gallery_source_identity')
    if phase in ('Test','Historical','ColdTarget'):
        from .dendr_evaluation_lock import check
        lock=load(resolve(result['preTest_lock'],context));proposal=load(resolve(result['variant_proposal'],context))
        require(lock['proposal_reference']==result['variant_proposal'],'phase_gallery_proposal_reference_changed')
        check(lock,proposal,identity=result['condition_id'],frequency=result['frequency_hz'],
            Cal_result=result['Cal_result'],frozen_model=result['frozen_model'])
    phase_ref=load(published/(phase+'-result.json.archive.json'));scored=load(resolve(phase_ref,context));check_phase(scored,phase)
    index=load(resolve(terminal['publication']['references']['bundle/bundle.json'],context))
    require(sum(r['bytes'] for r in index['members'].values())<=resources['source_expanded_ceiling_bytes'] and
        index['archive_bytes']<=resources['source_expanded_ceiling_bytes'],'phase_gallery_source_size_not_admitted')
    for member,ref in [('controller/result.json',result_ref),
        ('controller/cases/'+phase+'/independent-evaluation.json',phase_ref)]:
        require(index['members'][member]==dict(bytes=ref['bytes'],sha256=ref['sha256']),
            'phase_gallery_retained_source_index_join')
    environment_ref=None
    if worker_host in ('M40','Worker4'):
        environment_job=('worker4' if worker_host=='Worker4' else 'm40')+'-gallery-environment-setup-20261210-a1'
        environment_ref=load(root/'runs'/environment_job/'environment.json.archive.json')
        environment=load(resolve(environment_ref,context))
        require(environment['validity']=='valid' and environment['versions']['matplotlib']=='3.10.9' and
            environment['source_unchanged'] and environment['native_model_calls']==0,'phase_gallery_plot_environment_not_admitted')
        require(environment.get('worker_host','M40')==worker_host,'phase_gallery_environment_wrong_executor')
    source=Path(__file__).parent
    files={name:(source/relative).read_bytes() for name,relative in [
        ('worker.py','dendr_first_gallery.py'),('dendr_figure_sources.py','dendr_figure_sources.py'),
        ('dendr_figure_scales.py','dendr_figure_scales.py'),('dendr_gallery_phases.py','dendr_gallery_phases.py'),
        ('renderer.py','publications/plot_algorithm_trials.py')]}
    q=dict(kind='dendr_timelearner2_retained_phase_figure_request',schema_version=2,job_id=job_id,
        unit='dendr-timelearner2-'+job_id,worker_host=worker_host,plot_environment=environment_ref,
        archive_id=context.archive_id,storage_id=context.storage_id,source_job_id=source_job_id,
        source_terminal=terminal_ref,source_result=result_ref,phase_result=phase_ref,source_phase=phase,
        condition_id=result['condition_id'],frequency_hz=result['frequency_hz'],execution_profile=resources,
        files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()},native_model_calls=0)
    files['request.json']=(json.dumps(q,indent=2,allow_nan=False)+'\n').encode()
    output=root/'incoming'/job_id;output.mkdir(exist_ok=True)
    for name,raw in files.items():
        path=output/name
        if path.exists():require(path.read_bytes()==raw,'phase_gallery_existing_packet_changed')
        else:
            with path.open('xb') as stream:stream.write(raw)
    require({p.name for p in output.iterdir()}==set(files),'phase_gallery_packet_extra_files')
    return dict(job_id=job_id,request_sha256=hashlib.sha256(files['request.json']).hexdigest(),
        source_phase=phase,observations=resources['observations'],status='prepared_not_launched',native_model_calls=0)
