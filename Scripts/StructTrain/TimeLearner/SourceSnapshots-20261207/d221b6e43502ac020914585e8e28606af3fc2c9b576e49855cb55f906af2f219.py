from pathlib import Path
import sys, json, subprocess, hashlib, tarfile, io, ctypes as C
from ctypes import wintypes as W
sys.dont_write_bytecode = True
base = Path('C:/Projects/TimeLearnerWorker')
source = base/'source-fixture-identity-root-win-a1'
compiled_source = base/'source-fixture-identity-windows-a2'
parent = '818dd80aa9c0a311ab3fae314449600f7edbc29f'
out = base/'jobs/windows-domain-fixture-noop-a4'
sys.path.insert(0, str(compiled_source))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure

def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def git(p, *a): return subprocess.check_output(['git', '-C', str(p), *map(str, a)], creationflags=0x08000000)
def sha(data): return hashlib.sha256(data).hexdigest()
assert git(source, 'rev-parse', 'HEAD').decode().strip() == parent
terminal = load(out/'terminal.json'); process = load(out/'build-result.json')
assert terminal['passed'] is False and terminal['build_execution_accepted'] is False
assert terminal['native_tests_started'] == 0 and terminal['compile_or_link_observed'] is False
assert all(terminal['runtime_inventories_unchanged'].values()) and terminal['no_op_established'] is False
assert process['returncode'] is None and process['execution'] == 'process_error'
assert process['reason'] == 'insufficient_windows_available_memory' and process['child_resumed'] is False
closure = source_closure(compiled_source)
assert closure == load(out/'source-before.json') == load(out/'source-after.json')
assert closure['root'] == {'head': parent, 'status': ''}
for name, record in closure.items():
    assert record['status'] == ''
    if name != 'root': assert record['head'] == record['recorded_gitlink']
identities = load(out/'owned-process-identities.json')
by_pid = {r['pid']: r for r in identities['identities']}
assert identities['identities'] == []
profile = load(out/'build-environment-profile.json')
assert profile['environment_delta']['VSCMD_SKIP_SENDTELEMETRY']['owned_cmd_value'] == '1'
assert profile['installed_vsdevcmd']['sha256'] == 'a7815e85d636828e5cf70fe4235b11fcb41750896a4d2d60756b43bacaf4f0b2'
api = _Windows(); kernel = C.WinDLL('kernel32', use_last_error=True)
op = kernel.OpenJobObjectW; op.argtypes = (W.DWORD, W.BOOL, W.LPCWSTR); op.restype = W.HANDLE
C.set_last_error(0); handle = op(4, False, process['job_name'])
if handle:
    try: assert api.pids(handle) == []
    finally: api.close(handle)
    state = 'empty'
else:
    assert C.get_last_error() == 2
    state = 'absent'
files = {}
for f in out.rglob('*'):
    if f.is_file(): files['attempt-a4/'+f.relative_to(out).as_posix()] = f.read_bytes()
for f in base.glob('windows-domain-fixture-noop-a4*'):
    if f.is_file(): files['launch/'+(f.name+'.txt' if f.suffix in ('.py', '.cmd') else f.name)] = f.read_bytes()
for name in ('CMakeCache.txt', 'build.ninja', '.ninja_log', '.ninja_deps', 'CMakeFiles/rules.ninja', 'CMakeFiles/VerifyGlobs.cmake'):
    f = base/'build-fixture-identity-windows-a2'/name
    files['closed-build/'+name] = f.read_bytes()
runtime = base/'runtime-fixture-identity-windows-a2'
runtime_inventory = {p.relative_to(runtime).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())}
                     for p in runtime.rglob('*') if p.is_file()}
assert runtime_inventory == load(out/'runtime-fixture-identity-windows-a2-before.json') == load(out/'runtime-fixture-identity-windows-a2-after.json')
verification = {'kind': 'windows_existing_build_memory_preflight_refusal', 'root': parent,
    'terminal': terminal, 'process': process, 'kernel_job_state': state,
    'source_closure_unchanged': True, 'runtime_inventory_unchanged': True,
    'remaining_descendant_identities': [], 'build_child_started': False,
    'environment_profile_declared': profile, 'environment_profile_execution_verified': False,
    'historical_a2_pid9556_identity': 'unknown_not_retroactively_inferred',
    'native_tests_started': 0, 'numerical_tests_executed_locally': False,
    'scientific_worker_admitted': False, 'prior_failed_attempts_reclassified': False, 'whole_plan_complete': False}
memory = api.Memory(); memory.length = C.sizeof(memory); api.check(api.memory_status(C.byref(memory)))
verification['memory_snapshot_at_publication'] = {'total_physical_bytes': int(memory.total_physical), 'available_physical_bytes': int(memory.available_physical), 'available_page_bytes': int(memory.available_page)}
verification['a3_limits_after'] = load(base/'jobs/windows-domain-fixture-noop-a3/build-process/limits-after.json')
files['publication-verification.json'] = (json.dumps(verification, indent=2)+'\n').encode()
files['publisher-source.txt'] = Path(__file__).read_bytes()
buffer = io.BytesIO()
with tarfile.open(fileobj=buffer, mode='w:xz', preset=3) as archive:
    for name, data in sorted(files.items()):
        info = tarfile.TarInfo(name); info.size = len(data); archive.addfile(info, io.BytesIO(data))
raw = buffer.getvalue()
bundle = {'kind': 'compact_windows_existing_build_memory_preflight_refusal_evidence',
    'attempt': 'windows-domain-fixture-noop-a4', 'root': parent,
    'archive_bytes': len(raw), 'archive_sha256': sha(raw),
    'members': {n: {'bytes': len(v), 'sha256': sha(v)} for n, v in files.items()}}
prefix = 'Reports/StructTrain/TimeLearner/s02-windows-domain-fixture-noop-memory-refused-a4'
payloads = {prefix+'/primary.tar.xz': raw, prefix+'/bundle.json': (json.dumps(bundle, indent=2)+'\n').encode(),
            prefix+'/publication-verification.json': files['publication-verification.json']}
repo = base/'evidence/windows-domain-fixture-noop-memory-refused-a4'
assert not repo.exists()
git(base, 'init', '--quiet', repo)
for p in (source/'.git/objects/pack').glob('*.pack'):
    with p.open('rb') as stream:
        subprocess.run(['git', '-C', str(repo), 'index-pack', '--stdin', '--promisor'],
                       stdin=stream, stdout=subprocess.PIPE, check=True, creationflags=0x08000000)
(repo/'.git/shallow').write_text(parent+'\n')

def command(*a, data=None):
    return subprocess.check_output(['git', '-C', str(repo), *a], input=data, creationflags=0x08000000).decode().strip()

def tree(previous, changes):
    entries = {}
    if previous:
        for entry in git(repo, 'ls-tree', '-z', previous).split(b'\0'):
            if entry:
                header, name = entry.split(b'\t', 1); mode, kind, oid = header.decode().split()
                entries[name.decode()] = (mode, kind, oid)
    groups = {}
    for name, value in changes.items():
        first, sep, last = name.partition('/')
        if sep: groups.setdefault(first, {})[last] = value
        else: entries[first] = ('100644', 'blob', command('hash-object', '-w', '--stdin', data=value))
    for name, sub in groups.items():
        old = entries.get(name)
        entries[name] = ('040000', 'tree', tree(old[2] if old else None, sub))
    return command('mktree', '-z', '--missing', data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0'
                   for name, (mode, kind, oid) in sorted(entries.items())))

commit = command('-c', 'user.name=Codex', '-c', 'user.email=codex@openai.com', 'commit-tree',
    tree(command('rev-parse', parent+'^{tree}'), payloads), '-p', parent,
    data=b'Preserve Windows environment-profile attempt refused before execution for available memory\n')
command('update-ref', 'refs/heads/evidence', commit)
print(json.dumps({'commit': commit, 'parent': parent, 'repository': str(repo), 'members': len(files),
                  'archive_bytes': len(raw), 'archive_sha256': bundle['archive_sha256'], 'prefix': prefix}))
