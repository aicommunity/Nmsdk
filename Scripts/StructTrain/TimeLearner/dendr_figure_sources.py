"""Prepare bounded figure batches from byte-bound, independently scored DATA."""
import gc
import hashlib
import json
from pathlib import Path
import sys

from .native_evidence import load,require,number
from .runtime import file_record
from .external_archive import validate_reference


def prepare_phase(case,index,primary,member_prefix,output,group,main,lease,*,expected_phase=None):
    require(sys.platform=='linux','dendr_figure_sources_require_compute_server')
    owned=main.owned_lease(lease['token'])
    require(owned['state']=='held' and owned['demands']['slots']>=1 and
        owned['demands']['memory_bytes']>=1024**3,'dendr_figure_sources_positive_Main')
    validate_reference(primary);case=Path(case).resolve(strict=True);output=Path(output)
    require(not output.exists() and group and '\\' not in member_prefix and
        not member_prefix.startswith('/') and '..' not in member_prefix.split('/'),'dendr_figure_source_scope')
    def bound(relative):
        path=case/relative;r=file_record(path)
        require(index['members'][member_prefix+'/'+relative]==dict(bytes=r['size'],sha256=r['sha256']),
            'dendr_figure_archived_member_changed')
        return path,r
    scored,_=bound('independent-evaluation.json');score=load(scored)
    job_path,_=bound('job.json');job=load(job_path);revision=job['source_model_data']['model_revision']
    if expected_phase is not None:
        from .dendr_gallery_phases import check_phase
        check_phase(score,expected_phase)
    if expected_phase=='ColdTarget':
        model=job['source_model_data'];calibration=model['neuron']['metadata']['calibration']
        from .recognition_evidence import _physical
        zones=[n for n in model['neuron']['graph']['identity']['model']['nodes'] if n['path']==calibration['ltzone_path']]
        threshold=number(calibration['threshold'])
        require(len(job['trials'])==1 and score['model_revision']==revision and len(zones)==1 and
            _physical(zones[0],'Threshold')==threshold,'dendr_figure_cold_model_or_threshold_changed')
        rows=[dict(presentation_index=0,trial_id=job['trials'][0]['trial_id'],sample_id=job['trials'][0]['sample_id'],
            classification=score['classification'])]
    else:
        require(score['full_primary_checked'] and score['metrics']['validity']=='valid','dendr_figure_requires_complete_scored_source')
        threshold=number(score['metrics']['effective_threshold']);rows=score['metrics']['trials']
    require(0<len(rows)<=257 and {r['presentation_index'] for r in rows}==set(range(len(rows))),
        'dendr_figure_phase_count')
    output.mkdir();(output/'primary').mkdir();records=[];ranges={'soma':{},'lt_potential':{}}
    def write(path,value):path.write_bytes((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())
    from .publications.plot_algorithm_trials import physical_trial_title
    for row in rows:
        i=row['presentation_index'];source,r=bound('native/trial-'+str(i)+'.json');o=load(source)
        require(o['trial_id']==row['trial_id'] and o['sample_id']==row['sample_id'] and
            o['model_before']==o['model_after']==revision and o['complete'] and o['valid'] and not o['censored'],
            'dendr_figure_trial_identity_or_completeness')
        samples=o['samples'];require(samples,'dendr_figure_missing_samples')
        count=len(samples[0]['soma'])
        for kind in ranges:
            for channel in range(count if kind=='soma' else 1):
                values=[number(s['soma'][channel] if kind=='soma' else s['lt_potential']) for s in samples]
                local=[min(values),max(values),values[0],max(values)]
                if kind=='lt_potential':local[0]=min(local[0],threshold);local[1]=max(local[1],threshold)
                old=ranges[kind].get(channel,local)
                ranges[kind][channel]=[min(old[0],local[0]),max(old[1],local[1]),min(old[2],local[2]),max(old[3],local[3])]
        name='trial-'+str(i)+'.json';target=output/'primary'/name;target.write_bytes(source.read_bytes())
        require(file_record(target)['sha256']==r['sha256'],'dendr_figure_copy_changed')
        identity=hashlib.sha256((group+row['trial_id']).encode()).hexdigest()[:20]
        records.append(dict(id=identity,case_id=group,title=physical_trial_title(o),response=row['classification'],
            trial_id=row['trial_id'],sample_id=row['sample_id'],model_revision=revision,primary=primary,
            primary_member=member_prefix+'/native/'+source.name,
            observation=dict(path='primary/'+name,bytes=r['size'],sha256=r['sha256'])))
        del o,samples;gc.collect();main.heartbeat(lease['token'],ttl_seconds=1800)
    for kind,channels in ranges.items():
        write(output/(kind+'-scales.json'),dict(kind='dendr_timelearner2_common_figure_scales',schema_version=1,
            channels=[dict(case_id=group,channel=c,potential=v[:2],response=v[2:]) for c,v in sorted(channels.items())]))
    # One observation per renderer invocation bounds retained decoded DATA.
    for i,record in enumerate(records):write(output/('sources-'+str(i)+'.json'),
        dict(kind='timelearner_scientific_trial_figure_sources',schema_version=1,trials=[record]))
    result=dict(observations=len(records),renderer_batch_size=1,classification_recomputed=False,
        stored_full_primary_audit_bound=True,source_native_ownership_reattested=False,
        native_model_calls=0,figures_rendered=False)
    write(output/'decision-thresholds.json',{group:threshold})
    write(output/'preparation.json',result);return result
