from pathlib import Path
import datetime, hashlib, json, sys
b=Path('C:/Projects/TimeLearnerWorker')
s=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,kernel=_kernel()
c=b/'controls/scorer-actual-four-and-corrected21-archive-dm3'
assert not c.exists();c.mkdir()
roots=[b/'controls/scorer-negative-actual-profiles-dl5',
       b/'controls/scorer-duration-corrected-dl11',
       b/'jobs/native-four-owner-profiles-dl5']
closed=[]
for root in roots:
    for name in ('owner.json','supervisor-owner.json'):
        p=root/name
        if p.is_file():
            value=json.loads(p.read_bytes());assert not live(api,kernel,value)
            closed.append(dict(path=str(p),owner=value,live=False))
    for p in root.rglob('owned-process.json'):
        value=json.loads(p.read_bytes());assert not live(api,kernel,value)
        closed.append(dict(path=str(p),owner=value,live=False))
old=json.loads((roots[0]/'unit-checks.json').read_bytes())
new=json.loads((roots[1]/'unit-checks.json').read_bytes())
assert old==dict(testsRun=20,failures=1,errors=6,skipped=0,successful=False)
assert new==dict(testsRun=21,failures=0,errors=0,skipped=0,successful=True)
assert json.loads((roots[2]/'terminal.json').read_bytes())['native_checks_passed']
assert json.loads((roots[1]/'metadata-terminal.json').read_bytes())['source_unchanged']
snapshots=[]
for root in roots[:2]:
    manifest=json.loads((root/'source-snapshot.json').read_bytes())
    for name,expected in manifest['files'].items():
        raw=(root/'source'/name).read_bytes()
        assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256'],name
    snapshots.append(dict(root_commit=manifest['root_commit'],files=len(manifest['files']),verified=True))
native=roots[2]/'native-gate/native'
profiles=sorted(p.name for p in native.glob('*_owner_recognition_state.json'))
assert len(profiles)==4 and sum('_spiking_' in name for name in profiles)==2
proof=dict(kind='timelearner_real_native_four_profiles_and_corrected_scorer21_evidence',
           schema_version=1,observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
           native_gate=json.loads((roots[2]/'gate-result.json').read_bytes()),
           native_sdk_root='891a75b39b2b020025aedc7e6158f89fd2f25ed2',
           pulse='f2ea795b5a9c4166b1c6b5329bf61b0fff298b3f',
           source_snapshots=snapshots,profiles=profiles,first_attempt=old,corrected_attempt=new,
           production_scorer_tolerances_unchanged=True,native_checks_not_repeated=True,
           all_owned_processes_closed=closed,all_stage3_adapters_accepted=False,scientific_verdict=None)
(c/'proof.json').write_bytes((json.dumps(proof,indent=2)+'\n').encode())
files={'proof.json':c/'proof.json'}
for root in roots:
    for p in root.rglob('*'):
        if '.git' in p.relative_to(root).parts:continue
        assert not p.is_symlink() and not p.is_junction()
        if p.is_file():files[root.relative_to(b).as_posix()+'/'+p.relative_to(root).as_posix()]=p
package=create_native_bundle(files,c/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
record=dict(kind='timelearner_scorer_actual_profiles_closed_evidence_archive',schema_version=1,
            primary=file_record(c/'package/primary.tar.xz'),bundle=file_record(c/'package/bundle.json'),
            proof=file_record(c/'proof.json'),members=len(files),expanded_bytes=package['expanded_bytes'],
            corrected_python_checks=new,original_failed_attempt_preserved=True,
            all_source_processes_closed=True,scientific_verdict=None)
(c/'terminal.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
diagnostic={}
install=b/'controls/heldout-report-isolated-dl14'
assert not live(api,kernel,json.loads((install/'owner.json').read_bytes()))
for name in ('stderr.log','stdout.log'):
    p=install/'install-process'/name
    if p.is_file():diagnostic[name]=p.read_bytes()[-3000:].decode(errors='replace')
record['plot_install_diagnostic']=diagnostic
print(json.dumps(record))
