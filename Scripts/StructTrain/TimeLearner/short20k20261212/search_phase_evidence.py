"""Cross-check per-case phased time limits without subtracting clocks on different hosts."""
import hashlib
import json
from pathlib import Path
import sys
from search_evidence import require, TOLERANCES


def measure(folder, base, primary, top, variant):
    sources = {}
    def read(path):
        require(path.stat().st_size<=2*1024**2,'metadata size')
        raw=path.read_bytes()
        sources[str(path)]=hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    r=read(folder/f'Short{top.title()}{variant}-20261212-a1.json')
    job=r['job']
    require(job==f'short20k-search-{top}-{variant.lower()}-20261212-a1' and r['status']=='closed',job)
    control=base/'controls'/job
    root=base/'readbacks'/job/'case'
    config=read(control/'train-job.json')['configuration']
    request=read(control/'request.json')
    admission=read(root/'final-admission.json')
    case=read(root/'case-start.json')
    proof=primary/'runs/short20k-search-archive-bridge-20261212-a2'/(job+'.json')
    a=read(proof)
    require(a['request_id']==job and a['archive_within_original_case_budget'] and a['replica_verified']
            and a['resource_closure_verified'] and a['scientific_windows_repeated']==0
            and sources[str(proof)]==r['sources'][str(proof)], 'archive')
    require(request['Main_memory_bytes']==24*1024**3 and request['Native_memory_bytes']==16*1024**3
            and case['archive_reserve_seconds']==600 and case['started_unix']==r['case_start_unix']
            and a['case_deadline_unix']==case['whole_case_deadline_unix']==case['started_unix']+7200
            and case['model_phase_deadline_unix']==case['started_unix']+6600, 'clock')
    times = r['native_wall_seconds']
    require(config['maximum_wall_seconds']==3600 and config['model']['frequency_hz']==20000
            and config['composite_measurement']['attempt_limits']['maximum_native_probes']==450
            and admission['admitted'] and admission['maximum_wall_seconds']==1800
            and times['train']<=4200 and times['cold-import']<=600 and times['fresh-final']<=1800, 'limits')
    before=7200-admission['remaining_seconds']
    fresh=r['model_phase_seconds']-before
    require(times['initial-preflight']+times['train']+times['cold-import']<=before<=4800
            and times['fresh-final']<=fresh<=1800, 'phase overrun')
    return dict(job=job, search_limit_s=3600, process_s=times, through_cold_audit_s=before,
                from_final_admission_to_model_close_s=fresh, archive_limit_s=600, archive_on_time=True,
                archive_duration_s=None, sources=sources)


if __name__=='__main__':
    docs,base,primary,output=sys.argv[1:]
    rows=[measure(Path(docs),Path(base),Path(primary),top,v)
          for top in ('classic','branch') for v in TOLERANCES]
    with Path(output).open('x',encoding='utf8',newline='\n') as stream:
        json.dump(rows,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print([(r['job'],r['through_cold_audit_s'],r['from_final_admission_to_model_close_s']) for r in rows])
