from pathlib import Path
import os,json,hashlib,base64,tarfile,gzip,io,subprocess
b=Path('C:/Projects/TimeLearnerWorker');folders=[('native-job',b/'jobs/windows-timing-neighbourhood-native-burst8-a1'),('native-controls',b/'controls/timing-neighbourhood-native-burst8-a1')]
job=folders[0][1]
assert json.loads((job/'terminal.json').read_bytes())['native_checks_passed'] is True
assert json.loads((job/'native-gate/process/result.json').read_bytes())['all_processes_closed'] is True
assert json.loads((job/'gate-result.json').read_bytes())['inventory']['observed']==8
import ctypes as C
from ctypes import wintypes as W
k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenJobObjectW;op.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];op.restype=W.HANDLE
owned=json.loads((job/'native-gate/process/owned-process.json').read_bytes())
h=op(4,False,owned['job_name']);assert not h and C.get_last_error()==2,'native_job_still_present'
import xml.etree.ElementTree as ET
expected=json.loads((folders[1][1]/'cohort.json').read_bytes())['expected_test_ids']
cases=list(ET.fromstring((job/'native-gate/native.xml').read_bytes()).iter('testcase'))
assert len(cases)==8 and {c.attrib['classname']+'/'+c.attrib['name'] for c in cases}==set(expected)
assert all(c.get('status')=='run' and c.get('result')=='completed' and c.find('failure') is None and c.find('skipped') is None and c.find('error') is None for c in cases)
out=b/'git-transfers/timing-neighbourhood-win-a2/evidence/native-burst8-a1';assert not out.exists();out.mkdir()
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
manifest=dict(kind='timelearner_windows_closed_native_burst_primary',schema_version=1,root='93894ddfac0b0cf25fb5e87c4e2de3813d17587a',pulse='52cb953c3dd153b8b3e5459ea9b54825e05a89a8',control_heads=control_heads,files=records,regular_members=len(records),uncompressed_regular_bytes=total,original_build_accepted=False,closed_build_audit_passed=True,native_tests_passed=8,prior_sdk_primary_sha256='889f2fd56f51b2e35de3c50168e4a78bbb2217c1483d600deb7c39ff4a222da9',scientific_worker_admitted=False,scientific_verdict=None)
man=(json.dumps(manifest,indent=2,allow_nan=False)+'\n').encode();(out/'manifest.json').write_bytes(man)
stream=io.BytesIO()
with gzip.GzipFile(fileobj=stream,mode='wb',mtime=0) as packed:
 with tarfile.open(fileobj=packed,mode='w|') as tar:
  for name,raw in [('manifest.json',man),*files]:
   member=tarfile.TarInfo(name);member.size=len(raw);member.mtime=0;member.mode=0o600;tar.addfile(member,io.BytesIO(raw))
raw=stream.getvalue();path=out/'primary.tar.gz';path.write_bytes(raw)
print(json.dumps(dict(kind='timelearner_windows_native_burst8_primary_transfer',schema_version=1,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),manifest=manifest,bundle_base64=base64.b64encode(raw).decode())))
