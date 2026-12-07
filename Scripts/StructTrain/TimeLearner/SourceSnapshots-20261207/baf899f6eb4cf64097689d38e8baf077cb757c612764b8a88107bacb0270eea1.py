from pathlib import Path
import hashlib,json,subprocess
root=Path('C:/Projects/TimeLearnerWorker/source-terminal-physical-data8-win-a1/Rdk')
assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()=='de4134235c0dcb8b91fd9a43b267348ad1a163ca'
matches=[];files={}
for p in root.rglob('*'):
    if p.suffix.lower() not in ('.cpp','.h','.hpp','.inl') or '.git' in p.relative_to(root).parts:continue
    if not p.is_file() or p.stat().st_size>1024**2:continue
    text=p.read_text(encoding='utf-8',errors='replace');lines=text.splitlines()
    for index,line in enumerate(lines):
        if 'native_copy_mismatch' in line or 'DebugSysEventsMask' in line:
            matches.append(dict(path=p.relative_to(root).as_posix(),line=index+1,text=line))
    if 'native_copy_mismatch' in text and len(text)<100000:files[p.relative_to(root).as_posix()]=text
print(json.dumps(dict(root_commit='de4134235c0dcb8b91fd9a43b267348ad1a163ca',matches=matches,copy_verification_sources=files)))
