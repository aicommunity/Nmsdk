"""Re-read raw audit inputs T1/T2. This is a retrospective, not independent estimation."""
import json
import sys
from pathlib import Path
from check_replay import read, require, digest
from protocol import EXACT, TOLERANT, YES, UNGRADED, completions, assign


def main(root):
    count, streams = 0, []
    for group in ('t1', 't2'):
        jobs = json.loads((root/(group+'_jobs.json')).read_bytes())
        book = json.loads((root/group/'results.json').read_bytes())
        index = {x['id']: x for x in book['results']}
        require(len(jobs) == len(index) == len(book['results']), 'results length')
        for spec in jobs:
            name = spec['id']
            folder = root/group/name
            path = folder.with_suffix('.json')
            job = json.loads(path.read_bytes())
            require(job == dict(spec['job'], binary=book['binary'], node=int(book['node'])), 'changed job')
            records = list(read(folder, path, diagnostic=True))
            rows = index[name]['rows']
            require(len(rows) == len(records), 'window count')
            for (record,_), row in zip(records, rows):
                require(row == dict(ticks=record['starts'], spikes=record['events'],
                                    peak=record['peak'], at=record['at'], threshold=record['theta']), name)
                count += 1
            if group == 't2':
                stream, = [r for r in rows if len(r['ticks']) >= 12]
                for rule in (EXACT, TOLERANT):
                    for embedded in (False, True):
                        events = completions(job['target'], stream['ticks'], rule, embedded=embedded)
                        ends = [r['end'] for r in events if r['label'] == YES]
                        uncertain = [r['end'] for r in events if r['label'] == UNGRADED]
                        result = assign(ends, stream['spikes'])
                        streams.append(dict(name=name, rule=rule, embedded=embedded,
                                            inputs=stream['ticks'], spikes=stream['spikes'],
                                            source=digest(path.read_bytes()), events=events,
                                            ungraded=uncertain, **result))
                        if rule == EXACT and not embedded:
                            print(name, ends, result['pairs'], result['extra'])
    for row in streams:
        other, = [r for r in streams if r['name'][:-1] == row['name'][:-1] and r['name'] != row['name']
                  and r['rule'] == row['rule'] and r['embedded'] == row['embedded']]
        require(row['inputs']==other['inputs'] and row['events']==other['events'], 'unpaired streams')
    print('verified',count,'windows, extra by rule',[(s['name'],s['rule'],s['embedded'],s['extra'])
                                                     for s in streams if s['extra']])
    Path('streams.json').write_text(json.dumps(streams,indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
