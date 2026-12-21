"""D451/A378. First uses of mode 19, separated by the assignment conditions."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


def study(base, dest, cases=('C32', 'C33', 'C34')):
    rows = []
    audit = {}
    for case in cases:
        root = base / case
        manifest = json.loads((root / 'manifest.json').read_bytes())

        def checked(key):
            data = (root / key).read_bytes()
            if hashlib.sha256(data).hexdigest() != manifest[key]:
                raise ValueError(f'{case} {key} mismatch')
            return data

        def read(key):
            return json.loads(checked(key))

        study = read('summary.json')
        run = read('experiment.json')
        alloc = read('sealed/allocation.json')['declaration']
        pred = read('prediction.json')
        design = run['design']
        condition = bool(alloc.get('close_pair'))
        assert condition == (case in ('C33','C34')) and not alloc['require_middle']
        assert study['design'] == design and study['sealed'] == run['sealed']
        assert not study.get('known_target') and len(set(run['methods'])) == len(run['methods'])
        audit[case] = dict(design=design, binary=run['binary'], close_pair=condition, models={})
        for side in ('D', 'A'):
            policy = side + '-policy'
            results = study['results']
            panel = None
            expected = None
            for m in [policy, side+'-S', side+'-RC', side+'-full']:
                assert m in run['methods']
                r = results[m]
                t = read(m+'/training.json')
                assert t['error'] == r['error']
                if not r['admitted']:
                    assert t['error'] and m+'/result.json' not in manifest and r['fp'] is None
                    rows.append([case, condition, m, r['error'], None, None, None,
                                 None, None, None, None, r['train_cpu']])
                    continue
                xml = checked(f'{m}/{m}-train/Parameters_00.xml')
                tree = ET.fromstring(xml)
                assert tree.findtext('.//PacketPhase') == 'Done' and t['windows'] == 51
                assert tree.findtext('.//PacketModel') == t['model']
                model = json.loads(t['model'])
                assert model == r['model'] and model['request'] == r['request']
                assert model['threshold'] == t['proof']['threshold'] == r['threshold']
                assert t['proof']['protocol'] == design
                rc = read(m+'/result.json')
                assert rc['admission'] == t['sha'] and rc['protocol'] == design
                assert rc['complete'] and rc['cold_equal'] and rc['graph'] == r['graph']
                answers = rc['classified']
                inputs = [(z['kind'],z['ticks']) for z in answers]
                assert len(inputs) == len({tuple(x) for _,x in inputs}) == 33
                spikes = [z['spikes'] for z in answers]
                target, = [z for z in answers if z['kind']=='target']
                assert target['spikes'] == r['onsets'] == [model['confirmed_tick']]
                assert sum(bool(z['spikes']) for z in answers if z is not target) == r['fp']
                req = model['request']
                if m == policy:
                    assert model['baseline'] == 19
                    assert pred[m]['policy_source'] == model['policy_source'] == r['complexity']['policy_source']
                    panel, expected = inputs, spikes
                    reference = req
                assert panel == inputs
                mismatch = sum(x != y for x,y in zip(expected, spikes, strict=True))
                if side == 'D':
                    same = req == reference
                    form = 'dendrite'
                else:
                    form = 'chain' if 'unit_links' in req else 'delay'
                    same = (req.get('unit_links',req.get('delays')) == reference['unit_links']
                            and all(req[i] == reference[i] for i in ('turn_on','gain','center')))
                audit[case]['models'][m] = dict(xml_sha256=manifest[f'{m}/{m}-train/Parameters_00.xml'],
                    graph=r['graph'], request=req, threshold=model['threshold'], form=form)
                rows.append([case, condition, m, 'admitted', model.get('policy_source'),
                             r['complexity']['non_nominal'], same, model['confirmed_tick'],
                             r['fp'], mismatch, r['cpu'], r['train_cpu']])
    with (dest/'choices.csv').open('w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f, delimiter=';')
        out.writerow(('case','close_pair','method','status','choice','non_nominal',
                      'same_request_or_delays_and_stem','tick','fp','spike_differences','cpu','train_cpu'))
        out.writerows(rows)
    return audit


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    print(json.dumps(study(*map(Path,sys.argv[1:])), sort_keys=True, indent=2, allow_nan=False))
