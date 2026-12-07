from pathlib import Path
import subprocess,json,hashlib,tarfile,io,xml.etree.ElementTree as ET
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-4b4f32262-a4';parent='a1d722259a6fe89a91a289080aa546168be5966a';native=base/'jobs/windows-native-bootstrap-a1';build=base/'jobs/windows-bootstrap-a6';runtime=base/'runtime-a6'
PUBLISHER_SOURCE=Path(__file__).read_text(encoding='utf-8-sig')
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def command(args):return subprocess.check_output(list(map(str,args)),creationflags=subprocess.CREATE_NO_WINDOW)
assert load(build/'terminal.json')['build_passed'] and load(build/'process-result.json')['exit_code']==0
assert (build/'configure-exit-code.txt').read_text().strip()=='0' and (build/'build-exit-code.txt').read_text().strip()=='0'
assert load(native/'terminal.json')['native_bootstrap_passed']
assert (native/'source-before.json').read_bytes()==(native/'source-after.json').read_bytes() and (native/'runtime-before.json').read_bytes()==(native/'runtime-after.json').read_bytes()
assert command(['git','-C',source,'rev-parse','HEAD']).decode().strip()==parent
checks=[]
for name,count in [('probe-algorithms',34),('dataset-clock',20)]:
 p=native/(name+'.xml');xml=ET.parse(p).getroot();nodes=xml.findall('.//testcase');result=load(native/(name+'-process.json'))
 assert len(nodes)==count and result['closed'] and result['exit_code']==0 and not xml.findall('.//failure') and not xml.findall('.//error') and not xml.findall('.//skipped')
 assert all(n.get('status')=='run' and n.get('result')=='completed' for n in nodes)
 checks.append({'group':name,'tests':count,'xml_sha256':sha(p),'wall_seconds':result['wall_seconds'],'exit_code':result['exit_code']})
source_records={}
for name in ('','Rdk','Bin','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib'):
 repo=source/name if name else source;head=command(['git','-C',repo,'rev-parse','HEAD']).decode().strip();assert not command(['git','-C',repo,'status','--porcelain','--untracked-files=no']).strip()
 entries={}
 for line in command(['git','-C',repo,'ls-tree','-r','-z',head]).split(b'\0'):
  if not line:continue
  header,path=line.split(b'\t',1);mode,kind,oid=header.split();relative=path.decode();p=repo/relative
  if kind==b'blob' and relative.split('/',1)[0] not in ('Docs','Reports') and p.is_file():entries[relative]={'bytes':p.stat().st_size,'sha256':sha(p)}
 source_records[name]={'head':head,'tracked_materialized_files':entries}
assert source_records['']['head']==parent and source_records['Libraries/Nmsdk-PulseLib']['head']=='c17ebd2cc75abd3a1562492907c90782232c2ea6'
files={};prior=[]
for attempt in ('windows-bootstrap-a3','windows-bootstrap-a4','windows-bootstrap-a5','windows-bootstrap-a6','windows-bootstrap-a5-transport-a1','windows-native-bootstrap-a1'):
 folder=base/'jobs'/attempt;assert folder.exists()
 for p in sorted(folder.rglob('*')):
  if p.is_file():files[attempt+'/'+p.relative_to(folder).as_posix()]=p.read_bytes()
 prior.append({'attempt':attempt,'terminal':load(folder/'terminal.json') if (folder/'terminal.json').exists() else load(folder/'observation.json')})
files['source-hashes.json']=(json.dumps(source_records,indent=2)+'\n').encode()
for filename in ('CMakeCache.txt','build.ninja'):files['current-build/'+filename]=(base/'build-a4'/filename).read_bytes()
ninja=Path('C:/Program Files/Microsoft Visual Studio/18/Community/Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe')
commands=command([ninja,'-C',base/'build-a4','-t','commands','NeuroModelerConsole','Test_PulseLib_ProbeAlgorithms','Test_PulseLib_StorageComponents']);assert any(b'Test_PulseLib_NativeModelEditor.cpp' in line and b'/bigobj' in line for line in commands.splitlines());files['current-build/ninja-commands.txt']=commands
for filename in ('windows-bootstrap-a3.ps1','windows-bootstrap-a4.ps1','windows-bootstrap-a5.ps1','windows-bootstrap-a6.ps1','windows-native-bootstrap-a1.ps1'):files['producers/'+filename+'.txt']=(base/filename).read_bytes()
compiler=Path('C:/Program Files/Microsoft Visual Studio/18/Community/VC/Tools/MSVC/14.51.36231/bin/Hostx64/x64/cl.exe');built=[]
for name in ('NeuroModelerConsole.exe','Test_PulseLib_ProbeAlgorithms.exe','Test_PulseLib_StorageComponents.exe'):
 p=runtime/name;assert p.is_file();built.append({'name':name,'bytes':p.stat().st_size,'sha256':sha(p)})
verification={'kind':'windows_native_build_bootstrap_evidence','source_root':parent,'PulseLib':'c17ebd2cc75abd3a1562492907c90782232c2ea6','build_passed':True,'checks':checks,'built_targets':built,'runtime_hashes_unchanged':True,'compiler':{'path':str(compiler),'sha256':sha(compiler)},'MSVC_storage_bigobj_verified_in_ninja_commands':True,'previous_attempts':prior,'actual_loaded_dll_capture':False,'os_memory_quota_enforced':False,'scientific_worker_admitted':False,'classification_experiments_executed':False,'whole_plan_complete':False}
files['publication-verification.json']=(json.dumps(verification,indent=2)+'\n').encode();files['publisher-source.txt']=PUBLISHER_SOURCE.encode()
stream=io.BytesIO()
with tarfile.open(fileobj=stream,mode='w:xz',preset=3) as archive:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);archive.addfile(info,io.BytesIO(data))
raw=stream.getvalue();bundle={'members':{n:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in files.items()},'archive_bytes':len(raw),'archive_sha256':hashlib.sha256(raw).hexdigest(),'kind':'windows_native_build_bootstrap_primary'}
prefix='Reports/StructTrain/TimeLearner/s02-windows-native-bootstrap-a1';payloads={prefix+'/primary.tar.xz':raw,prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/publication-verification.json':files['publication-verification.json']}
repo=base/'evidence/windows-native-bootstrap-a1';assert not repo.exists();repo.parent.mkdir(exist_ok=True);subprocess.run(['git','init','--quiet',str(repo)],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
for pack in (source/'.git/objects/pack').glob('*.pack'):
 with pack.open('rb') as f:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=f,stdout=subprocess.PIPE,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
(repo/'.git/shallow').write_text(parent+'\n')
def git(*args,data=None):return subprocess.check_output(['git','-C',str(repo),*args],input=data,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
def tree(base_tree,changes):
 entries={}
 if base_tree:
  for item in command(['git','-C',repo,'ls-tree','-z',base_tree]).split(b'\0'):
   if item:
    header,name=item.split(b'\t',1);mode,kind,oid=header.decode().split();entries[name.decode()]=(mode,kind,oid)
 groups={}
 for path,value in changes.items():
  head,sep,tail=path.partition('/')
  if sep:groups.setdefault(head,{})[tail]=value
  else:entries[head]=('100644','blob',git('hash-object','-w','--stdin',data=value))
 for name,sub in groups.items():
  old=entries.get(name);entries[name]=('040000','tree',tree(old[2] if old else None,sub))
 return git('mktree','-z','--missing',data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0' for name,(mode,kind,oid) in sorted(entries.items())))
commit=git('-c','user.name=Codex','-c','user.email=codex@openai.com','commit-tree',tree(git('rev-parse',parent+'^{tree}'),payloads),'-p',parent,data=b'Preserve Windows native build and addressed bootstrap checks with complete prior failures\n');git('update-ref','refs/heads/evidence',commit)
print(json.dumps({'evidence_commit':commit,'parent':parent,'repository':str(repo),'archive_members':len(files),'archive_bytes':len(raw),'archive_sha256':bundle['archive_sha256'],'checks':checks,'scientific_worker_admitted':False}))
