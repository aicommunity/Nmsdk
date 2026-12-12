"""User-systemd cgroup ownership surviving loss of the calling controller.

This backend owns a single local execution and all its forked descendants.
Execution/closure are separate: neither means converged training. No existing
process-runner schema or live experiment is changed by importing this module.
"""
from pathlib import Path, PurePosixPath
import errno
import json
import os
import re
import subprocess
import sys
import time
import uuid

from .native_evidence import load, require
from .native_test_environment import ARTIFACT_ENVIRONMENT
from .process_runner import verify_runtime, _start_identity, _write
from .process_limits import validate_limits
from .runtime import digest_json


_HELPER = '''import json,os,time,sys
from pathlib import Path
p=Path(sys.argv[1]);request=json.loads((p/'request.json').read_text())
ready={'pid':os.getpid(),'start_ticks':Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]}
temporary=p/'ready.pending';temporary.write_text(json.dumps(ready));temporary.rename(p/'ready.json')
while not (p/'start.ack').exists():time.sleep(.01)
env=dict(os.environ)
for key in ('LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM'):env.pop(key,None)
env.update(request['environment'])
os.execve(request['executable'],[request['executable'],*request['arguments']],env)
'''
_RESOURCE_HELPER = '''import json,os,sys,time
from pathlib import Path
p=Path(sys.argv[1]);request=json.loads((p/'request.json').read_bytes())
binding=json.loads((p/'owned-unit.json').read_bytes())
relative=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
expected=binding['control_group']
assert relative in (expected,expected+'/.control') and expected.endswith('/'+request['unit'])
assert os.environ['INVOCATION_ID']==binding['invocation_id']
group=Path('/sys/fs/cgroup')/expected.lstrip('/')
ready=dict(unit=request['unit'],invocation_id=binding['invocation_id'],collector_pid=os.getpid(),
    main_pid=binding['initial_main_pid'],main_start_ticks=binding['initial_start_ticks'])
with (p/'resource-usage-ready.json').open('x') as stream:json.dump(ready,stream)
deadline=time.monotonic()+request['maximum_wall_seconds']+10
while True:
    try:
        fields=Path('/proc',str(ready['main_pid']),'stat').read_text().rsplit(') ',1)[1].split()
        if fields[19]!=ready['main_start_ticks'] or fields[0] in ('Z','X'):break
    except (FileNotFoundError,ProcessLookupError):break
    assert time.monotonic()<deadline
    time.sleep(.02)
values={name:(group/name).read_text() if (group/name).exists() else None
        for name in ['memory.current','memory.peak','memory.events','cpu.stat','io.stat','pids.peak']}
assert values['memory.peak'] is not None and int(values['memory.peak'])>0
record=dict(kind='timelearner_closed_cgroup_resource_usage',schema_version=2,
    unit=request['unit'],invocation_id=binding['invocation_id'],control_group=expected,collector_control_group=relative,
    recorded_unix=time.time(),kernel_values=values,collector_pid=os.getpid(),
    main_pid=ready['main_pid'],main_start_ticks=ready['main_start_ticks'],
    includes_observer=True,observer_kept_cgroup_alive=True,scientific_verdict=None)
with (p/'resource-usage.json').open('x') as stream:
    json.dump(record,stream,indent=2);stream.write('\\n')
'''
_RESOURCE_LAUNCH = '''import subprocess
subprocess.Popen([sys.executable,'-B',str(p/'resource-usage-helper.py'),str(p)])
deadline=time.monotonic()+10
while not (p/'resource-usage-ready.json').exists():
    if time.monotonic()>=deadline:raise RuntimeError('resource_observer_not_ready')
    time.sleep(.01)
'''
_PROPERTIES = ('LoadState', 'ActiveState', 'SubState', 'InvocationID', 'ControlGroup', 'MainPID',
               'Result', 'ExecMainCode', 'ExecMainStatus', 'Description', 'KillMode', 'Restart',
               'MemoryMax', 'TasksMax', 'Type', 'RemainAfterExit')


def _signed(value):
    return {**value, 'sha256': digest_json(value)}


def _read(path):
    value = load(path)
    require(type(value) is dict and value.get('sha256') == digest_json({k: v for k, v in value.items() if k != 'sha256'}),
            'contained_record_changed')
    return value


def _show(unit, *, on_transient=None):
    # A missing readback is not a terminal state. Retry only this read-only
    # query, never a launch/stop or a scientific operation. Native RuntimeMax
    # remains unchanged and is enforced independently by the user manager.
    for attempt in range(1, 4):
        try:
            result = subprocess.run(['systemctl', '--user', 'show', unit, '--property='+','.join(_PROPERTIES)],
                                    capture_output=True, text=True, timeout=15)
            break
        except subprocess.TimeoutExpired as error:
            if on_transient is not None:
                on_transient(dict(unit=unit, attempt=attempt, maximum_attempts=3,
                    reason='readonly_manager_query_timeout', timeout_seconds=15,
                    scientific_verdict=None))
            if attempt == 3:
                raise
            time.sleep(.25)
    values = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
    require(values.get('LoadState') == 'not-found' or result.returncode == 0, 'contained_manager_unavailable')
    return values


def _request(directory):
    directory = Path(directory).resolve(strict=True)
    request = _read(directory/'request.json')
    require(set(request) == {'kind', 'schema_version', 'attempt_id', 'unit', 'boot_id', 'uid', 'controller',
            'executable', 'arguments', 'working_directory', 'runtime_fingerprint', 'memory_bytes', 'tasks',
            'maximum_wall_seconds', 'environment', 'sha256'} | ({'scheduling'} if request.get('schema_version')==2 else set()) and
            request.get('kind') == 'timelearner_contained_request' and type(request.get('schema_version')) is int and request['schema_version'] in (1,2) and
            request['unit'] == 'timelearner-'+str(uuid.UUID(request['attempt_id']))+'.service', 'contained_request_schema')
    require(request['boot_id'] == Path('/proc/sys/kernel/random/boot_id').read_text().strip() and
            request['uid'] == os.getuid(), 'contained_worker_epoch_changed')
    if request['schema_version']==2:
        from .contained_scheduling import validate
        validate(request['scheduling'])
    return directory, request


def _group_path(value):
    path = PurePosixPath(value)
    require(value and path.is_absolute() and '..' not in path.parts and value != '/', 'contained_cgroup_path')
    return Path('/sys/fs/cgroup')/path.relative_to('/')


def _populated(group):
    # A cgroup can disappear between opening cgroup.events and reading it.
    # Re-observe a transient ENODEV; never equate that error with an empty
    # group. Persistent errors still invalidate the observation.
    for attempt in range(3):
        try:
            fields = dict(line.split() for line in (group/'cgroup.events').read_text().splitlines())
            break
        except FileNotFoundError:
            return False
        except OSError as error:
            if error.errno != errno.ENODEV or attempt == 2:
                raise
            time.sleep(.01)
    require(fields.get('populated') in ('0', '1'), 'contained_cgroup_events_invalid')
    return fields['populated'] == '1'


def adopt(directory):
    """Bind the launch intent after a controller crash; never invent completion."""
    directory, request = _request(directory)
    if (directory/'owned-unit.json').exists():
        binding = _read(directory/'owned-unit.json')
        require(binding['request_sha256'] == request['sha256'], 'contained_binding_changed')
        return binding
    owner = request['controller']
    try:
        live = _start_identity(owner['pid']) == owner['start_ticks']
    except (FileNotFoundError, ProcessLookupError):
        live = False
    require(not live or owner['pid'] == os.getpid(), 'contained_launch_controller_still_live')
    state = _show(request['unit'])
    require(state.get('Description') == 'TimeLearner contained attempt '+request['attempt_id'] and
            re.fullmatch('[0-9a-f]{32}', state.get('InvocationID', '')) is not None, 'contained_launch_not_bound')
    group = state.get('ControlGroup', '')
    require(_group_path(group).name == request['unit'], 'contained_cgroup_identity_changed')
    ready = load(directory/'ready.json')
    require(type(ready['pid']) is int and state['MainPID'] == str(ready['pid']) and
            _start_identity(ready['pid']) == ready['start_ticks'], 'contained_helper_identity_changed')
    require(Path('/proc', str(ready['pid']), 'cgroup').read_text().strip() == '0::'+group,
            'contained_helper_group_changed')
    binding = _signed({'kind': 'timelearner_contained_binding', 'schema_version': 1,
        'request_sha256': request['sha256'], 'unit': request['unit'], 'invocation_id': state['InvocationID'],
        'control_group': group, 'initial_main_pid': ready['pid'], 'initial_start_ticks': ready['start_ticks']})
    _write(directory/'owned-unit.json', binding)
    return binding


class _ManagedLaunch:
    def __init__(self, context):
        require(type(context) is tuple and len(context) == 2, 'managed_reservation_context_invalid')
        self.registry, self.token = context
        require(self.registry.managed_units is True, 'managed_unit_ledger_v3_required')
        self.attempt = None
        self.submission_may_have_begun = False

    def register(self, directory, attempt, memory, tasks, wall):
        self.registry.register_managed_intent(self.token, directory, attempt,
            memory_bytes=memory, tasks=tasks, maximum_wall_seconds=wall)
        self.attempt = attempt

    def submit(self):
        # Set this conservatively before a durable transition whose commit
        # might succeed even if its acknowledgement is lost.
        self.submission_may_have_begun = True
        self.registry.mark_managed_submitted(self.token, self.attempt)

    def bind(self):
        self.registry.mark_managed_bound(self.token, self.attempt)

    def abort_unsubmitted(self):
        if self.attempt is not None and not self.submission_may_have_begun:
            self.registry.abort_managed_unsubmitted(self.token, self.attempt)


def start(manifest, arguments, working_directory, output, *, memory_bytes, tasks, maximum_wall_seconds,
          environment=None, managed_reservation=None, resource_usage=False, scheduling=None):
    """Optional schema3 lease context registers and binds before native exec.

    An ambiguous submitted launch stays reserved for explicit recovery. Existing
    callers and their ledgers keep the original interface and evidence schema.
    """
    require(sys.platform == 'linux', 'contained_linux_required')
    require(type(resource_usage) is bool, 'contained_resource_usage_flag')
    validate_limits(memory_bytes, tasks, maximum_wall_seconds)
    launch = _ManagedLaunch(managed_reservation) if managed_reservation is not None else None
    try:
        return _start(manifest, arguments, working_directory, output, memory_bytes=memory_bytes,
                      tasks=tasks, maximum_wall_seconds=maximum_wall_seconds,
                      environment=environment, managed_launch=launch, resource_usage=resource_usage, scheduling=scheduling)
    finally:
        if launch is not None:
            launch.abort_unsubmitted()


def _start(manifest, arguments, working_directory, output, *, memory_bytes, tasks, maximum_wall_seconds,
           environment=None, managed_launch=None, resource_usage=False, scheduling=None):
    require(sys.platform == 'linux', 'contained_linux_required')
    validate_limits(memory_bytes, tasks, maximum_wall_seconds)
    if scheduling is not None:
        from .contained_scheduling import validate
        scheduling=validate(scheduling)
        require(set(scheduling['cpu_affinity'])<=os.sched_getaffinity(0),'contained_scheduling_cpu_not_available')
    require(type(arguments) is list and all(type(a) is str and '\0' not in a for a in arguments), 'contained_arguments_invalid')
    environment = {} if environment is None else environment
    require(type(environment) is dict and all(type(k) is str and type(v) is str and '\0' not in v and
            (k == 'ASAN_OPTIONS' or k in ARTIFACT_ENVIRONMENT or
             re.fullmatch('TIMELEARNER_[A-Z0-9_]+', k)) for k, v in environment.items()),
            'contained_environment_invalid')
    executable = verify_runtime(manifest)
    cwd = Path(working_directory).resolve(strict=True);require(cwd.is_dir(), 'contained_cwd_invalid')
    output = Path(output).resolve()
    # systemd interprets percent specifiers and expands variables in its own
    # bootstrap arguments. Native arguments stay literal in request JSON.
    require(not any(c in str(path) for path in (cwd, output, sys.executable) for c in ('%', '$')),
            'contained_bootstrap_path_requires_literal_location')
    attempt = str(uuid.uuid4());unit = 'timelearner-'+attempt+'.service'
    if managed_launch is not None:
        managed_launch.register(output, attempt, memory_bytes, tasks, maximum_wall_seconds)
    output.mkdir(parents=True, exist_ok=False)
    loader = manifest['loader_environment']
    require(type(loader) is dict and set(loader) <= {'LD_LIBRARY_PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM'} and
            all(type(v) is str and '\0' not in v for v in loader.values()), 'contained_loader_environment_invalid')
    request = _signed({'kind': 'timelearner_contained_request', 'schema_version': 1 if scheduling is None else 2,
        'attempt_id': attempt, 'unit': unit, 'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        'uid': os.getuid(), 'controller': {'pid': os.getpid(), 'start_ticks': _start_identity(os.getpid())},
        'executable': str(executable), 'arguments': arguments, 'working_directory': str(cwd),
        'runtime_fingerprint': manifest['runtime_fingerprint'], 'memory_bytes': memory_bytes, 'tasks': tasks,
        'maximum_wall_seconds': maximum_wall_seconds,
        'environment': {**loader, **environment},**({} if scheduling is None else {'scheduling':scheduling})})
    _write(output/'request.json', request);_write(output/'runtime.json', manifest)
    launcher = _HELPER
    if resource_usage:
        (output/'resource-usage-helper.py').write_text(_RESOURCE_HELPER, encoding='utf-8')
        launcher = launcher.replace('os.execve(', _RESOURCE_LAUNCH+'os.execve(')
    (output/'launcher.py').write_text(launcher, encoding='utf-8')
    from .contained_scheduling import properties
    command = ['systemd-run', '--user', '--quiet', '--unit='+unit,
        *(() if scheduling is None else properties(scheduling)),
        '--property=Description=TimeLearner contained attempt '+attempt, '--property=Type=exec',
        '--property=RemainAfterExit=yes', '--property=KillMode=control-group', '--property=Restart=no',
        '--property=TimeoutStopSec=1s', '--property=MemorySwapMax=0', '--property=MemoryMax='+str(memory_bytes),
        '--property=TasksMax='+str(tasks), '--property=RuntimeMaxSec='+str(maximum_wall_seconds)+'s',
        '--property=UnsetEnvironment=LD_PRELOAD LD_AUDIT PYTHONPATH PYTHONHOME',
        '--property=WorkingDirectory='+str(cwd), '--property=StandardOutput=file:'+str(output/'stdout.log'),
        '--property=StandardError=file:'+str(output/'stderr.log'), sys.executable, str(output/'launcher.py'), str(output)]
    if managed_launch is not None:
        managed_launch.submit()
    launched = subprocess.run(command, capture_output=True, text=True, timeout=15)
    _write(output/'launch-result.json', {'returncode': launched.returncode, 'stdout': launched.stdout, 'stderr': launched.stderr})
    require(launched.returncode == 0, 'contained_launch_failed_recovery_required')
    deadline = time.monotonic()+10
    while not (output/'ready.json').exists() and time.monotonic() < deadline:
        time.sleep(.01)
    binding = adopt(output)
    state = inspect(output)
    require(state['memory_max'] == memory_bytes and state['tasks_max'] == tasks, 'contained_limits_not_applied')
    group = _group_path(binding['control_group'])
    require((group/'memory.max').read_text().strip() == str(memory_bytes) and
            (group/'pids.max').read_text().strip() == str(tasks) and
            (group/'memory.swap.max').read_text().strip() == '0', 'contained_kernel_limits_not_applied')
    _write(output/'limits-readback.json', {'unit': unit, 'invocation_id': binding['invocation_id'],
        'control_group': binding['control_group'], 'memory.max': (group/'memory.max').read_text().strip(),
        'memory.swap.max': (group/'memory.swap.max').read_text().strip(),
        'pids.max': (group/'pids.max').read_text().strip(), 'cgroup.events': (group/'cgroup.events').read_text(),
        'initial_members': [int(p) for p in (group/'cgroup.procs').read_text().split()], 'systemd': state['state']})
    verify_runtime(manifest)
    if scheduling is not None:
        from .contained_scheduling import capture
        _write(output/'scheduling-readback.json',capture(scheduling,binding,group))
    if managed_launch is not None:
        managed_launch.bind()
    (output/'start.ack').write_text('binding committed\n')
    return binding


def inspect(directory, *, on_manager_transient=None):
    directory, request = _request(directory)
    binding = adopt(directory)
    require(binding.get('kind') == 'timelearner_contained_binding' and type(binding.get('schema_version')) is int and
            binding['schema_version'] == 1 and binding['unit'] == request['unit'] and
            _group_path(binding['control_group']).name == request['unit'] and
            re.fullmatch('[0-9a-f]{32}', binding['invocation_id']) is not None, 'contained_binding_changed')
    group = _group_path(binding['control_group']);state = _show(binding['unit'], on_transient=on_manager_transient)
    if state.get('LoadState') == 'not-found':
        require(not group.exists(), 'contained_manager_lost_populated_group')
        return {'execution': 'unknown', 'all_processes_closed': True, 'reason': 'bound_unit_and_group_absent',
                'scientific_verdict': None, 'binding': binding, 'state': state}
    invocation = state.get('InvocationID', '')
    require(invocation in ('', binding['invocation_id']), 'contained_invocation_changed')
    active = state.get('ActiveState')
    if invocation:
        require(state.get('ControlGroup', '') in ('', binding['control_group']) and
                state.get('KillMode') == 'control-group' and state.get('Restart') == 'no', 'contained_policy_changed')
    populated = _populated(group)
    closed = not populated and active in ('inactive', 'failed') or (
        not populated and active == 'active' and state.get('SubState') == 'exited')
    execution = 'running' if populated else 'unknown'
    # Closed membership alone never manufactures a successful native result.
    return {'execution': execution, 'all_processes_closed': closed, 'reason': 'kernel_cgroup_observed',
        'binding': binding, 'state': state, 'memory_max': int(state['MemoryMax']), 'tasks_max': int(state['TasksMax']),
        'scientific_verdict': None}


def stop(directory):
    """Stop this recorded invocation only, then prove its whole group is empty."""
    directory, request = _request(directory);before = inspect(directory)
    if before['all_processes_closed'] and (before['state'].get('LoadState') == 'not-found' or
                                         not before['state'].get('InvocationID')):
        return before
    require(before['state'].get('InvocationID') == before['binding']['invocation_id'], 'contained_invocation_changed')
    result = subprocess.run(['systemctl', '--user', 'stop', request['unit']], capture_output=True, text=True, timeout=15)
    require(result.returncode == 0, 'contained_stop_failed')
    after = inspect(directory);require(after['all_processes_closed'], 'contained_processes_still_present')
    return after


def resource_usage(directory):
    """Verify the opt-in collector and its exact owned invocation after stop.

    The cgroup peak includes the small observer, so it is conservative
    for Native memory. Missing kernel counters cannot become a zero peak.
    """
    directory, request = _request(directory); binding = adopt(directory)
    require(inspect(directory)['all_processes_closed'], 'contained_resource_group_still_live')
    require((directory/'resource-usage-helper.py').read_text(encoding='utf-8') == _RESOURCE_HELPER,
            'contained_resource_helper_changed')
    value = load(directory/'resource-usage.json')
    ready = load(directory/'resource-usage-ready.json')
    require(value['kind'] == 'timelearner_closed_cgroup_resource_usage' and value['schema_version'] == 2 and
            value['unit'] == request['unit'] == binding['unit'] and value['invocation_id'] == binding['invocation_id'] and
            value['control_group'] == binding['control_group'] and value['includes_observer'] is True and
            value['observer_kept_cgroup_alive'] is True and value['collector_pid'] == ready['collector_pid'] and
            value['main_pid'] == ready['main_pid'] == binding['initial_main_pid'] and
            value['main_start_ticks'] == ready['main_start_ticks'] == binding['initial_start_ticks'] and
            int(value['kernel_values']['memory.peak']) > 0 and value['scientific_verdict'] is None,
            'contained_resource_usage_binding_changed')
    return value
