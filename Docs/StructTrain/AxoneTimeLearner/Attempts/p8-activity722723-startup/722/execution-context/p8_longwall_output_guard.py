"""Explicit long-wall adapter for the unchanged sampled file-output guard.

The legacy guard validates a wall metadata field but enforces bytes/logs/disk,
not elapsed time. The Native Windows Job retains the actual elapsed-time limit.
Only the independently qualified520 runtime may use this adapter. No globals,
frozen SDK files or live controllers are patched.
"""
from pathlib import Path

from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.windows_process import wall_budget_limit

FINGERPRINT='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'


def need(condition,reason):
    if not condition:raise ValueError('p8_longwall_output_guard_'+reason)


class LongWallOutputGuard(OutputBudgetGuard):
    def __init__(self,output,cancel_file,limits,manifest):
        need(manifest['runtime_fingerprint']==FINGERPRINT and
            manifest['build_flags']['windows_wall_budget_policy']=='bounded_7day_v1' and
            manifest['build_flags']['windows_maximum_wall_seconds']=='604800' and wall_budget_limit(manifest)==604800,
            'qualified520_runtime_required')
        wall=limits.get('maximum_wall_seconds')
        need(type(wall) is int and 1<=wall<=604800,'explicit_bounded_Native_wall')
        verify_runtime(manifest)
        declared=dict(limits);projection=dict(limits);projection['maximum_wall_seconds']=min(wall,86400)
        # Preserve every inherited non-wall validation and owned-path check.
        # The projection is constructor validation only, never the Native limit.
        super().__init__(output,cancel_file,projection)
        self.limits=declared
        self.wall_ownership=dict(kind='axone_P8_explicit_longwall_file_guard_adapter',schema_version=1,
            runtime_fingerprint=FINGERPRINT,actual_Native_wall_seconds=wall,
            legacy_constructor_wall_projection=projection['maximum_wall_seconds'],
            elapsed_time_termination_owner='qualified_windows_Native_Job_backend',
            this_guard_enforces_elapsed_time=False,nonwall_validation_and_sampling_unchanged=True)

    def report(self):
        return dict(super().report(),wall_ownership=dict(self.wall_ownership))


def make_guard(output,policy,manifest):
    return LongWallOutputGuard(output,Path(output)/'resource-cancel.json',dict(
        maximum_wall_seconds=policy['native_limits']['maximum_wall_seconds'],
        maximum_memory_bytes=policy['native_limits']['memory_bytes'],**policy['primary_limits']),manifest)
