"""Check closed calibration metadata against a published analysis of archived trials."""
import hashlib
import json
import math
import sys
from pathlib import Path
from search_evidence import require, RUNTIME

def analyze(base, primary, replica, gallery):
    sources = {}
    def read(path):
        require(path.stat().st_size < 2*1024**2, 'oversize metadata')
        content = path.read_bytes()
        sources[str(path)] = hashlib.sha256(content).hexdigest()
        return json.loads(content)

    pub = primary/'runs'/gallery
    index = read(pub/'index.json')
    for name in ('index.json','gallery.pdf'):
        ref = read(pub/(name+'.archive.json'))
        require(ref == read(replica/'runs'/gallery/(name+'.archive.json')), 'gallery replica reference')
        for path in (pub/name, primary/ref['object'], replica/ref['object']):
            with path.open('rb') as f:
                h = hashlib.sha256()
                for part in iter(lambda:f.read(1024**2), b''):
                    h.update(part)
            require(path.stat().st_size==ref['bytes'] and h.hexdigest()==ref['sha256'], 'gallery copy')
            sources[str(path)] = h.hexdigest()
    job = index['job']
    require(job.startswith('short20k-cal-') and gallery.rsplit('-',1)[0]==
            job.replace('short20k-', 'short20k-gallery-').rsplit('-',1)[0], 'gallery source')
    train = job.replace('-cal-', '-search-')
    proof_path = primary/'runs/short20k-evaluation-archive-bridge-20261212-a2'/(job+'.json')
    closure = read(base/'readbacks/short20k-evaluation-queue-20261212-a2/closures'/(job+'.json'))
    proof = read(proof_path)
    require(index['source_proof_sha256']==sources[str(proof_path)] and proof['request_id']==job
            and proof['source_jobs']==closure['source_jobs']==[job] and closure['all_controllers_and_Native_closed']
            and proof['replica_verified'] and proof['resource_closure_verified']
            and proof['archive_within_original_case_budget'], 'unverified closure')
    folder = base/'readbacks'/job
    result = read(folder/'result.json')
    terminal = read(folder/'terminal.json')
    previous = read(base/'readbacks'/train/'result.json')
    require(terminal['case']==result and terminal['source_unchanged'] and result['validity']=='valid'
            and result['execution']=='completed' and not result['Train_calls'] and not result['Test_used']
            and not result['Test_launched'] and not result['automatic_retry'], 'Cal boundary')
    require(result['source_Train_job']==train and previous['actual_model_revision']==result['source_model_revision']
            and previous['condition_id']==result['condition_id'] and previous['variant']==result['variant']
            and previous['cold_import_verified'], 'source identity')
    require(result['whole_case_deadline_unix']==proof['case_deadline_unix']==result['case_started_unix']+7200
            and 0<result['model_phase_wall_seconds']<=6600 and closure['maximum_archive_seconds']==600,
            'case limit')
    proposal = read(folder/'threshold-proposal.json')
    require(proposal==index['proposal'] and not proposal['Test_used'] and not proposal['classification_assessed']
            and proposal['maximum_candidates']==result['maximum_candidates']==1, 'characterisation')
    rows = proposal['rows']
    target, = (r for r in rows if r['label']=='target')
    foils = [r for r in rows if r['label']=='foil']
    require(target['sample_id']=='matrix_0' and len(rows)==len(foils)+1==17 and
            {r['sample_id'] for r in foils}=={f'cal_{i:03d}' for i in range(16)}, 'Cal membership')
    upper = target['post_last_maximum']
    early = target['early_maximum']
    worst = max(foils,key=lambda r:r['whole_maximum'])
    least = min(foils,key=lambda r:r['whole_maximum'])
    lower = max(early,worst['whole_maximum'])
    require(proposal['lower_peak']==lower and proposal['upper_peak']==upper
            and proposal['Cal_peak_gap']==upper-lower, 'incorrect gap')
    candidate = lower+(upper-lower)/2
    possible = lower<candidate<upper
    require(proposal['threshold']==(candidate if possible else None) and
            proposal['status']==('candidate' if possible else 'nonseparable' if lower>=upper else 'unresolved'),
            'incorrect threshold')
    phases = ['characterisation']+(['candidate','confirmation'] if possible else [])
    require(len(index['rows'])==result['physical_windows']==len(phases)*17<=51, 'charge')
    accepted = []
    for phase in phases:
        process = read(folder/phase/'process-closed.json')
        require(process['all_processes_closed'] and process['runtime_fingerprint']==RUNTIME and
                process['runtime_provenance']=='loaded_files_captured' and process['returncode']==0, 'phase runtime')
        audit = read(folder/phase/'independent-evaluation.json')
        trace = [r for r in index['rows'] if r['phase']==phase]
        require(audit['full_primary_checked'] and audit['actual_source_intervals_checked'] and
                len(trace)==audit['physical_windows']==17, 'observations')
        metrics = audit['metrics']
        require(metrics['effective_threshold']==(candidate if phase!='characterisation' else 100.), 'effective threshold')
        for obs, score, peak in zip(trace,metrics['trials'],rows,strict=True):
            require(obs['trial_id']==score['trial_id'] and peak['sample_id']==score['sample_id'] and
                    obs['sample_count']==30001 and score['reset_policy']=='reset_per_trial', 'trial alignment')
            if phase=='characterisation':
                require(obs['classification'] is None and not obs['spikes_ms'] and
                        peak['whole_maximum']==obs['lt_peak'], 'characterisation peak')
                peak['events_ms'] = [round(x,8) for x in obs['events_ms']]
            else:
                require(obs['classification']==score['classification'], 'classification')
        if phase!='characterisation':
            require(result[phase+'_metrics']==metrics, 'confirmation record')
            c = metrics['pooled_counts']
            accepted.append(c['targets']==1 and c['foils']==16 and c['TP']==1 and
                            c['FN']==c['FP']==c['target_trials_with_outside_spikes']==0)
    require(result['Cal_passed'] is (possible and all(accepted)) and
            result['threshold']==(candidate if result['Cal_passed'] else None), 'Cal decision')
    return dict(job=job, gallery=gallery, sources=sources, windows=len(index['rows']),
                model_seconds=result['model_phase_wall_seconds'], source_revision=result['source_model_revision'],
                proposed=proposal['threshold'], confirmed=result['threshold'], status=result['threshold_status'],
                Cal_passed=result['Cal_passed'], post_last=upper, early=early, gap=upper-lower,
                worst_foil=worst, least_foil=least, foils_above_target=sum(r['whole_maximum']>upper for r in foils),
                peaks=rows, classification_threshold_assessed=possible)

if __name__=='__main__':
    base,primary,replica,gallery,output=sys.argv[1:]
    case=analyze(Path(base),Path(primary),Path(replica),gallery)
    with Path(output).open('x',encoding='utf8') as stream:
        json.dump(case,stream,indent=2,allow_nan=False)
    print({k:v for k,v in case.items() if k not in ('sources','peaks')})
