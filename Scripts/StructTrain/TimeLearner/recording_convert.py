"""Explicit numeric legacy migration. Source bytes remain authoritative in R0.

No dialect inference, source deletion, training, or scientific verdict.
"""
import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
import struct

from .trace_io import TraceSessionWriter, iter_trace_records, TraceError


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()


def require(value, reason):
    if not value:
        raise TraceError(reason)


def numeric_token(token, *, decimal_comma=False):
    value = token.strip()
    if decimal_comma:
        value = value.replace(',', '.')
    require(re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', value)
            is not None, 'invalid_legacy_numeric_token')
    result = float(value)
    require(math.isfinite(result), 'nonfinite_legacy_numeric_token')
    return result


def integer_token(token):
    value=token.strip()
    require(re.fullmatch(r'[+-]?[0-9]+',value) is not None, 'invalid_legacy_integer_token')
    result=int(value)
    require(-(2**31)<=result<2**31, 'legacy_integer_out_of_range')
    return result


def _rows(source, layout, width, packet, value_type='float64'):
    if layout == 'native-probe-csv':
        with source.open(newline='', encoding='utf-8') as stream:
            reader = csv.reader(stream)
            require(next(reader, None) == ['time', 'stimulus']+[f'soma{i}' for i in range(width-1)],
                    'unknown_probe_csv_schema')
            for fields in reader:
                require(len(fields) == width+1, 'ragged_legacy_trace')
                yield [numeric_token(v) for v in fields]
    else:
        indexed = layout == 'index-time-values'
        with source.open(encoding='utf-8-sig') as stream:
            for index, line in enumerate(stream):
                fields = line.split()
                require(len(fields) == width+1+indexed, 'unknown_statistic_layout')
                if indexed:
                    require(fields[0] == str(index), 'legacy_statistic_index_changed')
                    fields = fields[1:]
                parse=integer_token if value_type=='int32' else lambda v:numeric_token(v,decimal_comma=True)
                yield [numeric_token(fields[0],decimal_comma=True)]+[parse(v) for v in fields[1:]]


def convert(source, output, *, layout, expected_sha256, packet_path=None,
            width=None, dry_run=False, value_type='float64', dimensions=None, units=None):
    if layout in ('recognition-observation-1','recognition-observation-2'):
        from .recording_recognition_convert import convert_recognition
        require(packet_path is None and value_type=='float64' and dimensions is None and units is None,
                'recognition_packet_is_source')
        return convert_recognition(source,output,expected_sha256=expected_sha256,
                                   schema=int(layout[-1]),width=width,dry_run=dry_run)
    require(layout in ('native-probe-csv', 'time-values', 'index-time-values'), 'unknown_legacy_layout')
    source = Path(source).resolve(strict=True)
    before = source.stat()
    require(file_hash(source) == expected_sha256, 'legacy_source_hash_mismatch')
    packet = None
    packet_hash = None
    if layout == 'native-probe-csv':
        require(packet_path is not None, 'probe_packet_required')
        packet_path = Path(packet_path).resolve(strict=True)
        packet_hash = file_hash(packet_path)
        from .native_evidence import parse_json_bytes
        packet = parse_json_bytes(packet_path.read_bytes())
        require(packet.get('kind') == 'timelearner_native_probe_evidence' and
                type(packet.get('evidence_schema_version')) is int and
                packet['evidence_schema_version'] in (1, 2), 'unknown_legacy_probe_packet')
        observation = packet.get('observation')
        require(observation is None or type(observation) is dict and
                type(observation.get('complete')) is bool and type(observation.get('valid')) is bool and
                type(observation.get('sample_count')) is int and observation['sample_count']>=0,
                'unknown_legacy_probe_observation')
        spec = observation['specification'] if observation else packet['requested_specification']
        if observation is None:
            # Rejected before preparation has no measured baseline. Its exact
            # declared CSV header still names the writer's actual columns; do
            # not replace those with the empty requested baseline dimensions.
            with source.open(newline='',encoding='utf-8') as data:
                header=next(csv.reader(data),None)
            require(type(header) is list and len(header)>=2 and header==
                    ['time','stimulus']+[f'soma{i}' for i in range(len(header)-2)],'unknown_probe_csv_schema')
            width=len(header)-1
        else:width = len(spec['baseline'])+1
        trial = spec['trial_id']
    else:
        require(type(width) is int and width > 0, 'statistic_width_required')
        trial = 'legacy-statistic'
    require(value_type in ('float64','int32'), 'unsupported_legacy_value_type')
    if packet:
        require(value_type=='float64' and dimensions is None and units is None, 'probe_schema_is_fixed')
    else:
        require(units in ('1','V','A','s','Hz','Ohm','F','m'), 'unknown_legacy_units')
        if dimensions is None: dimensions=[width]
        require(type(dimensions) is list and 1<=len(dimensions)<=8 and
                all(type(x) is int and x>0 for x in dimensions) and math.prod(dimensions)==width,
                'legacy_matrix_shape')
    def numeric_bytes(row):
        return struct.pack('<d',row[0])+struct.pack('<'+('d' if value_type=='float64' else 'i')*(len(row)-1),*row[1:])
    samples = 0
    decoded = hashlib.sha256()
    previous = None
    for row in _rows(source, layout, width, packet, value_type):
        require(all(math.isfinite(v) for v in row), 'nonfinite_legacy_numeric_token')
        require(previous is None or row[0] > previous, 'legacy_clock_not_increasing')
        decoded.update(numeric_bytes(row))
        previous = row[0]; samples += 1
    if packet:
        require(samples == (packet['observation']['sample_count'] if packet['observation'] else 0),
                'legacy_packet_sample_count_mismatch')
    def unchanged():
        after = source.stat()
        require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) and
                file_hash(source) == expected_sha256, 'legacy_source_changed')
        require(packet_path is None or file_hash(packet_path) == packet_hash, 'legacy_packet_changed')
    unchanged()
    result = dict(kind='nmsdk_recording_conversion', schema_version=1, layout=layout,
                  source_sha256=expected_sha256, source_bytes=before.st_size,
                  packet_sha256=packet_hash, samples=samples, channels=width,
                  decoded_numeric_sha256=decoded.hexdigest(), value_type=value_type, dimensions=dimensions, units=units,
                  **({'decoded_binary64_sha256':decoded.hexdigest()} if value_type=='float64' else {}), dry_run=bool(dry_run),
                  scientific_verdict=None, original_bytes_retained=True)
    if dry_run:
        return result
    output = Path(output)
    output.mkdir(parents=False, exist_ok=False)
    target = output/'recording.nmrec'
    with target.open('xb') as data, (output/'recording.nmrec.index').open('xb') as index:
        session = TraceSessionWriter(data, dict(source_sha256=expected_sha256), index=index)
        names = ['stimulus']+[f'soma{i}' for i in range(width-1)] if packet else [f'value{i}' for i in range(width)]
        channels=([dict(name=name,units='model_units_SI_unverified',source='declared_legacy:'+name) for name in names]
                  if packet else [dict(name='matrix',units=units,source='declared_legacy:matrix')])
        stream = session.register_stream(channels,value_type=value_type,dimensions=dimensions)
        session.begin_trial(stream, dict(trial_id=trial, source_layout=layout))
        for row in _rows(source, layout, width, packet, value_type):
            session.append_sample(stream, row[0], row[1:])
        observation = packet['observation'] if packet else None
        metadata = {'packet': packet} if packet else {}
        session.end_observation(stream, complete=bool(observation and observation['complete']),
                                valid=bool(observation and observation['valid']),
                                reason=packet['native_status'] if packet else 'legacy_window_unknown', **metadata)
        session.end_run(dict(execution='converted'))
    # Independent decoder checks every numeric bit and complete semantic closure.
    actual = hashlib.sha256()
    pending = False
    with target.open('rb') as data:
        for record in iter_trace_records(data):
            if record['kind'] == 'sample_tile':
                if record['offset'] == 0:
                    require(not pending, 'converted_sample_overlap')
                    actual.update(struct.pack('<d', record['time']));pending=True
                actual.update(record['values'])
                if record['offset']+len(record['values'])//(8 if value_type=='float64' else 4) == record['total']:
                    pending=False
    require(not pending and actual.hexdigest() == decoded.hexdigest(), 'converted_numeric_bits_changed')
    unchanged()
    result.update(container_sha256=file_hash(target), container_bytes=target.stat().st_size)
    with (output/'conversion.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write('\n')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--layout', required=True, choices=('native-probe-csv', 'time-values', 'index-time-values',
                                                         'recognition-observation-1','recognition-observation-2'))
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--packet', type=Path)
    parser.add_argument('--width', type=int)
    parser.add_argument('--value-type',choices=('float64','int32'),default='float64')
    parser.add_argument('--dimensions',type=int,nargs='+')
    parser.add_argument('--units',choices=('1','V','A','s','Hz','Ohm','F','m'))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    print(json.dumps(convert(args.source, args.output, layout=args.layout, expected_sha256=args.expected_sha256,
                             packet_path=args.packet, width=args.width, dry_run=args.dry_run,
                             value_type=args.value_type,dimensions=args.dimensions,units=args.units), allow_nan=False))


if __name__ == '__main__':
    main()
