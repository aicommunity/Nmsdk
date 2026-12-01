"""Own one Python worker and its descendants through an exact Windows Job.

This is process containment, not scientific admission. A future coordinator
must hold the host reservation, reserve aggregate resources, freeze runtimes,
and retain unresolved reservations. Native children still use native_gate.
"""
from __future__ import annotations

import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

from Scripts.StructTrain.TimeLearner.windows_process import _Windows,drain_after_main_exit,exited_process_times
from Scripts.StructTrain.TimeLearner.runtime import file_record


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n'); stream.flush(); os.fsync(stream.fileno())


class OwnedWorker:
    """The object retains kernel handles; PID alone is never used for cleanup."""
    def __init__(self, *, python, entry, arguments, output, memory_bytes,
                 maximum_processes, maximum_wall_seconds, job_name=None, before_resume=None):
        need(os.name == 'nt', 'owned_worker_windows_required')
        need(type(memory_bytes) is int and 64*1024**2 <= memory_bytes <= 64*1024**3,
             'owned_worker_memory_limit')
        need(type(maximum_processes) is int and 1 <= maximum_processes <= 64,
             'owned_worker_process_limit')
        need(type(maximum_wall_seconds) in (int,float) and
             0 < maximum_wall_seconds <= 7*86400, 'owned_worker_wall_limit')
        need(type(arguments) is list and all(type(v) is str and '\0' not in v for v in arguments),
             'owned_worker_arguments')
        need(before_resume is None or callable(before_resume), 'owned_worker_registration_callback')
        if job_name is not None:
            need(type(job_name) is str and job_name.startswith('Local\\AxoneWorker-') and
                 str(uuid.UUID(job_name[len('Local\\AxoneWorker-'):])) == job_name[len('Local\\AxoneWorker-'):],
                 'owned_worker_job_name')
        self.python = Path(python).resolve(strict=True); self.entry = Path(entry).resolve(strict=True)
        need(self.python.is_file() and self.entry.is_file() and self.entry.suffix == '.py', 'owned_worker_entry')
        self.output = Path(output).resolve()
        need(not self.output.exists() and not self.python.is_relative_to(self.output) and
             not self.entry.is_relative_to(self.output), 'owned_worker_fresh_output')
        self.api = _Windows(); self.process = self.api.Process(); self.job = None
        self.assigned = False; self.resumed = False; self.finished = False; self.identity = None
        self.memory_bytes = memory_bytes; self.maximum_processes = maximum_processes
        self.maximum_wall_seconds = maximum_wall_seconds
        self.name = job_name or 'Local\\AxoneWorker-'+str(uuid.uuid4()); self.start_time = time.monotonic()
        self.before_resume = before_resume
        self.inputs = {'python': file_record(self.python), 'entry': file_record(self.entry)}
        self.output.mkdir(parents=True, exist_ok=False)
        self.result = {'kind': 'axone_windows_owned_worker_result', 'schema_version': 1,
            'ownership_scope': 'bound_windows_worker_job', 'job_name': self.name,
            'all_processes_closed': False, 'execution': 'not_started', 'validity': 'incomplete',
            'returncode': None, 'child_resumed': False, 'scientific_verdict': None,
            'loaded_native_files_captured_by_this_wrapper': False}
        try:
            write(self.output/'request.json', {'python': self.inputs['python'], 'entry': self.inputs['entry'],
                'arguments': arguments, 'working_directory': str(self.output), 'job_name': self.name,
                'memory_bytes': memory_bytes, 'maximum_processes': maximum_processes,
                'maximum_wall_seconds': maximum_wall_seconds, 'parent_pid': os.getpid()})
            self.job = self.api.create_job(None, self.name); self.api.check(self.job)
            limits = self.api.Limits(); limits.basic.flags = 0x2000|0x200|0x8
            limits.basic.processes = maximum_processes; limits.job_memory = memory_bytes
            self.api.check(self.api.set_job(self.job, 9, C.byref(limits), C.sizeof(limits)))
            actual = self.api.limits(self.job)
            need(actual['flags'] == limits.basic.flags and actual['memory_bytes'] == memory_bytes and
                 actual['maximum_processes'] == maximum_processes, 'owned_worker_limits_not_applied')
            write(self.output/'limits-before-exec.json', actual)
            self._spawn(arguments)
        except BaseException as error:
            self.result.update(reason=str(error), validity='invalid_or_incomplete')
            self._finish('start_failed')
            raise

    def _spawn(self, arguments):
        import msvcrt
        streams = []
        try:
            streams = [open(os.devnull, 'rb'), (self.output/'stdout.log').open('xb'),
                       (self.output/'stderr.log').open('xb')]
            startup = self.api.Startup(); startup.cb = C.sizeof(startup); startup.flags = 0x100
            for name, stream in zip(('stdin','stdout','stderr'), streams):
                handle = msvcrt.get_osfhandle(stream.fileno())
                os.set_handle_inheritable(handle, True); setattr(startup, name, handle)
            command = C.create_unicode_buffer(subprocess.list2cmdline(
                [str(self.python), '-I', '-S', '-B', str(self.entry), *arguments]))
            self.api.check(self.api.create_process(str(self.python), command, None, None, True,
                0x4|0x08000000, None, str(self.output), C.byref(startup), C.byref(self.process)))
            self.api.check(self.api.assign(self.job, self.process.process)); self.assigned = True
            belongs = self.api.W.BOOL()
            self.api.check(self.api.in_job(self.process.process, self.job, C.byref(belongs)))
            need(bool(belongs.value), 'owned_worker_not_in_job')
            self.identity = self.api.identity(self.process.process)
            need(os.path.samefile(self.identity['executable'], self.python), 'owned_worker_image_mismatch')
            write(self.output/'owned-process.json', {**self.identity, 'pid': int(self.process.pid),
                'job_name': self.name, 'suspended_until_limits_applied': True})
            if self.before_resume is not None:
                self.before_resume({**self.identity, 'pid': int(self.process.pid), 'job_name': self.name})
            need(self.api.resume(self.process.thread) != 0xffffffff, 'owned_worker_resume_failed')
            self.resumed = True; self.api.close(self.process.thread); self.process.thread = None
        finally:
            for stream in streams:
                os.set_handle_inheritable(msvcrt.get_osfhandle(stream.fileno()), False)
                stream.close()

    def _finish(self, reason=None):
        if self.finished:
            return self.result
        api = self.api; closed = False
        try:
            if self.process.process:
                if api.running(self.process.process):
                    if self.assigned: api.check(api.terminate_job(self.job, 1460))
                    else: api.check(api.terminate_process(self.process.process, 1460))
                need(api.wait(self.process.process, 10000) == 0, 'owned_worker_main_not_closed')
                code = api.W.DWORD(); api.check(api.exit_code(self.process.process, C.byref(code)))
                self.result['returncode'] = int(code.value)
                self.result['process_times'] = exited_process_times(api,self.process.process)
                if self.identity is not None:
                    need(self.result['process_times']['creation_filetime']==self.identity['creation_filetime'],
                         'owned_worker_exit_identity_changed')
            if self.job and self.process.process:
                drained = drain_after_main_exit(api,self.job,self.process.process,int(self.process.pid))
                self.result.update(drained)
                if drained['descendants_terminated']: reason = reason or 'descendants_remaining'
            closed = not self.job or not api.pids(self.job)
            need(closed, 'owned_worker_job_closure_unknown')
            if self.job: write(self.output/'limits-after.json', api.limits(self.job))
            need(file_record(self.python) == self.inputs['python'] and file_record(self.entry) == self.inputs['entry'],
                 'owned_worker_input_file_changed')
            self.result['execution'] = reason or ('completed' if self.result['returncode'] == 0 else 'process_error')
            if self.result['validity'] == 'incomplete':
                self.result.update(validity='valid', reason=reason or 'main_exited',
                                   execution=self.result['execution'])
        except BaseException as error:
            self.result.update(validity='invalid_or_incomplete', reason=str(error), execution=reason or 'process_error')
        finally:
            if self.process.thread: api.close(self.process.thread); self.process.thread = None
            if self.process.process: api.close(self.process.process); self.process.process = None
            if self.job: api.close(self.job); self.job = None
            self.finished = True
            self.result.update(all_processes_closed=closed, child_resumed=self.resumed,
                               wall_seconds=time.monotonic()-self.start_time)
            write(self.output/'result.json', self.result)
        return self.result

    def poll(self):
        if self.finished:
            return self.result
        try:
            if self.process.process and self.api.running(self.process.process):
                try:
                    observed = self.api.identity(self.process.process)
                except OSError:
                    # The exact retained handle can become signalled between
                    # the liveness and image queries. An exited process may
                    # reject its image query; this is not PID reuse.
                    if self.api.wait(self.process.process,1000) == 0: return self._finish()
                    raise
                need(observed == self.identity, 'owned_worker_identity_changed')
                if time.monotonic()-self.start_time < self.maximum_wall_seconds:
                    return None
                return self._finish('timeout')
            return self._finish()
        except BaseException as error:
            self.result.update(validity='invalid_or_incomplete', reason=str(error))
            return self._finish('identity_or_observation_failure')

    def wait(self):
        while True:
            result = self.poll()
            if result is not None:
                return result
            time.sleep(.025)

    def cancel(self):
        return self._finish('cancelled')

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if not self.finished:
            self.cancel()
