"""Предъявить пачки сохранённым моделям в NeuroModeler. Запускается на сервере Linux.

native_check.py <jobs.json> <узел> <программа> <процессы> <каталог> [--loader ld --lib каталог]
Обучение не выполняется: train=False, модель берётся из сохранённого задания.
"""
from array import array
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse, gzip, json, struct, subprocess, sys

SAMPLES = 30001


def windows(path, samples=SAMPLES, slots=4):
    head = 16+8*slots
    with gzip.open(path) as f:
        f.readline()
        while True:
            h = f.read(head)
            if len(h) < head:
                return
            x = array('d'); x.frombytes(f.read(samples*40)); x.byteswap()
            if len(x) < samples*5:
                return
            stim, out, pot = x[1::5], x[2::5], x[3::5]
            on = lambda y: [k for k, v in enumerate(y) if v > 0 and (not k or y[k-1] <= 0)]
            p = max(pot)
            yield dict(ticks=on(stim), spikes=on(out), peak=p, at=pot.index(p), threshold=struct.unpack('>d', h[8:16])[0])


def main():
    p = argparse.ArgumentParser()
    for k in ('jobs', 'node', 'exe', 'workers', 'dest'):
        p.add_argument(k)
    p.add_argument('--loader'); p.add_argument('--lib'); p.add_argument('--slots', type=int, default=4)
    a = p.parse_args(); here = Path(__file__).resolve().parent; sys.path.insert(0, str(here))
    from packet_project_worker import run, sha
    exe = Path(a.exe).resolve(); dest = Path(a.dest).resolve(); dest.mkdir()
    base = Path.home()/'Nmsdk-TimeLearner-Research'
    if not (base/'project66-final').exists():
        base = Path('/media/user/Data/Nmsdk-TimeLearner-Research')
    loader = [a.loader, '--library-path', a.lib] if a.loader else []

    def one(j):
        f = dest/(j['id']+'.json'); job = dict(j['job'], binary=sha(exe), node=int(a.node)); f.write_text(json.dumps(job))
        try:
            run(f.with_suffix(''), base/'project66-final/Packet25'/('C3-'+job['method']), f, exe, loader, int(a.node))
            u = json.loads((f.with_suffix('')/'usage.json').read_text()); d = f.with_suffix('')
            rows = [w for r in sorted((d/'raw').glob('*.gz')) for w in windows(r, slots=a.slots)]
            state = {}
            import xml.etree.ElementTree as ET
            for e in ET.parse(d/'Parameters_00.xml').find('./Model/Components/Learner/Parameters'):
                if e.tag in ('PacketError', 'PacketPhase'):
                    state[e.tag] = e.text
            for r in (d/'raw').glob('*.raw'):
                r.unlink()
            out = dict(id=j['id'], rows=rows, usage={k: v for k, v in u.items() if k != 'raw'}, state=state, console=(d/'console.log').read_text(errors='replace')[-300:])
        except Exception as e:
            out = dict(id=j['id'], failure=repr(e))
        (dest/(j['id']+'.result')).write_text(json.dumps(out)); print(j['id'], len(out.get('rows', [])), out.get('state'), out.get('failure', ''), flush=True)
        return out

    with ThreadPoolExecutor(int(a.workers)) as pool:
        res = list(pool.map(one, json.loads(Path(a.jobs).read_text())))
    (dest/'results.json').write_text(json.dumps(dict(binary=sha(exe), node=a.node, results=res))); print('DONE', len(res))


if __name__ == '__main__':
    main()
