from pathlib import Path
import os,json,hashlib,base64,tarfile,gzip,io,subprocess
b=Path('C:/Projects/TimeLearnerWorker');folders=[
 ('build-job',b/'jobs/windows-timing-neighbourhood-sdk-build-a2'),
 ('audit-job',b/'jobs/windows-timing-neighbourhood-closed-build-audit-a2'),
 ('native-job',b/'jobs/windows-timing-neighbourhood-native218-a1'),
 ('build-controls',b/'controls/timing-neighbourhood-win-a2'),
 ('audit-controls',b/'controls/timing-neighbourhood-audit-win-a2'),
 ('native-controls',b/'controls/timing-neighbourhood-native218-win-a1')]
assert json.loads((folders[0][1]/'terminal.json').read_bytes())['build_accepted'] is False
assert json.loads((folders[1][1]/'terminal.json').read_bytes())['audit_passed'] is True
assert json.loads((folders[2][1]/'terminal.json').read_bytes())['native_checks_passed'] is True
assert json.loads((folders[2][1]/'native-gate/process/result.json').read_bytes())['all_processes_closed'] is True
out=b/'git-transfers/timing-neighbourhood-win-a2/evidence';assert not out.exists();out.mkdir()
records={};files=[];total=0;control_heads={}
for role,folder in folders:
 assert folder.is_dir() and not folder.is_symlink() and not folder.is_junction()
 if role.endswith('controls'):
  control_heads[role]=subprocess.check_output(['git','-C',str(folder),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
  entries=[folder/os.fsdecode(n) for n in subprocess.check_output(['git','-C',str(folder),'ls-files','-z'],creationflags=subprocess.CREATE_NO_WINDOW).split(b'\0') if n]
 else:
  entries=[]
  for directory,children,names in os.walk(folder,followlinks=False):
   for name in [*children,*names]:
    path=Path(directory)/name;assert not path.is_symlink() and not path.is_junction(),str(path)
   entries.extend(Path(directory)/name for name in names)
 for path in sorted(entries):
  assert path.is_file();relative=role+'/'+path.relative_to(folder).as_posix();before=path.stat();raw=path.read_bytes();assert (path.stat().st_size,path.stat().st_mtime_ns)==(before.st_size,before.st_mtime_ns)
  total+=len(raw);assert total<=32*1024**2
  records[relative]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());files.append((relative,raw))
manifest=dict(kind='timelearner_windows_closed_sdk_and_native_primary',schema_version=1,root='93894ddfac0b0cf25fb5e87c4e2de3813d17587a',pulse='52cb953c3dd153b8b3e5459ea9b54825e05a89a8',control_heads=control_heads,files=records,regular_members=len(records),uncompressed_regular_bytes=total,original_build_accepted=False,closed_build_audit_passed=True,native_tests_passed=218,scientific_worker_admitted=False,scientific_verdict=None)
man=(json.dumps(manifest,indent=2,allow_nan=False)+'\n').encode();(out/'manifest.json').write_bytes(man)
stream=io.BytesIO()
with gzip.GzipFile(fileobj=stream,mode='wb',mtime=0) as packed:
 with tarfile.open(fileobj=packed,mode='w|') as tar:
  for name,raw in [('manifest.json',man),*files]:
   member=tarfile.TarInfo(name);member.size=len(raw);member.mtime=0;member.mode=0o600;tar.addfile(member,io.BytesIO(raw))
raw=stream.getvalue();path=out/'primary.tar.gz';path.write_bytes(raw)
print(json.dumps(dict(kind='timelearner_windows_native218_primary_transfer',schema_version=1,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),manifest=manifest,bundle_base64=base64.b64encode(raw).decode())))
