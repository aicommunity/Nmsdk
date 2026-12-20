"""Run predeclared restricted controls, with fit and gated readout kept separate."""
import subprocess
from pathlib import Path
from .common_temporal_comparison import require, digest
from .common_temporal_allocation import verify_seal, contrast_group
from .packet_project_reader import read
from .packet_project_worker import write


def rows(packets):
    return ''.join(' '.join(map(str, t))+'\n' for t in packets)


def fit(exe, job, mode):
    require(job['train'] and job['method'] == mode[0] and not job['inputs']
            and not job['model'] and len(job['calibration']) == 16, 'training data')
    inputs = [job['target'], *job['calibration']]
    proc = subprocess.run([exe, mode], input=rows(inputs), capture_output=True,
                          text=True, timeout=300)
    out = {}
    for line in proc.stdout.splitlines():
        name, value = line.split(' ', 1)
        out[name] = value
    require((proc.returncode == 0 and 'accepted' in out) or
            (proc.returncode == 2 and 'refused' in out), 'control failed')
    if 'accepted' in out:
        lo, hi, _ = out['calibration'].split()
        require(float(lo) < float(out['accepted']) < float(hi), 'control threshold')
    return dict(mode=mode, learning=digest(inputs), result=out)


def predict(exe, reader, control):
    mode = control['mode']
    m = mode[0]
    fit_result = control['result']
    if 'accepted' not in fit_result:
        return dict(status='refused', reason=fit_result['refused'])
    admission = read(reader/(m+'-admission.json'))
    seal = read(reader/'sealed/commitment.json')
    require(admission['method'] == m and admission['sha'] == digest(admission['proof'])
            and admission['proof']['protocol'] == seal['design'], 'missing release')
    design, _ = verify_seal(reader/'sealed', seal)
    require(control['learning'] == digest([p.ticks for p in design.calibration]), 'panel changed')
    settings = fit_result['settings'].split()
    frozen = ' '.join([settings[0], fit_result['accepted'], *settings[1:]])+'\n'
    out = subprocess.check_output([exe, 'test'], input=frozen+rows(p.ticks for p in design.test),
                                  text=True, timeout=300)
    data = []
    for line, p in zip(out.splitlines(), design.test):
        tick, peak = line.split()
        data.append(dict(ticks=p.ticks, group=contrast_group(design.target, p),
                         onset=int(tick), maximum=float(peak)))
    require(len(data) == len(out.splitlines()) == 33, 'incomplete readout')
    target, = [r for r in data if r['group'] == 'target']
    neg = [r for r in data if r['group'] != 'target']
    return dict(status='tested', frozen=digest(control), target_tick=target['onset'],
                false_positives=sum(r['onset'] >= 0 for r in neg), observations=data)


def run(archive, exe, dest, mode, action):
    m = mode[0]
    job = read(archive/'projects'/(m+'-train.json'))
    f = dest/(mode+'-fit.json')
    g = dest/(mode+'-prediction.json')
    if action == 'fit':
        write(f, fit(exe, job, mode))
    if action == 'score':
        write(g, predict(exe, archive/'reader', read(f)))
    if action == 'verify':
        frozen = fit(exe, job, mode)
        require(frozen == read(f), 'changed fit')
        require(digest(predict(exe, archive/'reader', frozen)) == digest(read(g)), 'changed prediction')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('archive','exe','dest'):
        parser.add_argument(name, type=Path)
    parser.add_argument('action', choices=('fit','score','verify'))
    parser.add_argument('methods', choices=('A','D','DA'))
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    for m in args.methods:
        for kind in ('S','RC'):
            run(args.archive, args.exe, args.dest, m+'-'+kind, args.action)
