"""Post hoc timing sensitivity on existing Branch candidates. No search replay."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import sys

from search_evidence import require, TOLERANCES


def bounds(item):
    peak, origin = item['peak'], item['origin']
    stimuli = item['stimuli']
    require([(r['id'],r['frame_index']) for r in stimuli]==[
        ('pulse0',20),('pulse1',100),('pulse2',270),('pulse3',520)], 'unmatched events')
    require(origin==stimuli[0]['time'] and peak['time']-origin==item['arrival']
            and peak['plateau_end']-origin==item['end'], 'origin')
    ticks = [peak[k]-stimuli[0]['frame_index'] for k in ('first_sample','last_sample')]
    require(all(type(t) is int for t in ticks) and 0<=ticks[0]<=ticks[1], 'index')
    require(all(abs(t/20000-item[k])<1e-10 for t,k in zip(ticks,('arrival','end'))),
            'reported time inconsistent with frame grid')
    return ticks


def audit(folder, variant):
    stem = 'ShortBranch'+variant
    def read(label):
        p = folder/(stem+label+'-20261212-a1.json')
        raw = p.read_bytes()
        hashes[p.name] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    hashes = {}
    t, r = read('Trajectory'), read('')
    require(t['job']==r['job']==f'short20k-search-branch-{variant.lower()}-20261212-a1'
            and variant in TOLERANCES and r['condition']=='short20k-ref-branch-ns-c25pf-d25'
            and r['archive_verified'] and r['status']=='closed', 'case')
    limit = Fraction(str(t['tolerances']['sync']))*20000
    require(limit==2, 'two sample tolerance')
    rows = []
    for i,c in enumerate(t['candidates'],1):
        a,b = c['current_peak'], c['anchor_peak']
        x,y = bounds(a), bounds(b)
        ticks = [x[0]-y[1], x[1]-y[0]]
        residual = [a['arrival']-b['end'],a['end']-b['arrival']]
        require(residual==[c['timing_low'],c['timing_high']], 'seconds residual')
        seconds_error = max(map(abs,residual))
        require(c['within_timing'] is (seconds_error<=t['tolerances']['sync']), 'native verdict')
        tick_ok = max(map(abs,ticks))<=limit
        amp = a['peak']['raw_potential']-c['reference_raw']
        require(amp==c['amplitude_residual'] and c['reference_raw']>0, 'amplitude')
        checks = {v:abs(amp)<=1e-5+frac*c['reference_raw'] for v,frac in TOLERANCES.items()}
        require(checks[variant] is c['within_amplitude'], 'amplitude verdict')
        rows.append(dict(ordinal=i,path=c['input_index']+1,epoch=c['model_epoch'],
                         lengths=[p['length'] for p in c['full_parameters']],delta_ticks=ticks,
                         signed_seconds=residual, observed_time_pass=c['within_timing'],
                         integer_time_pass=tick_ok, changed=tick_ok!=c['within_timing'],
                         seconds_minus_grid_magnitude=seconds_error-max(map(abs,ticks))/20000,
                         amplitude_percent=100*amp/c['reference_raw'], amplitude_pass=checks))
    return dict(job=t['job'], sources=hashes, grid_hz=20000, tolerance_ticks=int(limit),
                rows=rows, changed_ordinals=[r['ordinal'] for r in rows if r['changed']],
                scope='Individual candidate timing only. No controller replay or new convergence verdict.')


if __name__=='__main__':
    folder,variant,output=sys.argv[1:]
    result=audit(Path(folder),variant)
    with Path(output).open('x',encoding='utf8',newline='\n') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
    print([r for r in result['rows'] if r['changed']])
