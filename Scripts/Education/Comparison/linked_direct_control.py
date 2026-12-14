"""Repeat 128 kHz with the same fractional clock and pair splitting as the finer runs."""
import json
from pathlib import Path
import sys
import numpy as np
from linked_direct import out, base, check, table, inertia, prepare, traces, checksum
from verify_linked_direct import verify_model, digest


def replay(work):
    results = []
    for pair in ('Long', 'Six'):
        spec = json.loads((out/'Pairs.json').read_text())
        batch, = spec['batches']
        batch['cases'] = [x for x in batch['cases'] if x['id'].startswith(pair)]
        batch['group'] = pair
        for trial in (1, 2):
            d = work/pair/f'128000-{trial}'
            prepare(d, batch, 128000)
            raw = inertia.capture(inertia.exe, d, 128000, in_memory=True)
            verify_model(inertia.read(d/'Model_00.xml'), batch)
            for uid, data in traces(raw, batch, 128000):
                with np.load(out/f'Pairs/Pairs-{uid}-128000.npz') as prior:
                    for key in data:
                        check(np.array_equal(data[key], prior[key]), (uid, trial, key))
                    results.append([uid, trial, len(data), checksum(data), checksum(prior), digest(inertia.exe)])
    table(base+'Clock-Control', 'cell trial arrays direct_sha256 original_full_sha256 console_sha256', results)


if __name__ == '__main__':
    replay(Path(sys.argv[1]))
