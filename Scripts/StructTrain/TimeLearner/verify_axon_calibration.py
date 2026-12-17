"""Recheck A252 from the two projects and the physical graphs. Linux reader."""
from pathlib import Path
import copy
import gzip
import json
import struct

from . import common_temporal_comparison as cm
from .packet_project_reader import observation, read
from .packet_project_worker import sha, properties


def graph(path, reference, threshold):
    expected = copy.deepcopy(reference)
    expected['request']['threshold'] = threshold
    zone = expected['identity']['model']['nodes'][175]
    cm.require(zone['class'] == 'AxoneReceiverKernel_independent_c25pf_LTZone', 'receiver')
    zone['parameters']['Threshold']['data']['value'] = struct.pack('>d', threshold).hex()
    actual = read(path)
    revision = actual['identity']['sha256']
    expected['identity']['sha256'] = revision
    cm.require(actual == expected and cm.valid_id(revision), 'non-threshold graph change')
    return revision


def verify(root):
    original = root / 'node11/A248.json'
    cm.require(sha(original) == '0869542afdd8f1e4adf2f4b2101bcdc5ad65b0eb5143831ca64aee9f124fb51b',
               'A248 reference')
    reference = read(original)
    result = {}
    saved = None
    calibration = None
    for node in (4, 11):
        folder = root / ('node'+str(node))
        plan = read(folder / 'plan.json')
        data = {}
        for mode in plan['order']:
            p = folder / mode
            use = read(p / 'usage.json')
            task = read(folder / (mode+'.json'))
            cm.require(use['node'] == node and use['binary'] == plan['binary']
                       and use['task'] == sha(folder / (mode+'.json')), 'worker')
            data[mode] = {k: use[k] for k in ('cpu', 'wall', 'code')}
            if mode == 'minimal' and use['code'] == -15:
                decision = read(folder / 'skip.json')
                cm.require(decision['pid'] == use['pid'] and
                           decision['remaining'] < decision['expected'], 'unexplained stop')
                data[mode]['excluded'] = decision['reason']
                continue
            after = properties(p)
            initial = read(p / 'initial.json')
            cm.require(use['code'] == 0 and use['parameters'] == sha(p / 'Parameters_00.xml')
                       and use['initial'] == sha(p / 'initial.json') and initial['IsNeedToTrain'] == '1'
                       and initial['PacketModel'] == '' and after['IsNeedToTrain'] == '0'
                       and after['PacketPhase'] == 'Done' and after['PacketWindows'] == '51'
                       and not after['PacketError'] and not task['inputs'], 'training')
            for field in ('Target', 'Calibration', 'Inputs'):
                key = 'Packet'+field
                cm.require(initial[key] == after[key] and json.loads(after[key]) == task[field.lower()],
                           'stimulus')
            if saved is None:
                saved, calibration = after['PacketModel'], task['calibration']
            cm.require(saved == after['PacketModel'] and task['calibration'] == calibration and
                       task['target'] == reference['request']['center'], 'mismatched runs')
            model = json.loads(saved)
            cm.require(reference['request'] == model['request'], 'trained parameters')
            if mode == 'minimal':
                cm.require(not use['raw'] and not initial['PacketTraceDirectory'], 'unexpected recording')
                continue
            rows, _, source, frozen = observation(p, folder / 'trace.json')
            with gzip.open(next((p / 'raw').glob('*.gz')), 'rb') as f:
                cm.require(json.loads(f.readline())['revision'] ==
                           graph(folder / 'measure/model.json', reference, .99), 'initial graph')
            panel = [cm.packet(tuple(t)) for t in [task['target'], *calibration]]
            measured = cm.read_panel(panel, rows[:17], source, .99)
            cm.require(all(not x['spikes'] for x in measured), 'measurement spikes')
            lo = max([measured[0]['before']] +
                     [max(r['before'], r['after']) for r in measured[1:]])
            hi = measured[0]['after']
            threshold = model['threshold']
            cm.require(lo < threshold < hi and threshold == (lo+hi)/2, 'calibration')
            one = cm.read_panel(panel, rows[17:34], frozen, threshold)
            two = cm.read_panel(panel, rows[34:], frozen, threshold)
            cm.require(one == two and one[0]['spikes'] == [model['confirmed_tick']]
                       and not any(r['spikes'] for r in one[1:]), 'confirmations')
            data['limits'] = [lo, hi]
        cm.require(saved is not None, 'incomplete')
        data['physical_measurement'] = graph(folder / 'measure/model.json', reference, .99)
        data['physical_working'] = graph(folder / 'working/model.json', reference, json.loads(saved)['threshold'])
        if all(data[m]['code'] == 0 for m in plan['order']):
            data['cpu_difference'] = data['trace']['cpu'] - data['minimal']['cpu']
        result[str(node)] = data
    cm.require(any('limits' in r for r in result.values()) and
               any('cpu_difference' in r for r in result.values()), 'no paired observation')
    return dict(model=json.loads(saved), nodes=result)


if __name__ == '__main__':
    import sys
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
