from pathlib import Path
import base64,hashlib,io,json,tarfile
base=Path('C:/Projects/TimeLearnerWorker')
controls=base/'controls/windows-frozen-iti-design-validation-a3'
output=base/'jobs/windows-frozen-iti-design-validation-a3'
fixture=base/'fixtures/frozen-iti-design-a3'
terminal=json.loads((controls/'terminal.json').read_bytes())
assert terminal['passed'] and terminal['process']['execution']=='completed' and terminal['process']['all_processes_closed']
validation=terminal['validation']
assert validation['executed_tests']==6 and not validation['failures'] and not validation['errors'] and not validation['skipped']
assert terminal['source_root']=='62d3758cd5b65629810fbe5d7c0f1fe1cb0565a6'
paths={}
for folder,prefix,names in [
    (controls,'controls',['specification.json','suite.json','worker.py','supervisor.py','runtime.json','dispatch.json','process-result.json','terminal.json','stdout.log','stderr.log']),
    (output/'validation','validation',['suite.json','result.json','unittest.log']),
    (fixture,'fixture',['job.json','runtime.json','provenance.json'])]:
    for name in names:
        path=folder/name
        if path.exists():paths[prefix+'/'+name]=path
for path in (controls/'process').rglob('*'):
    if path.is_file():paths['process/'+path.relative_to(controls/'process').as_posix()]=path
assert all(not p.is_symlink() and not p.is_junction() and p.resolve().is_relative_to(base.resolve()) for p in paths.values())
assert all(not n.endswith('.ps1') and '.private.' not in n and '/.git/' not in n for n in paths)
inventory={};container=output/'closed-validation-primary.tar.xz';assert not container.exists()
with tarfile.open(container,'w:xz',preset=6) as archive:
    total=0
    for name,path in sorted(paths.items()):
        raw=path.read_bytes();total+=len(raw);assert len(raw)<32*1024**2 and total<64*1024**2
        inventory[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        item=tarfile.TarInfo(name);item.size=len(raw);item.mode=0o444;item.mtime=0
        archive.addfile(item,io.BytesIO(raw))
        assert path.stat().st_size==len(raw) and hashlib.sha256(path.read_bytes()).hexdigest()==inventory[name]['sha256']
raw=container.read_bytes();assert len(raw)<1024**2
job=json.loads((fixture/'job.json').read_bytes())
metadata=dict(kind='timelearner_closed_actual_DATA_iti_design_validation_primary',schema_version=1,
    source_root=terminal['source_root'],controls=str(controls),output=str(output),
    files=inventory,members=len(inventory),expanded_bytes=sum(r['bytes'] for r in inventory.values()),
    archive_bytes=len(raw),archive_sha256=hashlib.sha256(raw).hexdigest(),
    fixture_model_revision=job['source_model_data']['model_revision'],
    fixture_job_sha256=hashlib.sha256((fixture/'job.json').read_bytes()).hexdigest(),
    tests=6,all_processes_closed=True,native_model_executed=False,
    full_continuous_native_execution_verified=False,scientific_verdict=None)
(output/'primary-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps(dict(metadata=metadata,archive_base64=base64.b64encode(raw).decode())))
