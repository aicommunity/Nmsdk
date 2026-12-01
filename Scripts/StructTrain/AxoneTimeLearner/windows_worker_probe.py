"""Short process-ownership fixtures. Never imports or runs a neuron model."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('positive','wait-file','late-child','descendant','sleep',
                                        'memory-excess','owner-crash','short-child','short-descendant'))
    parser.add_argument('--release', type=Path)
    args = parser.parse_args()
    Path('ready.json').write_text(json.dumps({'pid':os.getpid(),'mode':args.mode}), encoding='utf-8')
    if args.mode == 'positive':
        print('owned-worker-positive', flush=True)
    elif args.mode == 'wait-file':
        if args.release is None: raise ValueError('release file required')
        deadline = time.monotonic()+20
        while not args.release.exists():
            if time.monotonic() > deadline: raise TimeoutError('fixture release missing')
            time.sleep(.025)
    elif args.mode == 'owner-crash':
        sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from windows_owned_worker import OwnedWorker
        worker = OwnedWorker(python=sys.executable, entry=Path(__file__).resolve(), arguments=['sleep'],
            output=Path('crash-contained').resolve(), memory_bytes=256*1024**2,
            maximum_processes=8, maximum_wall_seconds=30)
        Path('owner-ready.json').write_text(json.dumps({'pid':int(worker.process.pid),
            'identity':worker.identity,'job_name':worker.name}),encoding='utf-8')
        deadline = time.monotonic()+10
        while not args.release.exists():
            if time.monotonic() > deadline: raise TimeoutError('owner crash release missing')
            time.sleep(.025)
        os._exit(73)
    elif args.mode == 'memory-excess':
        value = bytearray(512*1024**2)
        print(len(value),flush=True)
    elif args.mode in ('late-child','short-child'):
        Path('child').mkdir()
        mode = 'short-descendant' if args.mode == 'short-child' else 'descendant'
        child = subprocess.Popen([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),mode],
                                 cwd=Path('child').resolve())
        deadline = time.monotonic()+5
        while not Path('child/ready.json').exists():
            if time.monotonic() > deadline: raise TimeoutError('descendant not ready')
            time.sleep(.025)
        Path('child-pid.json').write_text(json.dumps({'pid':child.pid}), encoding='utf-8')
    elif args.mode == 'short-descendant':
        time.sleep(.1)
    else:
        time.sleep(20)


if __name__ == '__main__':
    main()
