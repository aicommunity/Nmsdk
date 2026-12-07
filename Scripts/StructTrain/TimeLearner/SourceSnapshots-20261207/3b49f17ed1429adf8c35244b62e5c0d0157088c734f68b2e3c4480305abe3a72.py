from pathlib import Path
import gzip, hashlib, json, os, subprocess, sys, tarfile
b=Path('/home/user/timelearner-refactor');s=b/'source-recorded-terminal-source-a1';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
name='s07-terminal-console-remaining12-elder-a1';job=b/'readbacks'/name;repo=b/'requests/terminal-console-remaining12-a1'
outer=inspect(job/'process/contained')
if not outer['all_processes_closed']:
    print(json.dumps(dict(published=False,reason='original_Console12_still_running',scientific_verdict=None)));raise SystemExit(0)
result=json.loads((job/'worker/validation/result.json').read_bytes());terminal=json.loads((job/'worker/terminal.json').read_bytes())
assert terminal['operation_passed'] and result['executed_tests']==2 and result['assertion_status']=='passed' and not result['errors'] and not result['failures'] and not result['skipped']
groups={str(p.parent.relative_to(job)):inspect(p.parent) for p in job.rglob('contained/request.json')};assert all(row['all_processes_closed'] for row in groups.values())
registry=Reservations.open_existing(b/'resource-reservations.sqlite3').inspect();assert all(row['state']=='released' for row in registry['leases'] if row['job_id']==name)
controls=next(repo.glob('Docs/StructTrain/TimeLearner/ValidationPlans/*/console'))
selected=json.loads((controls/'declaration.json').read_bytes())['selected_cases'];assert len(selected)==12
cases={p.parent.name:json.loads(p.read_bytes()) for p in (job/'worker/tmp/console-native').glob('*/result.json')}
assert set(cases)==set(selected) and all(row['actual_cold_training'] and row['source_unchanged'] and not row['original_learned_state_used_as_seed'] for row in cases.values())
assert sum(len(row['operations']) for row in cases.values())==42
staging=b/'operations/terminal-console-remaining12-primary-a1';staging.mkdir(exist_ok=False)
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(staging/'collector.py').write_bytes(raw)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as stream:
        for block in iter(lambda:stream.read(1024**2),b''):h.update(block)
    return h.hexdigest()
files=[('collection/collector.py',staging/'collector.py')];aliases={}
for role,folder in [('job',job),('controls',repo),('fixture',b/'publications/terminal-console-remaining12-fixture-a1')]:
    for directory,children,names in os.walk(folder,followlinks=False):
        children[:]=[name for name in children if name!='.git']
        for name in children+names:
            p=Path(directory)/name
            if p.is_symlink():
                target=p.resolve(strict=True);assert p.parent.name=='EventsLog' and p.name in ('NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR') and target.parent==p.parent.resolve() and target.is_file()
                aliases[role+'/'+p.relative_to(folder).as_posix()]=role+'/'+target.relative_to(folder).as_posix()
        files.extend((role+'/'+p.relative_to(folder).as_posix(),p) for name in names if not (p:=Path(directory)/name).is_symlink())
bundle=staging/'controls.bundle';subprocess.run(['git','-C',str(repo),'bundle','create',str(bundle),'--all'],check=True,stderr=subprocess.PIPE);files.append(('control-history/controls.bundle',bundle))
records={name:dict(bytes=p.stat().st_size,sha256=sha(p),mtime_ns=p.stat().st_mtime_ns) for name,p in files}
assert len(records)==len(files) and sum(row['bytes'] for row in records.values())<3*1024**3 and all(target in records for target in aliases.values())
manifest=dict(kind='timelearner_real_Console_remaining12_primary',schema_version=1,Python_root='1cac1b0e04dc0a7ce009813b9814c340ade1edd4',native_root='893b7344eb8794e5ef981eb133e669b6060e5aa3',native_pulse='c508392a8c963ceb639050d737717bff0d853b3a',controls='b74b2b83f7663c02cdee78e496c4e017c1994491',files=records,log_aliases=aliases,groups=groups,terminal=terminal,result=result,actual_case_results=cases,scope='Remaining twelve real N2 Console cold9 Train/transfer cases. New scientific N4 classification and full supported mode matrix are separate.',scientific_verdict=None)
(staging/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');archive=staging/'primary.tar.gz'
with archive.open('xb') as raw:
    with gzip.GzipFile(fileobj=raw,mode='wb',mtime=0,compresslevel=6) as zipped:
        with tarfile.open(fileobj=zipped,mode='w|') as tar:
            for name,p in [('manifest.json',staging/'manifest.json'),*files]:
                info=tarfile.TarInfo(name);info.size=p.stat().st_size;info.mode=0o644
                with p.open('rb') as stream:tar.addfile(info,stream)
for name,p in files:assert p.stat().st_mtime_ns==records[name]['mtime_ns'] and sha(p)==records[name]['sha256']
with tarfile.open(archive,'r:gz') as tar:
    members=tar.getmembers();assert len(members)==len(records)+1 and len({m.name for m in members})==len(members) and all(m.isfile() for m in members)
    for member in members:
        if member.name=='manifest.json':assert json.load(tar.extractfile(member))==manifest;continue
        h=hashlib.sha256();count=0
        with tar.extractfile(member) as stream:
            for block in iter(lambda:stream.read(1024**2),b''):h.update(block);count+=len(block)
        assert count==records[member.name]['bytes'] and h.hexdigest()==records[member.name]['sha256']
ar=Path('/mnt/nmsdk-structtrain-archive');ref=store(archive,ar);assert sha(resolve(ref,ar))==sha(archive)
record=dict(kind=manifest['kind'],schema_version=1,primary=ref,members_verified=len(records)+1,Python_root=manifest['Python_root'],native_root=manifest['native_root'],native_pulse=manifest['native_pulse'],controls=manifest['controls'],selected_cases=selected,tests=2,tests_passed=True,Console_cases=12,native_operations=42,completed_Trains=6,restored_stopped_Trains=6,frozen_observations=48,all_owned_groups_closed=True,original_learned_models_used_as_seeds=False,scientific_verdict=None)
catalog=ar/'experiments/2026-11-19/native-terminal-portable/elder-console-remaining12-a1.json';assert not catalog.exists();catalog.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(dict(published=True,catalog=catalog.relative_to(ar).as_posix(),record=record)))
