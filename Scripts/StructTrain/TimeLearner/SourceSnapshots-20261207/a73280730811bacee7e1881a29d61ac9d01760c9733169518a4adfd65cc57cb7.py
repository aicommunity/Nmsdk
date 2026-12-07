"""Read-only closed-job collector; inputs are explicit, not inferred attempt names."""
from pathlib import Path
import ast, hashlib, io, json, os, re, shutil, subprocess, sys, datetime

source, directory, expected_binding_sha = map(str, sys.argv[1:])
source = Path(source);directory = Path(directory);base = directory.parent.parent
sys.dont_write_bytecode = True;sys.path.insert(0, str(source))
os.environ['GIT_NO_LAZY_FETCH'] = '1';os.environ['GIT_OPTIONAL_LOCKS'] = '0'
from Scripts.StructTrain.TimeLearner.collector_provenance import _frozen, _json, capture_owned_supervisor, describe_collection
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import digest_json

sha = lambda b: hashlib.sha256(b).hexdigest()
load = lambda p: _json(_frozen(p, 64*1024**2)[0])
def git(repository, *arguments, data=None):
    return subprocess.check_output(['git', '-C', str(repository), *arguments], input=data)
request = load(directory/'request.json');job = request['job_id'];root = request['tool_commit']
assert directory == base/'readbacks'/job and git(source, 'rev-parse', 'HEAD').decode().strip() == root
container = directory/'process/contained';registry = Reservations.open_existing(base/'resource-reservations.sqlite3')
def closed():
    value = inspect(container);binding = value['binding']
    assert binding['sha256'] == expected_binding_sha and value['all_processes_closed']
    assert value['state']['MainPID'] == '0' and not value['state']['ControlGroup']
    assert not Path('/sys/fs/cgroup'+binding['control_group']).exists()
    leases = [r for r in registry.inspect()['leases'] if r['job_id'] == job]
    assert all(r['state'] == 'released' for r in leases)
    return {'kernel': value, 'leases': leases}
fresh = closed();binding = fresh['kernel']['binding']
starts = [json.loads(line[8:]) for line in (directory/'supervisor.log').read_text().splitlines() if line.startswith('STARTED ')]
assert starts == [binding]
unit_request = load(container/'request.json')
for row in [unit_request, binding]: assert row['sha256'] == digest_json({k:v for k,v in row.items() if k != 'sha256'})
assert binding['request_sha256'] == unit_request['sha256']
terminal = load(directory/'worker/terminal.json');operation = request['operation']
stage = base/('publication-'+job)/'observer-a1';stage.mkdir(parents=True, exist_ok=False)
def write(name, value):
    path = stage/name;path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n');return path
def inventory(folder):
    result = {}
    for path in sorted(folder.rglob('*')):
        if path.is_dir() and not path.is_symlink(): continue
        raw, record = _frozen(path, 64*1024**2)
        result[path.relative_to(folder).as_posix()] = {'bytes':len(raw), 'sha256':record['sha256']}
    return result
before = inventory(directory)
tool_snapshot = _source_snapshot(source, root)
write('tool-source-postclosure.json', tool_snapshot)
source_comparisons = {}
for path in ['worker/tool-source-before.json', 'worker/tool-source-after.json']:
    if (directory/path).exists():
        assert load(directory/path) == tool_snapshot;source_comparisons[path] = True
expected_count = executed_count = 0;validation = None;observed = []
if operation['kind'] == 'python-validation':
    suite_raw, suite_record = _frozen(Path(operation['suite']['path']), 16*1024**2)
    assert suite_record['sha256'] == operation['suite']['sha256'];suite = _json(suite_raw)
    (stage/'declared-suite-raw.json').write_bytes(suite_raw)
    write('declared-suite.json', suite);expected_count = len(suite['expected_test_ids'])
    tested = operation['source'];tested_snapshot = _source_snapshot(tested['path'], tested['commit'])
    write('validation-source-postclosure.json', tested_snapshot)
    for path in ['worker/validation-source-before.json', 'worker/validation-source-after.json']:
        if (directory/path).exists(): assert load(directory/path) == tested_snapshot;source_comparisons[path] = True
    if (directory/'worker/validation/result.json').exists():
        validation = load(directory/'worker/validation/result.json');executed_count = validation['executed_tests']
        assert validation['expected_test_ids'] == suite['expected_test_ids']
        log = (directory/'worker/validation/unittest.log').read_bytes()
        for line in log.decode().splitlines():
            match = re.fullmatch(r'([^ ()]+) \((Scripts\.StructTrain\.TimeLearner\.tests\.[^ ()]+)\) \.\.\. (ok|FAIL|ERROR|skipped.*)', line)
            if match:
                method, description, status = match.groups()
                candidates = [value for value in [description, description+'.'+method]
                              if value in suite['expected_test_ids'] and value.rsplit('.',1)[1] == method]
                assert len(candidates) == 1  # Python3.10 class-only / 3.12 full-ID descriptions.
                observed.append({'id':candidates[0],'status':status})
        assert len(observed) == executed_count and len({r['id'] for r in observed}) == len(observed)
        assert {r['id'] for r in observed} == set(validation['expected_test_ids'])
        write('observed-log-tests.json', {'log_sha256':sha(log), 'events':observed, 'derived_from_actual_log':True,
              'dialect':'unittest-verbose-method-and-class-or-full-id; unique declared ID binding'})
        import xml.etree.ElementTree as ET
        junit = ET.Element('testsuite', name=job, tests=str(executed_count),
                           failures=str(len(validation['failures'])), errors=str(len(validation['errors'])),
                           skipped=str(len(validation['skipped'])))
        for row in observed:
            cls, name = row['id'].rsplit('.', 1);case = ET.SubElement(junit, 'testcase', classname=cls, name=name)
            if row['status'] != 'ok': ET.SubElement(case, 'error', message=row['status'])
        (stage/'derived-junit.xml').write_bytes(ET.tostring(junit, encoding='utf-8'))
    for name, path in operation['fixtures'].items():
        fixture = Path(path);commit = git(fixture,'rev-parse','HEAD').decode().strip()
        assert not git(fixture,'status','--porcelain','--untracked-files=all').strip()
        if (fixture/'FixtureSource.json').exists():
            raw, _ = _frozen(fixture/'FixtureSource.json', 1024**2)
            assert git(fixture,'show',commit+':FixtureSource.json') == raw
            write(name+'-Git-origin.json', {'projection_commit':commit, 'provenance':_json(raw)})
    if terminal['operation_passed']:
        assert validation and validation['assertion_status'] == 'passed' and executed_count == expected_count
        assert not validation['failures'] and not validation['errors'] and not validation['skipped']
        assert all(row['status'] == 'ok' for row in observed)
        assert len(source_comparisons) == 4
else:
    assert operation['kind'] == 'duplicate-static-archives'
    plan, review = load(Path(operation['plan']['path'])), load(Path(operation['review']['path']))
    for name in ['plan','review']:
        raw, record = _frozen(Path(operation[name]['path']), 16*1024**2)
        assert record['sha256'] == operation[name]['sha256']
        (stage/('bound-'+name+'-raw.json')).write_bytes(raw)
    write('bound-plan.json',plan);write('bound-review.json',review)
    if terminal['operation_passed']:
        receipt = load(directory/'worker/receipt.json');assert receipt['files_removed'] == len(plan['rows'])
        events = [json.loads(line) for line in (directory/'worker/unlink-journal.jsonl').read_text().splitlines()]
        assert len(events) == 2+2*len(plan['rows']) and events[0]['event'] == 'validated_plan' and events[-1] == receipt
        for row, intent, done in zip(plan['rows'],events[1:-1:2],events[2:-1:2]):
            assert intent == {'event':'unlink_intent',**row} and done == {'event':'unlinked',**row}

capture = capture_owned_supervisor(container, supervisor_log=directory/'supervisor.log', worker_stdout=container/'stdout.log')
assert capture.descriptor['binding'] == binding
descriptor = describe_collection(capture, collector_tool_root=source, compilation_state='not_started',
    planned_source={'tool_root':root, 'operation':operation}, actual_sdk_source=None, compiled_runtime=None)
write('collection-provenance.json',descriptor)
staged = capture.materialize(stage, stage/'bound-inputs')
guard = load(directory/'monitor-final.json')
facts = {'kind':'closed_owned_python_job_observation','schema_version':1,'job_id':job,'tool_root':root,
         'operation':operation['kind'],'operation_passed':terminal['operation_passed'], 'original_terminal':terminal,
         'original_controller_result':load(directory/'controller-result.json'), 'expected_tests':expected_count,
         'executed_tests':executed_count,'validation_result':validation,'kernel_and_reservation':fresh,
         'source_capture_phase':'postclosure','source_pre_after_comparisons_available':source_comparisons,
         'tool_materialized_Scripts_files_Git_verified':len(tool_snapshot['files']), 'guard':guard,
         'original_failure':load(directory/'worker/exception.json') if (directory/'worker/exception.json').exists() else None,
         'SDK_or_CPP_or_models_run':False,'scientific_verdict':None,
         'collector_descriptor_is_not_kernel_or_test_success_authority':True,
         'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
write('verification.json', facts);(stage/'publisher-source.py').write_bytes(Path(__file__).read_bytes())
files = {job+'/job/'+name: directory/name for name in before}
for path in stage.rglob('*'):
    if path.is_file(): files[job+'/observer/'+path.relative_to(stage).as_posix()] = path
for name,path in staged.items(): files[job+'/'+name] = path
assert before == inventory(directory)
expanded = sum(p.stat().st_size for p in files.values());free = shutil.disk_usage(base).free
assert free >= 512*1024**2+3*(expanded+2048*len(files))+64*1024**2
bundle = create_native_bundle(files, stage/'packed', dictionary_bytes=32*1024**2)
assert before == inventory(directory)
publication = write('publication-verification.json', {'facts':facts,'original_job_unchanged':True,
    'fresh_after_bundle':closed(),'archive_members':len(files),'expanded_bytes':expanded,'free_bytes':free})
repository = base/('evidence-'+job);assert not repository.exists()
subprocess.run(['git','init','--quiet',str(repository)],check=True)
for pack in (source/'.git/objects/pack').glob('*.pack'):
    with pack.open('rb') as stream:
        subprocess.run(['git','-C',str(repository),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True)
(repository/'.git/shallow').write_text(root+'\n')
def rg(*args,data=None):return git(repository,*args,data=data).decode().strip()
prefix = 'Reports/StructTrain/TimeLearner/'+job
payloads = {prefix+'/'+name:(stage/name).read_bytes() for name in ['verification.json','publication-verification.json']}
payloads.update({prefix+'/'+name:(stage/'packed'/name).read_bytes() for name in ['primary.tar.xz','bundle.json']})
def tree(previous, changes):
    entries = {}
    if previous:
        for raw in git(repository,'ls-tree','-z',previous).split(b'\0'):
            if raw:
                header,name = raw.split(b'\t',1);mode,kind,oid = header.decode().split();entries[name.decode()] = (mode,kind,oid)
    groups = {}
    for name,value in changes.items():
        first,separator,rest = name.partition('/')
        if separator:groups.setdefault(first,{})[rest] = value
        else:entries[first] = ('100644','blob',rg('hash-object','-w','--stdin',data=value))
    for name,children in groups.items():
        old = entries.get(name);entries[name] = ('040000','tree',tree(old[2] if old else None,children))
    return rg('mktree','-z','--missing',data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0' for name,(mode,kind,oid) in sorted(entries.items())))
commit = rg('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',
            tree(rg('rev-parse',root+'^{tree}'),payloads),'-p',root,
            data=('Publish closed typed Python job '+job+' without reclassifying its original result\n').encode())
rg('update-ref','refs/heads/evidence',commit);pack = stage/'evidence.pack'
with pack.open('xb') as stream:
    subprocess.run(['git','-C',str(repository),'pack-objects','--stdout','--revs'],input=(commit+'\n^'+root+'\n').encode(),stdout=stream,check=True)
result = {'evidence_commit':commit,'parent':root,'prefix':prefix,'archive_members':len(files),
          'archive_bytes':bundle['archive_bytes'],'archive_sha256':bundle['archive_sha256'],
          'pack_path':str(pack),'pack':{'bytes':pack.stat().st_size,'sha256':sha(pack.read_bytes())},
          'original_operation_passed':terminal['operation_passed'],'expected_tests':expected_count,'executed_tests':executed_count}
write('publication-result.json', result);print(json.dumps(result),flush=True)
