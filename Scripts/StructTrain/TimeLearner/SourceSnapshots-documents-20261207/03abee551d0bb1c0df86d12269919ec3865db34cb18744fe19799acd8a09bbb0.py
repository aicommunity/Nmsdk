"""Guard live output creation and retain the first workflow monitor failure.

A declared fresh Linux output may not exist during runtime preflight. Once observed,
its disappearance remains an error. These helpers neither start nor stop work.
"""
import datetime
import json
import math
import os
from pathlib import Path
import stat
import threading
import traceback

from .native_evidence import EvidenceError, require
from .owned_python_job import _allocated_output_bytes


class LiveOutputBudget:
    def __init__(self, root, maximum_bytes):
        self.root = Path(root)
        require(self.root.is_absolute() and '..' not in self.root.parts,
                'workflow_output_absolute_path_required')
        require(type(maximum_bytes) is int and maximum_bytes > 0,
                'workflow_output_positive_budget_required')
        self.maximum_bytes = maximum_bytes
        self.created = False
        self.last_allocated_bytes = None
        self._lock = threading.RLock()

    def measure(self):
        # A supervisor callback and a background heartbeat can share this guard.
        # Serializing the first observation prevents a creation race between them.
        with self._lock:
            return self._measure()

    def _measure(self):
        try:
            entry = self.root.lstat()
        except FileNotFoundError:
            if self.created:
                raise
            return 0
        require(stat.S_ISDIR(entry.st_mode) and not stat.S_ISLNK(entry.st_mode),
                'workflow_output_plain_directory_required')
        self.created = True
        # Missing descendants are handled by the existing live-tree allocator.
        # A root removed after lstat is deliberately still a fatal error.
        allocated = _allocated_output_bytes(self.root)
        self.last_allocated_bytes = allocated
        require(allocated <= self.maximum_bytes, 'workflow_output_budget_exhausted')
        return allocated

    def snapshot(self):
        return dict(root=str(self.root), created=self.created,
                    maximum_bytes=self.maximum_bytes,
                    last_allocated_bytes=self.last_allocated_bytes)


def check_workflow_state(failures, elapsed_seconds, maximum_seconds):
    """A monitor error and elapsed wall budget are different stop reasons."""
    if failures:
        first = failures[0]
        require(type(first) is dict and all(type(first.get(k)) is str for k in ('error', 'reason')),
                'workflow_monitor_failure_record_required')
        raise EvidenceError('workflow_monitor_failed:' + first['error'] + ':' + first['reason'])
    require(type(elapsed_seconds) in (int, float) and math.isfinite(elapsed_seconds)
            and elapsed_seconds >= 0 and type(maximum_seconds) is int and maximum_seconds > 0,
            'workflow_invalid_wall_budget')
    require(elapsed_seconds < maximum_seconds, 'workflow_whole_wall_budget_exhausted')


def monitor_failure(error, *, phase, elapsed_seconds):
    require(isinstance(error, BaseException) and type(phase) is str and phase,
            'workflow_monitor_exception_required')
    require(type(elapsed_seconds) in (int, float) and math.isfinite(elapsed_seconds)
            and elapsed_seconds >= 0, 'workflow_monitor_elapsed_required')
    return dict(kind='timelearner_workflow_monitor_failure', schema_version=1,
                UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                phase=phase, elapsed_seconds=elapsed_seconds,
                error=type(error).__name__, reason=str(error),
                traceback=''.join(traceback.format_exception(type(error), error, error.__traceback__)))


def persist_monitor_failure(path, record):
    """Persist before stopping children; a failed diagnostic write stays visible."""
    raw = (json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
    require(len(raw) <= 128 * 1024, 'workflow_monitor_diagnostic_bound')
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
