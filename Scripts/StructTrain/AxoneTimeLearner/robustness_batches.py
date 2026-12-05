"""Partition complete P7 conditions; never split a stream or invent parents."""
import hashlib
import json

MAXIMUM_BATCH_SAMPLES = 600000


def need(value, reason):
    if not value:
        raise ValueError(reason)


def batches(plan):
    need(plan['kind'] == 'axone_all_spans_robustness_execution_source_plan' and
         plan['runtime_execution_allowed'] is False and plan['parent_models_bound'] is False,
         'P7_batch_source_plan_required')
    result, current, total = [], [], 0

    def finish():
        if not current:
            return
        result.append({'id': 'batch'+str(len(result)).zfill(3),
                       'group_ids': [g['id'] for g in current],
                       'group_indices': [i for i, g in enumerate(plan['groups']) if g in current],
                       'samples': total, 'root_windows': sum(len(g['windows']) for g in current)})

    for group in plan['groups']:
        count = sum(w['maximum_samples'] for w in group['windows'])
        need(type(count) is int and 0 < count <= MAXIMUM_BATCH_SAMPLES,
             'P7_batch_complete_group_exceeds_budget')
        if current and total+count > MAXIMUM_BATCH_SAMPLES:
            finish()
            current, total = [], 0
        current.append(group)
        total += count
    finish()
    need([name for b in result for name in b['group_ids']] == [g['id'] for g in plan['groups']] and
         sum(b['samples'] for b in result) == plan['samples_per_frozen_model'] and
         sum(b['root_windows'] for b in result) == plan['root_windows'], 'P7_batch_coverage_changed')
    return {'kind': 'axone_robustness_batch_source_plan', 'schema_version': 1,
            'span_ms': plan['span_ms'], 'runtime_execution_allowed': False,
            'parent_models_bound': False, 'maximum_batch_samples': MAXIMUM_BATCH_SAMPLES,
            'batch_count': len(result), 'batches': result,
            'group_count': plan['group_count'], 'root_windows': plan['root_windows'],
            'samples_per_frozen_model': plan['samples_per_frozen_model'],
            'complete_groups_preserve_their_reset_and_continuous_history': True}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(',', ':'), allow_nan=False)+'\n').encode()


def generate(source, output):
    base = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'
    files, records = {}, []
    for span in (25, 50, 100, 200, 480):
        name = base+f'all-spans-robustness-execution-source-v1/span{span}_f20000.json'
        raw = (source/name).read_bytes()
        value = batches(json.loads(raw))
        value['execution_plan_record'] = {'workspace_path': name, 'bytes': len(raw),
                                           'sha256': hashlib.sha256(raw).hexdigest()}
        path = base+f'window-batch-source-v1/span{span}_f20000.json'
        files[path] = encode(value)
        records.append({'workspace_path': path, 'span_ms': span, 'bytes': len(files[path]),
                        'sha256': hashlib.sha256(files[path]).hexdigest(),
                        'batch_count': value['batch_count']})
    files[base+'window-batch-source-v1/manifest.json'] = encode({
        'kind': 'axone_robustness_batch_source_manifest', 'schema_version': 1,
        'runtime_execution_allowed': False, 'parent_models_bound': False,
        'maximum_batch_samples': MAXIMUM_BATCH_SAMPLES, 'plans': records})
    for name, raw in files.items():
        need(len(raw) <= 1024**2, 'P7_batch_configuration_exceeds_1MiB')
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            need(path.read_bytes() == raw, 'P7_batch_frozen_configuration_changed')
        else:
            path.write_bytes(raw)
    return files
