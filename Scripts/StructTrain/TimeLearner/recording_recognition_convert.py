"""Explicit migration of recognition observation schema 1/2; no execution claim."""
import hashlib
import json
import math
from pathlib import Path
import struct

from .native_evidence import parse_json_bytes
from .recording_convert import file_hash, require
from .recognition_trial_evidence import FIELDS
from .model_identity import canonical_model_sha256
from .recording_observations import load_recorded_observation
from .trace_io import TraceSessionWriter


def _bits(value):
    """Independent exact numeric fingerprint, including event history snapshots."""
    digest = hashlib.sha256()
    def visit(item):
        if type(item) in (float, int):
            require(math.isfinite(item), 'nonfinite_legacy_recognition_number')
            digest.update(b'd'+struct.pack('<d', item))
        elif isinstance(item, list):
            digest.update(b'a'+struct.pack('<Q', len(item)))
            for child in item:
                visit(child)
        elif type(item) is dict:
            digest.update(b'o')
            for key in sorted(item):
                digest.update(key.encode('utf-8')+b'\0'); visit(item[key])
        else:
            digest.update(json.dumps(item, ensure_ascii=False).encode('utf-8')+b'\0')
    visit(value)
    return digest.hexdigest()


def convert_recognition(source, output, *, expected_sha256, schema, width=None, dry_run=False):
    require(type(schema) is int and schema in (1, 2), 'unknown_legacy_recognition_schema')
    source = Path(source).resolve(strict=True)
    before = source.stat()
    require(0 < before.st_size <= 256*1024*1024, 'legacy_recognition_input_budget')
    require(file_hash(source) == expected_sha256, 'legacy_source_hash_mismatch')
    legacy = parse_json_bytes(source.read_bytes())
    fields = FIELDS | ({'threshold_potential_source'} if schema == 2 else set())
    require(type(legacy) is dict and set(legacy) == fields and legacy['kind'] == 'native_recognition_trial'
            and type(legacy['schema_version']) is int and legacy['schema_version'] == schema,
            'unknown_legacy_recognition_schema')
    samples = legacy['samples']
    require(type(samples) is list and type(legacy['maximum_samples']) is int and
            len(samples) <= legacy['maximum_samples'], 'legacy_recognition_sample_budget')
    require(samples or not (legacy['complete'] and legacy['valid']), 'empty_completed_recognition')
    if samples:
        require(type(samples[0]) is dict and type(samples[0].get('soma')) is list,
                'legacy_recognition_sample_shape')
        actual = len(samples[0]['soma'])
        require(width is None or width == actual, 'legacy_recognition_channel_count')
        width = actual
    require(type(width) is int and width > 0, 'legacy_recognition_channel_count_required')
    sample_fields = {'time','stimulus','soma','lt_output','stimulus_history','spike_history'}
    if schema == 2:
        sample_fields.add('lt_potential')
    previous = None
    for row in samples:
        require(type(row) is dict and set(row) == sample_fields and type(row['soma']) is list and
                len(row['soma']) == width and type(row['time']) in (int,float) and
                (previous is None or row['time'] > previous), 'legacy_recognition_sample_shape_or_clock')
        for key in ('stimulus_history','spike_history'):
            require(type(row[key]) is list and all(type(n) in (int,float) for n in row[key]),
                    'legacy_recognition_history')
        require(all(type(row[k]) in (int,float) for k in ('stimulus','lt_output')) and
                all(type(n) in (int,float) for n in row['soma']) and
                (schema == 1 or type(row['lt_potential']) in (int,float)), 'legacy_recognition_numeric_type')
        previous = row['time']
    digest = _bits(legacy)
    def unchanged():
        after = source.stat()
        require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns) ==
                (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) and
                file_hash(source) == expected_sha256, 'legacy_source_changed')
    unchanged()
    receipt = dict(kind='nmsdk_recording_conversion',schema_version=1,
        layout=f'recognition-observation-{schema}',source_sha256=expected_sha256,source_bytes=before.st_size,
        samples=len(samples),channels=width,decoded_binary64_sha256=digest,dry_run=bool(dry_run),
        scientific_verdict=None,original_bytes_retained=True)
    if dry_run:
        return receipt
    output = Path(output); output.mkdir(parents=False,exist_ok=False)
    target = output/'recording.nmrec'
    with target.open('xb') as data, (output/'recording.nmrec.index').open('xb') as index:
        session = TraceSessionWriter(data,dict(source_sha256=expected_sha256),index=index)
        names = ['stimulus']+[f'soma{i}' for i in range(width)]+['lt_output']+(['lt_potential'] if schema==2 else [])
        stream = session.register_stream([dict(name=n,units='native_model_units',source='declared_legacy:'+n) for n in names])
        reference = dict(kind='nmsdk_recorded_recognition_samples',schema_version=1,container=target.name,
            stream=stream,trial=1,channels=width,offset=session.writer.offset,
            sequence=session.writer.sequence,preceding_raw_bytes=session.writer.raw_bytes)
        packet = {k:v for k,v in legacy.items() if k != 'samples'}
        packet.update(schema_version=3,source_observation_schema=schema,sample_count=len(samples),samples_ref=reference)
        session.begin_trial(stream,dict(trial_id=legacy['trial_id']))
        histories = None
        for row in samples:
            current = tuple(struct.pack('<'+'d'*len(row[k]),*row[k]) for k in ('stimulus_history','spike_history'))
            if histories != current:
                session.append_event(stream,dict(kind='raw_event_histories',time=row['time'],
                    stimulus_history=row['stimulus_history'],spike_history=row['spike_history'],
                    stimulus_history_binary64_le=current[0].hex(),spike_history_binary64_le=current[1].hex()))
                histories = current
            values = [row['stimulus'],*row['soma'],row['lt_output']]+([row['lt_potential']] if schema==2 else [])
            session.append_sample(stream,row['time'],values)
        session.end_observation(stream,complete=legacy['complete'],valid=legacy['valid'],reason=legacy['reason'],packet=packet)
        session.end_run(dict(execution='converted'))
    (output/'trial.json').write_text(json.dumps(packet,ensure_ascii=False,allow_nan=False),encoding='utf-8')
    artifacts = [dict(path=p.name,bytes=p.stat().st_size,sha256=file_hash(p))
                 for p in (target,output/'recording.nmrec.index',output/'trial.json')]
    execution = dict(kind='nmsdk_legacy_recording_conversion',schema_version=1,artifacts=artifacts,
                     source_sha256=expected_sha256,native_execution=False,scientific_verdict=None)
    execution['sha256'] = canonical_model_sha256(execution)
    (output/'execution.json').write_text(json.dumps(execution),encoding='utf-8')
    restored = load_recorded_observation(output/'trial.json')
    require(_bits(restored) == digest, 'converted_recognition_numeric_bits_changed')
    unchanged()
    receipt.update(container_sha256=file_hash(target),container_bytes=target.stat().st_size,
                   mapping_ids=dict(stream=stream,trial=1,trial_id=legacy['trial_id']))
    (output/'conversion.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    return receipt
