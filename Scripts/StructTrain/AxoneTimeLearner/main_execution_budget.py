"""Declared main-study resource forecasts and a sampled owned-output guard.

This module never launches or kills a process. The existing Windows job owner
observes the guard's cancellation file and closes its own complete process job.
"""
from __future__ import annotations
from decimal import Decimal, ROUND_CEILING
import json
import math
import os
from pathlib import Path
import shutil
import stat
import time

GIB = 1024**3


def need(value, reason):
    if not value:
        raise ValueError(reason)


def resource_limits(presentations, basis):
    need(type(presentations) is int and presentations in (128, 512, 2048), 'main_resource_training_budget')
    return _resource_limits(presentations,basis,'canonical-whole-process-proxy-wall3-plus900-bytes8-plus1GiB-v1')


def evaluation_resource_limits(basis):
    value=_resource_limits(317,basis,'canonical-whole-process-proxy-wall3-plus900-bytes8-plus1GiB-P6-317-v1')
    value.update(maximum_evaluation_windows=317,maximum_evaluation_samples=317*30001)
    return value


def guarded_selection(recipe,condition,selected_id):
    if recipe.get('kind') == 'axone_robustness_window_control_contract':
        from .robustness_window_control import condition_valid
        condition_valid(recipe, condition, selected_id)
        return
    if recipe.get('kind') == 'axone_robustness_window_batch_contract':
        from .robustness_native_contract import condition_valid
        condition_valid(recipe, condition, selected_id)
        return
    scopes={'axone_main_training_contract':('axone_main_training_configuration','P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'),
            'axone_trained_arbor_growth_contract':('axone_trained_arbor_growth_condition',
                'P8TrainedGrowth/AxoneTrainedArborGrowth.RetainsEveryOldTraceAcrossActualPreparedAttachmentsAndRollback/'),
            'axone_main_evaluation_contract':('axone_main_evaluation_configuration','P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'),
            'axone_all_spans_local_m4_evaluation_contract':('axone_all_spans_local_m4_evaluation_condition',
                'P6AllSpansLocalM4/AxoneLocalM4Evaluation.ImportsCalibratesAndEvaluatesEveryDeclaredOutcome/'),
            'axone_trained_arbor_transfer_contract':('axone_trained_arbor_transfer_condition',
                'P8TrainedM4/AxoneTrainedArborTransfer.PreservesTheRealM4ArchiveInSingleJointAndColdPrivateReadouts/'),
            'axone_conduction_operating_envelope_runtime_contract':('axone_conduction_operating_envelope_runtime_condition',
                'P1OperatingEnvelope/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/')}
    need(recipe.get('kind') in scopes,'main_condition_requires_guarded_protocol')
    kind,prefix=scopes[recipe['kind']]
    need(isinstance(condition,dict) and condition.get('kind')==kind and condition.get('runtime_execution_allowed') is True and
         isinstance(condition.get('id'),str) and condition['id'] and selected_id==prefix+condition['id'],
         'main_condition_selection_mismatch')
    if recipe['kind'] in ('axone_main_evaluation_contract','axone_all_spans_local_m4_evaluation_contract','axone_trained_arbor_transfer_contract',
                         'axone_trained_arbor_growth_contract','axone_conduction_operating_envelope_runtime_contract'):
        need(condition['id'] in recipe.get('bound_condition_ids',[]),'main_eval_condition_not_bound_by_protocol')


def _resource_limits(presentations,basis,rule):
    need(basis['complete_windows'] == 331 and type(basis['total_bytes']) is int and basis['total_bytes'] > 0,
         'main_resource_basis_scope')
    wall = basis['whole_process_wall_seconds']
    need(type(wall) in (int, float) and math.isfinite(wall) and wall > 0, 'main_resource_basis_wall')
    proxy = Decimal(str(wall))/331
    proposed_wall = int((proxy*presentations*3+900).to_integral_value(rounding=ROUND_CEILING))
    proposed_bytes = (Decimal(basis['total_bytes'])/331*presentations*8+GIB)
    rounded_bytes = int((proposed_bytes/GIB).to_integral_value(rounding=ROUND_CEILING))*GIB
    return {'maximum_wall_seconds': min(86400, max(1800, proposed_wall)),
        'maximum_memory_bytes': 4*GIB,
        'maximum_primary_bytes': min(16*GIB, max(2*GIB, rounded_bytes)),
        'maximum_log_bytes': 64*1024**2, 'minimum_free_bytes': 64*GIB,
        'guard_poll_seconds': 1., 'uncapped_wall_forecast_seconds': proposed_wall,
        'wall_forecast_capped': proposed_wall > 86400,
        'raw_forecast_primary_bytes': str(proposed_bytes),
        'resource_rule': rule,
        'forecast_is_measurement_of_current_condition': False,
        'primary_limit_semantics': 'sampled_stop_threshold_not_atomic_byte_ceiling'}


def validate_limits(limits):
    for name, lower, upper in (
        ('maximum_wall_seconds', 1, 86400), ('maximum_memory_bytes', 32*1024**2, 64*GIB),
        ('maximum_primary_bytes', 1, 64*GIB), ('maximum_log_bytes', 1, GIB),
        ('minimum_free_bytes', GIB, 1024*GIB)):
        need(type(limits.get(name)) is int and lower <= limits[name] <= upper, 'main_resource_limit:'+name)
    interval = limits.get('guard_poll_seconds')
    need(type(interval) in (int, float) and math.isfinite(interval) and .05 <= interval <= 5., 'main_resource_poll_interval')


class OutputBudgetGuard:
    def __init__(self, output, cancel_file, limits):
        validate_limits(limits)
        self.output = Path(output).resolve(strict=True)
        self.cancel = Path(cancel_file).absolute()
        need(self.output.is_dir() and self.cancel.parent == self.output and not self.cancel.exists(), 'main_guard_owned_paths')
        self.limits = dict(limits); self.identity = self._identity()
        self.calls = 0; self.samples = 0; self.pid = None; self.last_scan = None
        self.first_stop = None; self.latest = None; self.maximum_observed_bytes = 0

    def _identity(self):
        info = self.output.lstat()
        need(not self.output.is_symlink() and not self.output.is_junction() and stat.S_ISDIR(info.st_mode), 'main_guard_output_identity')
        return info.st_dev, info.st_ino

    def _snapshot(self):
        need(self._identity() == self.identity, 'main_guard_output_replaced')
        total = logs = count = 0
        log_names = {'native-gate/process/stdout.log', 'native-gate/process/stderr.log'}
        for directory, directories, files in os.walk(self.output, followlinks=False):
            for name in directories+files:
                path = Path(directory)/name
                try:
                    info = path.lstat()
                except FileNotFoundError:
                    # Capture-handshake files may be atomically renamed.
                    continue
                need(not path.is_symlink() and not path.is_junction(), 'main_guard_output_reparse_point')
                if stat.S_ISREG(info.st_mode):
                    total += info.st_size; count += 1
                    if path.relative_to(self.output).as_posix() in log_names:
                        logs += info.st_size
        self.maximum_observed_bytes = max(self.maximum_observed_bytes, total)
        return {'total_bytes': total, 'log_bytes': logs, 'files': count,
                'free_bytes': shutil.disk_usage(self.output).free}

    def preflight(self):
        self.latest = self._snapshot()
        need(self.latest['free_bytes'] >= self.limits['minimum_free_bytes']+self.limits['maximum_primary_bytes'],
             'main_guard_insufficient_space_for_case_reservation')
        need(self.latest['total_bytes'] < self.limits['maximum_primary_bytes'], 'main_guard_preexisting_output_over_budget')
        return dict(self.latest)

    def _stop(self, reason, metrics, sample):
        if self.first_stop is not None:
            return
        self.first_stop = {'kind': 'axone_main_resource_stop', 'schema_version': 1, 'reason': reason,
            'pid': self.pid, 'wall_seconds': sample['wall_seconds'], 'observed': metrics,
            'limits': self.limits, 'termination_owner': 'existing_windows_job_backend'}
        with self.cancel.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(self.first_stop, stream, ensure_ascii=False, indent=2, allow_nan=False); stream.write('\n')

    def __call__(self, sample):
        self.calls += 1
        need(type(sample.get('pid')) is int and sample['pid'] > 0 and
             type(sample.get('wall_seconds')) in (int, float) and math.isfinite(sample['wall_seconds']) and
             sample['wall_seconds'] >= 0, 'main_guard_process_sample')
        if self.pid is None:
            self.pid = sample['pid']
        need(sample['pid'] == self.pid, 'main_guard_process_changed')
        now = time.monotonic()
        if self.first_stop is not None or self.last_scan is not None and now-self.last_scan < self.limits['guard_poll_seconds']:
            return
        self.last_scan = now; self.samples += 1; self.latest = self._snapshot()
        for reason, hit in (
            ('primary_output_stop_threshold', self.latest['total_bytes'] >= self.limits['maximum_primary_bytes']),
            ('log_output_stop_threshold', self.latest['log_bytes'] >= self.limits['maximum_log_bytes']),
            ('minimum_remaining_disk_space', self.latest['free_bytes'] < self.limits['minimum_free_bytes'])):
            if hit:
                self._stop(reason, self.latest, sample); break

    def report(self):
        self.latest = self._snapshot()
        return {'kind': 'axone_main_output_guard_report', 'schema_version': 1,
            'calls': self.calls, 'filesystem_samples': self.samples, 'pid': self.pid,
            'stop_requested': self.first_stop is not None, 'first_stop': self.first_stop,
            'latest': self.latest, 'maximum_observed_bytes': self.maximum_observed_bytes,
            'limits': self.limits, 'atomic_byte_ceiling_enforced': False,
            'overshoot_may_include_writes_between_samples_and_shutdown_metadata': True,
            'process_termination_performed_by_this_guard': False}
