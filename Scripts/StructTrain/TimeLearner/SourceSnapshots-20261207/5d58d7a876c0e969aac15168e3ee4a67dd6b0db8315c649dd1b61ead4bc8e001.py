from pathlib import Path
import os,json,hashlib,base64,tarfile,gzip,io,subprocess
b=Path('C:/Projects/TimeLearnerWorker');folders=[
 ('build-job',b/'jobs/windows-frozen-physical-model-evaluation-sdk-build-a1'),
 ('audit-job',b/'jobs/windows-frozen-physical-model-evaluation-closed-build-audit-a1'),
 ('native-job',b/'jobs/windows-frozen-physical-model-evaluation-native247-a1'),
 ('build-controls',b/'controls/frozen-physical-model-evaluation-win-a1'),
 ('audit-controls',b/'controls/frozen-physical-model-evaluation-audit-win-a1'),
 ('native-controls',b/'controls/frozen-physical-model-evaluation-native247-win-a1'),
 ('old-singleton-job',b/'jobs/windows-threshold-singleton-old-a1'),
 ('new-singleton-job',b/'jobs/windows-threshold-singleton-new-a1'),
 ('old-singleton-controls',b/'controls/threshold-singleton-old-win-a1'),
 ('new-singleton-controls',b/'controls/threshold-singleton-new-win-a1')]
assert json.loads((folders[0][1]/'terminal.json').read_bytes())['build_accepted'] is False
assert json.loads((folders[1][1]/'terminal.json').read_bytes())['audit_passed'] is True
assert json.loads((folders[2][1]/'terminal.json').read_bytes())['native_checks_passed'] is False
assert json.loads((folders[2][1]/'native-gate/process/result.json').read_bytes())['all_processes_closed'] is True
import importlib.util,xml.etree.ElementTree as ET
module=importlib.util.spec_from_file_location('native_closed_checks',b/'source-frozen-physical-model-evaluation-win-a1/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/audit-closed-build.py')
checks=importlib.util.module_from_spec(module);module.loader.exec_module(checks)
kernel={role:checks.verify_original_kernel(json.loads(path.read_bytes())) for role,path in [
 ('build',folders[0][1]/'build-process/owned-process.json'),('native',folders[2][1]/'native-gate/process/owned-process.json')]}
expected=json.loads((folders[3][1]/'cohort.json').read_bytes())['expected_test_ids']
cases=list(ET.fromstring((folders[2][1]/'native-gate/native.xml').read_bytes()).iter('testcase'))
ids=[c.attrib['classname']+'/'+c.attrib['name'] for c in cases]
assert len(ids)==len(set(ids))==len(expected)==247 and set(ids)==set(expected)
failures=[c for c in cases if c.find('failure') is not None or c.find('error') is not None]
skips=[c for c in cases if c.find('skipped') is not None]
assert len(failures)==9 and len(skips)==8 and len(cases)-len(failures)-len(skips)==230
for role,folder in folders:
 if role.endswith('singleton-job'):
  assert json.loads((folder/'native-gate/process/result.json').read_bytes())['all_processes_closed']
  kernel[role]=checks.verify_original_kernel(json.loads((folder/'native-gate/process/owned-process.json').read_bytes()))
out=b/'git-transfers/frozen-physical-model-evaluation-win-a1/rejected247-evidence-r2';assert not out.exists();out.mkdir()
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
  total+=len(raw);assert total<=64*1024**2
  records[relative]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());files.append((relative,raw))
# Keep the exact collector and complete small controls Git histories in the external archive.
extra=[('collector/producer.py',Path(__file__).read_bytes()),('collector/kernel-closure.json',(json.dumps(kernel,indent=2)+'\n').encode())]
for role,folder in folders:
 if role.endswith('controls'):
  bundle=out/(role+'.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'--all'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
  extra.append(('control-history/'+bundle.name,bundle.read_bytes()))
for name,raw in extra:
 assert name not in records;total+=len(raw);assert total<=64*1024**2
 records[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());files.append((name,raw))
manifest=dict(kind='timelearner_windows_closed_sdk_and_native_primary',schema_version=1,root='c736f6bbbd18821279813e2d87a57f4310d396dd',pulse='5f8b281fc1d679ae7927f7ad7410d3ff675a522a',control_heads=control_heads,files=records,regular_members=len(records),uncompressed_regular_bytes=total,original_build_accepted=False,closed_build_audit_passed=True,native_tests_passed=230,native_failures=9,native_skips=8,native_gate_passed=False,old_new_singletons_preserved=True,scientific_worker_admitted=False,scientific_verdict=None)
man=(json.dumps(manifest,indent=2,allow_nan=False)+'\n').encode();(out/'manifest.json').write_bytes(man)
stream=io.BytesIO()
with gzip.GzipFile(fileobj=stream,mode='wb',mtime=0) as packed:
 with tarfile.open(fileobj=packed,mode='w|') as tar:
  for name,raw in [('manifest.json',man),*files]:
   member=tarfile.TarInfo(name);member.size=len(raw);member.mtime=0;member.mode=0o600;tar.addfile(member,io.BytesIO(raw))
raw=stream.getvalue();path=out/'primary.tar.gz';path.write_bytes(raw)
print(json.dumps(dict(kind='timelearner_windows_rejected247_primary_transfer',schema_version=1,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),manifest=manifest,bundle_base64=base64.b64encode(raw).decode())))
