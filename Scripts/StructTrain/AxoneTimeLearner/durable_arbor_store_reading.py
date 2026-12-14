"""Independent bounded reader for AxoneArborObservationStore schema1.

No model execution or calibration. Expected requests must come from the design.
File integrity and complete native frames do not attest live physical ownership,
declaration call order, or terminal waveforms absent from this store format.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import stat
import zlib

from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import (
    audit_observation, close, number)
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def need(condition, reason):
    if not condition:
        raise ValueError('durable_arbor_store_' + reason)


def integer(value, maximum, minimum=0):
    need(type(value) in (int, float) and math.isfinite(value) and
         minimum <= value <= maximum and int(value) == value, 'integer')
    return int(value)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def signature(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def strict_json(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            need(key not in out, 'duplicate_json_key')
            out[key] = value
        return out

    def floating(text):
        value = float(text)
        need(math.isfinite(value), 'nonfinite_json_number')
        return value

    def constant(_):
        raise ValueError('durable_arbor_store_nonfinite_json_number')

    need(type(raw) is bytes and raw, 'json_bytes')
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs,
                       parse_float=floating, parse_constant=constant)
    need(type(value) is dict, 'json_object')
    return value


def safe_name(name):
    need(type(name) is str and name not in ('', '.', '..') and
         not any(c in name for c in '/\\:\x00') and
         name == name.rstrip(' .'), 'member_name')
    return name


def regular(path, directory=False):
    value = path.lstat()
    need(not stat.S_ISLNK(value.st_mode) and
         not getattr(value, 'st_file_attributes', 0) & 0x400 and
         (stat.S_ISDIR(value.st_mode) if directory else stat.S_ISREG(value.st_mode)),
         'link_or_wrong_file_type')


def raw_file(path, maximum):
    regular(path)
    length = integer(path.stat().st_size, maximum, 1)
    with path.open('rb') as stream:
        raw = stream.read(length + 1)
    need(len(raw) == length and path.stat().st_size == length, 'changed_file_size')
    return raw


def check_record(record, raw, maximum):
    need(type(record) is dict and integer(record['bytes'], maximum, 1) == len(raw) and
         signature(record['sha256']) and sha(raw) == record['sha256'], 'file_record')


def unpack(raw, declared, expected_sha, maximum):
    """Qt's uint32 BE length plus exactly one bounded zlib stream."""
    size = integer(declared, maximum, 1)
    need(type(raw) is bytes and len(raw) >= 5 and
         int.from_bytes(raw[:4], 'big') == size and signature(expected_sha), 'compression_header')
    decoder = zlib.decompressobj()
    output = bytearray()
    for offset in range(4, len(raw), 65536):
        pending = raw[offset:offset+65536]
        while pending:
            block = decoder.decompress(pending, min(65536, size-len(output)+1))
            output.extend(block)
            need(len(output) <= size, 'decompression_expanded_beyond_declaration')
            need(not decoder.unused_data, 'trailing_compressed_data')
            pending = decoder.unconsumed_tail
    need(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and
         len(output) == size and sha(output) == expected_sha, 'decompressed_length_or_hash')
    return strict_json(bytes(output))


def identity(value, channels=None):
    need(type(value) is dict and value['valid'] is True and value['diagnostics'] == [] and
         signature(value['sha256']) and value['sha256'] == digest(value['model']), 'physical_image')
    nodes = value['model']['nodes']
    need(type(nodes) is list and nodes and all(type(n) is dict and type(n['path']) is str for n in nodes) and
         len({n['path'] for n in nodes}) == len(nodes), 'physical_nodes')
    if channels is not None:
        root, = [n for n in nodes if n['path'] == '$']
        # ModelIdentity also persists property metadata such as its mask. Compare
        # the binding and typed scalar; retain all metadata in the image digest.
        parameter = root['parameters']['NumSomaMembraneParts']
        need(parameter['binding'] is False and parameter['data'] ==
             dict(type='signed_integer', value=str(channels)), 'typed_soma_count')
        need({n['path'] for n in nodes if re.fullmatch(r'\$\.Soma[1-9][0-9]*', n['path'])} ==
             {'$.Soma'+str(i+1) for i in range(channels)}, 'physical_soma_roster')
    return value['sha256']


REQUEST_KEYS = frozenset('run_id trial_id sample_id label pattern_hash pattern_isi duration_s '
    'maximum_samples reset_policy record_threshold_potential soma_layout'.split())


def request_signature(request):
    frequency = number(request['frequency_hz'])
    end_tick = integer(request['end_tick'], 1000000, 1)
    need(frequency > 0 and type(request['soma_channels']) is int and
         1 <= request['soma_channels'] <= 64, 'design_grid')
    for key in ('receiver_id', 'run_id', 'trial_id', 'sample_id'):
        need(type(request[key]) is str and request[key], 'design_' + key)
    need(request['label'] in ('target', 'foil'), 'design_label')
    isi, ticks = request['pattern_isi'], request['source_ticks']
    need(type(isi) is list and isi and all(number(v) > 0 for v in isi) and
         type(ticks) is list and len(ticks) == len(isi) and
         all(type(t) is int and 0 < t <= end_tick and (i == 0 or t > ticks[i-1])
             for i, t in enumerate(ticks)), 'design_packet')
    return dict(**{k:request[k] for k in ('run_id', 'trial_id', 'sample_id', 'label', 'pattern_isi')},
                pattern_hash=digest(isi), duration_s=end_tick/frequency, maximum_samples=end_tick+1,
                reset_policy='reset_per_trial', record_threshold_potential=True,
                soma_layout='full_physical_receiver')


def events(values, samples):
    need(type(values) is list, 'events_array')
    end = -1
    for event in values:
        need(type(event) is dict and set(event) == {'onset_tick','end_tick','peak','right_censored'},
             'event_fields')
        onset = integer(event['onset_tick'], samples-1)
        stop = integer(event['end_tick'], samples, onset+1)
        need(onset >= end and number(event['peak']) > 0 and type(event['right_censored']) is bool and
             (not event['right_censored'] or stop == samples), 'event_extent')
        end = stop


def audit_physical(joint, envelopes, requests):
    """Bind every complete native observation to persisted tree+receiver images."""
    need(joint['kind'] == 'axone_arbor_joint_physical_observation' and
         type(joint['schema_version']) is int and joint['schema_version'] == 1 and
         joint['capture_complete'] is True and joint['physical_capture_complete'] is True and
         joint['reasons'] == [], 'joint_complete')
    tree = identity(joint['tree_before'])
    need(joint['tree_before'] == joint['tree_after'], 'tree_changed')
    first = requests[0]
    frequency = number(first['frequency_hz'])
    count = integer(joint['samples'], 1000001, 2)
    need(count == first['end_tick']+1, 'joint_samples')
    stimulus = joint['stimulus']
    need(number(stimulus['frequency_hz']) == frequency and
         integer(stimulus['end_tick'], 1000000, 1) == first['end_tick'] and
         integer(stimulus['maximum_samples'], 1000001, 2) == count and
         stimulus['source_isi_s'] == first['pattern_isi'] and
         stimulus['expected_source_ticks'] == first['source_ticks'] and
         stimulus['trial_id'] == first['trial_id'] and
         first['run_id'] == stimulus['run_id']+'/'+first['receiver_id'] and
         number(stimulus['amplitude']) == 1 and number(stimulus['pulse_width_s']) > 0,
         'physical_stimulus_design')
    events(joint['source_events'], count)
    need([integer(e['onset_tick'], count-1) for e in joint['source_events']] == first['source_ticks'] and
         all(e['right_censored'] is False and number(e['peak']) == 1 and
             abs((e['end_tick']-e['onset_tick'])/frequency-stimulus['pulse_width_s']) <= 2/frequency
             for e in joint['source_events']), 'physical_source_events')
    bindings = joint['bindings']['receivers']
    need(type(bindings) is list and [b['id'] for b in bindings] ==
         [q['receiver_id'] for q in requests], 'physical_binding_roster')
    rows = {}
    shared = None
    for envelope, request, binding in zip(envelopes, requests, bindings):
        rid = request['receiver_id']
        native, physical = envelope['native'], envelope['physical']
        need(envelope['receiver_id'] == envelope['declared_receiver_id'] == physical['id'] == rid,
             'physical_receiver_id')
        channels = request['soma_channels']
        receiver = identity(physical['model_before'], channels)
        need(physical['model_before'] == physical['model_after'], 'receiver_changed')
        composite = digest(dict(tree=tree, receiver=receiver, frequency_hz=frequency))
        need(native['model_before'] == native['model_after'] == composite, 'composite_revision_binding')
        row = audit_observation(native, request)
        source = digest([[f[k] for k in ('time','stimulus','stimulus_history')] for f in native['samples']])
        stream = (native['begin'], native['end'], native['stimulus_times'], source)
        need(shared is None or stream == shared, 'shared_native_stream')
        shared = stream
        need(close(number(stimulus['begin_s']), native['begin']) and
             close(number(stimulus['end_s']), native['end']), 'physical_native_clock')
        need(len(binding['paths']) == len(physical['terminal_events']) == channels, 'terminal_roster')
        for path in physical['terminal_events']:
            events(path, count)
        events(physical['neuron_events'], count)
        rows[rid] = dict(**row, physical_receiver_sha256=receiver,
                        composite_revision_bound_to_persisted_images=True,
                        terminal_events=sum(len(p) for p in physical['terminal_events']),
                        physical_neuron_events=len(physical['neuron_events']))
    return dict(complete=True, receivers=rows, tree_sha256=tree, shared_samples=count,
                full_native_frames_read=sum(r['samples'] for r in rows.values()),
                physical_binding_complete=True, terminal_events_reconstructed_from_samples=False,
                physical_neuron_events_reconstructed_from_samples=False,
                physical_ownership_attested=False, declaration_capture_order_attested=False)


def audit_window(root, reference, *, requests, phase, ordinal,
                 maximum_json_bytes=128*1024**2, maximum_window_bytes=512*1024**2,
                 maximum_uncompressed_window_bytes=512*1024**2):
    """Read one content-addressed window; partial capture remains non-calibrating."""
    root = Path(root)
    need(root.is_absolute() and signature(reference), 'root_or_reference')
    regular(root, directory=True)
    need(type(requests) is list and 1 <= len(requests) <= 16 and
         type(phase) is str and phase and type(ordinal) is int and ordinal >= 0, 'expected_window')
    ids = [r['receiver_id'] for r in requests]
    need(len(set(ids)) == len(ids), 'duplicate_receiver')
    signatures = [request_signature(q) for q in requests]
    for q in requests[1:]:
        need(all(q[k] == requests[0][k] for k in
                 ('trial_id','sample_id','pattern_isi','source_ticks','frequency_hz','end_tick')),
             'not_one_declared_packet')
    directory = root/reference
    regular(directory, directory=True)
    raw = raw_file(directory/'manifest.json', 2*1024**2)
    need(sha(raw) == reference, 'manifest_reference')
    manifest = strict_json(raw)
    need(manifest['kind'] == 'axone_arbor_observation_window' and
         type(manifest['schema_version']) is int and manifest['schema_version'] == 1 and
         manifest['compression'] == 'qt_qcompress_zlib_v1' and
         manifest['phase'] == phase and integer(manifest['ordinal'], 100000) == ordinal and
         type(manifest['calibration_loadable']) is bool, 'manifest_schema')
    header_raw = raw_file(root/'store.json', 1024**2)
    need(manifest['store_header']['file'] == 'store.json', 'header_name')
    check_record(manifest['store_header'], header_raw, 1024**2)
    header = strict_json(header_raw)
    need(header['kind'] == 'axone_arbor_observation_store' and type(header['schema_version']) is int and
         header['schema_version'] == 1 and header['compression'] == 'qt_qcompress_zlib_v1' and
         header['potential_units'] == 'arbitrary_model_units', 'header_schema')
    json_limit = integer(header['maximum_json_bytes'], 256*1024**2, 1)
    window_limit = integer(header['maximum_window_bytes'], 2*1024**3, json_limit)
    integer(header['maximum_store_bytes'], 128*1024**3, window_limit)
    integer(header['maximum_windows'], 100000, 1)
    integer(header['maximum_files'], 100000, 1)
    maximum_json_bytes = min(maximum_json_bytes, json_limit)
    maximum_window_bytes = min(maximum_window_bytes, window_limit)
    declaration_record = manifest['declaration']
    name = safe_name(declaration_record['file'])
    need(re.fullmatch(r'declaration-[0-9a-f]{64}\.json', name), 'declaration_filename')
    declaration_raw = raw_file(root/name, 1024**2)
    check_record(declaration_record, declaration_raw, 1024**2)
    need(name == 'declaration-'+sha(declaration_raw)+'.json', 'declaration_address')
    declaration = strict_json(declaration_raw)
    need(type(declaration['receivers']) is list and all(
        type(row) is dict and set(row) == {'receiver_id','request'} and
        type(row['request']) is dict and set(row['request']) == REQUEST_KEYS and
        row['request']['record_threshold_potential'] is True for row in declaration['receivers']),
        'declaration_request_types')
    need(declaration['kind'] == 'axone_arbor_expected_window' and
         type(declaration['schema_version']) is int and declaration['schema_version'] == 1 and
         declaration['phase'] == phase and integer(declaration['ordinal'], 100000) == ordinal and
         declaration['receivers'] == [dict(receiver_id=rid, request=s) for rid,s in zip(ids,signatures)],
         'independent_declaration_mismatch')
    members = manifest['members']
    need(type(members) is list and 1 <= len(members) <= 33, 'member_count')
    names = [safe_name(m['file']) for m in members]
    need(len(set(names)) == len(names) and all(n.endswith('.json.z') for n in names), 'member_roster')
    need({p.name for p in directory.iterdir()} == set(names) | {'manifest.json'}, 'window_namespace')
    total = len(raw)
    json_total = 0
    for member in members:
        total += integer(member['bytes'], maximum_window_bytes, 1)
        json_total += integer(member['json_bytes'], maximum_json_bytes, 1)
    need(total <= maximum_window_bytes and json_total <= maximum_uncompressed_window_bytes,
         'window_budget')
    decoded = []
    for member in members:
        raw = raw_file(directory/member['file'], maximum_window_bytes)
        check_record(member, raw, maximum_window_bytes)
        decoded.append(unpack(raw, member['json_bytes'], member['json_sha256'], maximum_json_bytes))
    need([(m['file'],m['role'],m['receiver_id']) for m in members] ==
         [('joint.json.z','joint','')]+[(str(i)+'.receiver.json.z','receiver',rid) for i,rid in enumerate(ids)],
         'member_roles_or_order')
    joint, envelopes = decoded[0], decoded[1:]
    for envelope, rid in zip(envelopes, ids):
        need(envelope['kind'] == 'axone_arbor_receiver_observation' and
             type(envelope['schema_version']) is int and envelope['schema_version'] == 1 and
             envelope['receiver_id'] == envelope['declared_receiver_id'] == rid,
             'receiver_schema')
    complete = manifest['calibration_loadable']
    if complete:
        need(manifest['validation_error'] == '', 'loadable_validation_error')
        physical = audit_physical(joint, envelopes, requests)
    else:
        # Preserve readable diagnostic data without interpreting truncated frames
        # as complete calibration or inferring the absent model_after revision.
        need(joint['capture_complete'] is False or joint['physical_capture_complete'] is False or
             any(type(e.get('native')) is not dict or e['native'].get('complete') is not True or
                 e['native'].get('valid') is not True for e in envelopes) or
             bool(manifest['validation_error']), 'nonloadable_without_diagnostic')
        physical = dict(complete=False, physical_binding_complete=False,
                        full_native_frames_read=0, incomplete_capture_retained=True)
    return dict(complete=True, reference=reference, phase=phase, ordinal=ordinal,
                calibration_loadable=complete, storage_file_audit_complete=True,
                compressed_member_bytes=sum(m['bytes'] for m in members),
                uncompressed_member_bytes=json_total, members_read=len(members),
                physical=physical, classification_evaluated=False, threshold_selected=False,
                full_P8_accepted=False, models_executed=False)
