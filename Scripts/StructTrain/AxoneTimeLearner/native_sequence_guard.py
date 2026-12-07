"""Pure handoff/sequence guards. Process authority is supplied by retained handles."""
SHARED_ROOT = '3fad74364933325d415c4dc6bfb25d9ec74f8eb8'
TARGET_ROOT = '4429c5d86a709e7a4d0b319f7756944dc9347958'
OLD_PHASE = 'waiting_for_original175_and195_closure'


def need(condition, reason):
    if not condition:
        raise ValueError('native_sequence_' + reason)


def launch(value):
    need(value['kind'] == 'axone_reserved_native_sequence_launch' and value['schema_version'] == 1 and
         value['execution_node'] == 'AQUA3060', 'launch_scope')
    expected = [dict(id='shared216', root_commit=SHARED_ROOT, attempt='shared-training-foundations216-3fad7436-01',
                     expected_count=216, native_wall_seconds=86400, native_memory_bytes=8 * 1024**3,
                     maximum_primary_bytes=8 * 1024**3, outer_wall_seconds=87000),
                dict(id='targeted13', root_commit=TARGET_ROOT, attempt='bank-targeted13-4429c5d8-01',
                     expected_count=13, native_wall_seconds=21600, native_memory_bytes=8 * 1024**3,
                     maximum_primary_bytes=2 * 1024**3, outer_wall_seconds=22200)]
    need(value['stages'] == expected, 'ordered_original_limits')
    need(value['maximum_wait_seconds'] == 172800 and value['scheduler_limit'] == 'PT96H' and
         value['metadata_only_handoff_required'] is True and value['source_qualification_required'] is True and
         value['stop_only_exact_waiting_metadata'] is True and value['stop_running_native'] is False and
         value['original_g06_replayed'] is False and value['full_P8_accepted'] is False and
         value['resume_original_poller_after_both_closed'] is True, 'launch_semantics')
    need(value['original_waiter_pid'] == 11536 and value['original_waiter_creation_unix_ms'] == 1796582704978 and
         value['original_195_pid'] == 10588 and value['original_195_creation_unix_ms'] == 1796592816864, 'declared_process_identity')
    return expected


def handoff(config, old, ready, original195, *, producer_root, no_native_outputs, same_waiter_identity):
    launch(config)
    need(old['kind'] == 'axone_full216_reserved_node_native_owner' and old['root_commit'] == SHARED_ROOT and
         old['finished'] is False and old['complete'] is False and old['native216_started'] is False and
         old['poller_restarted'] is False and old['models_executed'] is False and old['phase'] == OLD_PHASE, 'waiter_not_idle')
    need(ready['kind'] == 'axone_native_sequence_ready' and ready['producer_root'] == producer_root and
         ready['source_admission_verified'] is True and ready['models_executed'] is False and
         ready['awaiting_metadata_handoff'] is True and type(ready['pid']) is int and ready['pid'] > 0, 'replacement_not_ready')
    need(original195['pid'] == config['original_195_pid'] and original195['running'] is True and
         original195['creation_unix_ms'] == config['original_195_creation_unix_ms'] and
         original195['owner_finished'] is False, 'original_native195_not_live')
    need(no_native_outputs is True and same_waiter_identity is True, 'native_already_started_or_wrong_process')
    return dict(waiter_was_idle=True, original195_running=True, original216_not_started=True,
                no_native_or_scientific_process_stop_authorized=True)


def closed_stage(value):
    return (type(value) is dict and value.get('all_owned_processes_closed') is True and
            value.get('sealed') is True and value.get('quantity_settled') is True)
