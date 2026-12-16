"""Audit one restored direct-stem development trial for the common 25 ms reader.

The independent caller supplies a packet, slot and pins from a verified run
manifest. Never derive the pins from the directory being audited. These checks
do not by themselves establish process isolation or certify a trained model.
"""
import base64
import csv
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import struct

from . import common_temporal_comparison as common
from .axone_packet_design import _check_request, _unpack
from .common_dendritic_window import decode
from .model_identity import canonical_model_sha256
from .native_evidence import require


@dataclass(frozen=True)
class RunPins:
    command: str
    closed: str
    study: str
    approval: str
    binary: str
    model: str
    stimulus: str
    graph: str
    threshold: float


def _read(path, pin):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == pin, 'stem_digest_' + path.name)
    return data


def _execution(directory, pins):
    require(all(common.valid_id(v) for k, v in vars(pins).items() if k != 'threshold')
            and type(pins.threshold) is float and 0 < pins.threshold <= 1., 'stem_pins')
    cmd = json.loads(_read(directory/'command.json', pins.command))
    closed = json.loads(_read(directory/'closed.json', pins.closed))
    expected = dict(mode='measure_packet', quota=1, approval=pins.approval,
                    exe=pins.binary, case=pins.model, stimulus=pins.stimulus)
    _check_request(expected, {k: cmd.get(k) for k in expected})
    args = cmd['command']
    require(type(args) is list and len(args) >= 3
            and Path(args[-3]).name == 'Test_PulseLib_StorageComponents'
            and args[-2] == '--gtest_filter=AxoneP8ScientificTrainCal.MeasuresShortDevelopmentBranches'
            and args[-1].startswith('--gtest_output=xml:')
            and type(cmd['start']) in (int, float) and math.isfinite(cmd['start'])
            and cmd['start'] > 0 and type(closed['rc']) is int and closed['rc'] == 0
            and type(closed['wall_s']) in (int, float) and type(cmd['wall_seconds']) is int
            and 0 < closed['wall_s'] <= cmd['wall_seconds'], 'stem_execution')


def _reference(bundle, target, pins, archive):
    expected = dict(kind='timelearner_stem_development', schema_version=1,
                    route=['Stem.Segment1', 'Delay1', 'Delay2', 'ExcSynapse1'],
                    classifier_attested=False, dynamic_checkpoint=False,
                    training_attested=False, calibration_confirmed=False)
    _check_request(expected, {k: bundle.get(k) for k in expected})
    data = base64.b64decode(bundle['archive_base64'], validate=True)
    identity = bundle['identity']
    require(sha256(data).hexdigest() == archive and identity['valid'] is True
            and identity['diagnostics'] == [] and identity['kind'] == 'semantic_model_identity'
            and canonical_model_sha256(identity['model']) == identity['sha256'] == pins.graph,
            'stem_identity')
    zones = [a for a in identity['model']['nodes'] if a['path'] == '$.Neuron.LTZone']
    require(len(zones) == 1 and zones[0]['frequency_hz'] == str(common.HZ)
            and zones[0]['class'] == 'AxoneReceiverKernel_independent_c25pf_LTZone',
            'stem_receiver')
    threshold = zones[0]['parameters']['Threshold']
    require(threshold['binding'] is False and threshold['data'] == dict(
        type='binary64', value=struct.pack('>d', pins.threshold).hex()), 'stem_threshold')
    req = bundle['request']
    expected = dict(input=target, center=list(decode(target).ticks), preflight=True,
                    source='stem', threshold=pins.threshold)
    _check_request(expected, {k: req.get(k) for k in expected})
    return req


def _artifacts(folder, study):
    files = {a['path']: a for a in study['artifacts']}
    require(len(study['artifacts']) == 3 and set(files) ==
            {'model.json', 'request.json', 'trace.csv.qcf'}, 'stem_artifacts')
    parts = {}
    for key, meta in files.items():
        raw = _read(folder/key, meta['stored_sha256'])
        if key == 'trace.csv.qcf':
            data = b''.join(_unpack(raw, meta))
        else:
            require(meta['encoding'] == 'identity', 'stem_encoding')
            data = raw
        require(len(raw) == meta['stored_bytes'] and len(data) == meta['raw_bytes']
                and sha256(data).hexdigest() == meta['raw_sha256'], 'stem_content')
        parts[key] = data
    return parts


def _trace(data, packet, slot, pins):
    rows = csv.reader(StringIO(data.decode('utf-8')))
    columns = next(rows, [])
    required = ('time', 'source', 'lt_output', 'potential')
    require(len(set(columns)) == len(columns)
            and {'tick', 'output', *required} <= set(columns), 'stem_columns')
    samples = {k: [] for k in required}
    for i, row in enumerate(rows):
        require(i <= common.END and len(row) == len(columns), 'stem_size')
        x = dict(zip(columns, map(float, row)))
        require(all(map(math.isfinite, x.values())) and x['tick'] == i
                and abs(x['time'] - i/common.HZ) <= 2.e-12
                and x['output'] == x['lt_output'], 'stem_sample')
        for k in required:
            samples[k].append(x[k])
    # Each approved command emits one window. Copying that window or changing
    # its slot cannot turn it into a second observation. Independent starts
    # may have identical study bytes, including every sample.
    trace = common.Trace(slot, pins.command, common.digest([pins.command, pins.study]),
                         pins.graph, pins.threshold, packet.isi,
                         *(tuple(samples[k]) for k in required))
    common.measure(trace, packet, pins.graph, pins.threshold)
    return trace


def audit_window(directory, target, stimulus, slot, pins):
    """Read only one released input. Require a completed post-load measurement."""
    require(type(slot) is int and slot >= 0, 'stem_slot')
    packet = decode(stimulus)
    directory = Path(directory)
    _execution(directory, pins)
    folder = directory/'data'/'ShortBranch'
    study = json.loads(_read(folder/'study.json', pins.study))
    expected = dict(kind='stem_packet_development_v1', complete=True, windows=1,
                    spec=pins.model, stimulus_sha256=pins.stimulus, identity_sha256=pins.graph,
                    training_calls=0, calibration_calls=0, independent_test=False)
    _check_request(expected, {k: study.get(k) for k in expected})
    inputs = directory/'native-inputs'
    _check_request(stimulus, json.loads(_read(inputs/'stimulus.json', pins.stimulus)))
    data = _read(inputs/'model.json', pins.model)
    request = _reference(json.loads(data), target, pins, study['archive'])
    parts = _artifacts(folder, study)
    require(parts['model.json'] == data, 'stem_model')
    _check_request(dict(request, input=stimulus, preflight=False), json.loads(parts['request.json']))
    return _trace(parts['trace.csv.qcf'], packet, slot, pins)
