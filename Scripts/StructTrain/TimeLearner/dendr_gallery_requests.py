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
