"""Independent reader for PulseLib PacketTraceDirectory v1 (unmodified solver outputs)."""
import gzip
import json
import struct
from hashlib import sha256
from pathlib import Path

from . import common_temporal_comparison as cm
from .packet_project_worker import sha, properties

ROW = struct.Struct('>5d')
WINDOW = struct.Struct('>ii5d')
COUNT = cm.END + 1


def read(path):
    return json.loads(path.read_bytes())


def observation(folder, task_file):
    task = read(task_file)
    use = read(folder / 'usage.json')
    before, after = read(folder / 'initial.json'), properties(folder)
    cm.require(use['code'] == 0 and use['task'] == sha(task_file)
               and use['node'] == task['node'] and use['binary'] == task['binary']
               and use['parameters'] == sha(folder / 'Parameters_00.xml')
               and use['initial'] == sha(folder / 'initial.json'), 'project integrity')
    component = {'A': 'NNeuronAxoneTimeLearner', 'D': 'NNeuronTimeLearnerBranch'}[task['method']]
    for p in (before, after):
        cm.require(p['component'] == component and p['PacketMode'] == '1', 'component')
        for field in ('Target', 'Calibration', 'Inputs'):
            cm.require(json.loads(p['Packet'+field]) == task[field.lower()], 'project stimulus')
    cm.require(before['IsNeedToTrain'] == str(int(task['train'])) and
               before['PacketModel'] == task['model'] and after['IsNeedToTrain'] == '0',
               'request')
    cm.require(after['PacketPhase'] == 'Done' and not after['PacketError'], 'not done')
    cm.require((task['train'] and not task['model'] and not task['inputs'])
               or (not task['train'] and task['model'] and task['model'] == after['PacketModel']),
               'frozen parameters')
    model = json.loads(after['PacketModel'])
    if task.get('robust'):
        cm.require(before.get('PacketRobustness') == after.get('PacketRobustness') == '1'
                   and 'stability' in model, 'stability disabled')
    else:
        cm.require('stability' not in model, 'unexpected stability mode')
    meta, = use['raw']
    with gzip.open(folder / 'raw' / (meta['name']+'.gz'), 'rb') as f:
        data = f.read()
    cm.require(len(data) == meta['bytes'] and sha256(data).hexdigest() == meta['sha'], 'trace hash')
    header, records = data.split(b'\n', 1)
    info = json.loads(header)
    physical = isinstance(task['inputs'], dict)
    if physical:
        cm.require(not task['train'] and set(task['inputs']) == {'version','windows'}
                   and task['inputs']['version'] == 2 and isinstance(task['inputs']['windows'], list)
                   and 1 <= len(task['inputs']['windows']) <= 1024, 'physical input schema')
    cm.require(info['version'] == (3 if physical else 1) and info['frequency'] == cm.HZ and info['samples'] == COUNT
               and cm.valid_id(info['revision']) and info['request'] == model['request'], 'trace header')
    inputs = task['inputs']['windows'] if physical else task['inputs']
    cases = [task['target'], *task['calibration']] if task['train'] else inputs
    count = 51 if task['train'] else len(cases)
    size = WINDOW.size + COUNT*ROW.size
    cm.require(int(after['PacketWindows']) == count and (physical or len(records) == count*size), 'windows')
    run = cm.digest([use['node'], use['pid'], use['start'], use['task']])
    source = cm.digest([info['revision'], model['request']])
    graph = cm.digest([source, model])
    responses = json.loads(after['PacketResponses'])
    cm.require(len(responses) == len(inputs) and
               sum(map(len, responses)) == int(after['PacketSpikes']), 'project events')
    rows = []
    pos = 0
    for i in range(count):
        if physical:
            cm.require(pos+20 <= len(records), 'short physical header')
            stage, index, level, n = struct.unpack_from('>iidi', records, pos)
            cm.require(1 <= n <= 256 and isinstance(cases[i],list) and n == len(cases[i])
                       and pos+20+8*n <= len(records), 'physical interval count')
            isi = struct.unpack_from('>'+str(n)+'d', records, pos+20)
            pos += 20+8*n
        else:
            stage, index, level, *isi = WINDOW.unpack_from(records, pos)
            pos += WINDOW.size
        cm.require((stage, index) == (divmod(i, 17) if task['train'] else (3, i)), 'order')
        cm.require(level == (.99 if stage == 0 else model['threshold']), 'threshold')
        cm.require(pos+COUNT*ROW.size <= len(records), 'short sample window')
        raw = memoryview(records)[pos:pos+COUNT*ROW.size]
        pos += COUNT*ROW.size
        clock, signal, spikes, potential, levels = zip(*ROW.iter_unpack(raw))
        cm.require(all(t == level for t in levels), 'threshold changed')
        slot = task.get('start', 0) + index
        trace = cm.Trace(slot, run, cm.digest([run, meta['sha'], i]), graph if stage else source,
                         level, tuple(isi), clock, signal, spikes, potential)
        if physical:
            cm.require(cm.physical_events(trace, cases[i], level) == responses[index], 'physical output mismatch')
        elif stage == 3:
            events = cm.measure(trace, cm.packet(tuple(cases[index])), graph, level)
            cm.require(events['spikes'] == responses[index], 'output mismatch')
        rows.append(trace)
    cm.require(pos == len(records), 'unexpected trailing samples')
    return rows, model, source, graph
