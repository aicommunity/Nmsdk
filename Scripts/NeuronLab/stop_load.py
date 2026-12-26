"""Repeat the Windows NeuronLab stop checks on disposable project copies."""
import argparse
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import re
import subprocess
import sys
import time

KEY = 'CableNeuronMulti_II_Lengths'
ROOT = Path(__file__).resolve().parents[2]


def compete(stop):
    # A finite safety cap also releases the CPU if the parent disappears.
    deadline = time.monotonic() + 600
    while not stop.is_set() and time.monotonic() < deadline:
        for _ in range(100_000):
            pass


def check(output, mode, label):
    path = output / label
    with (output / (label + '.txt')).open('wb') as log:
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name('gui.py')),
                               str(output.parent), mode, str(path)],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    log = (path / '0/tests.log').read_text(encoding='utf-8')
    lines = re.findall(r'^STOP_MS ' + KEY + r' (.*)$', log, re.M)
    if len(lines) != 1:
        raise RuntimeError(f'{path}: expected one timing record')
    result = {k: int(v) for k, v in (pair.split('=') for pair in lines[0].split())}
    result.update(label=label, rc=proc.returncode)
    success = (not proc.returncode and f'SWEEP_OK {KEY}' in log and
               result['deferred'] == int(mode == 'stop-notify') and result['code'] == 0 and
               result['exit'] >= 0 and 0 <= result['notified'] <= result['saved'] <= 15000)
    if success:
        archive, = (path / '0').glob('*/experiment.json')
        result['trace'] = hashlib.sha256((archive.parent / 'trace.bin').read_bytes()).hexdigest()
    result['passed'] = success
    print(result, flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('label')
    parser.add_argument('--repeat', type=int, default=3, choices=range(1, 11))
    parser.add_argument('--competitors', type=int, default=3, choices=range(5))
    args = parser.parse_args()
    if os.name != 'nt' or not re.fullmatch('[A-Za-z0-9_-]+', args.label):
        parser.error('Use Windows and a new folder name made of letters, digits, _ or -')
    output = args.build.resolve() / args.label
    output.mkdir()
    results = [check(output, 'stop-notify', 'deferred')]
    jobs = []
    stop = mp.Event()
    cpu = None
    if args.competitors:
        import psutil
        cpus = psutil.Process().cpu_affinity()
        if len(cpus) < 2:
            parser.error('Use --competitors 0 when only one CPU is available')
        cpu = cpus[-2]
        # Only this script and its new children are restricted, not other apps.
        psutil.Process().cpu_affinity([cpu])
    try:
        for _ in range(args.competitors):
            child = mp.Process(target=compete, args=(stop,))
            child.start()
            jobs.append(child)
        for i in range(args.repeat):
            results.append(check(output, 'stop-load', f'run-{i+1}'))
            if any(not child.is_alive() for child in jobs):
                raise RuntimeError('CPU competition ended early')
    finally:
        stop.set()
        for child in jobs:
            child.join()
    passed = all(row['passed'] for row in results) and len({row.get('trace') for row in results}) == 1
    summary = dict(passed=passed, cpu=cpu, competitors=args.competitors, results=results)
    (output / 'stop.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return int(not passed)


if __name__ == '__main__':
    sys.exit(main())
