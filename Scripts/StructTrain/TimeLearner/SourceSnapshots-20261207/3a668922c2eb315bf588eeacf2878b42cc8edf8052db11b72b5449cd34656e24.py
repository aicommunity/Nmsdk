from pathlib import Path
import json,os
b=Path('C:/Projects/TimeLearnerWorker')
folders=[('build-job',b/'jobs/windows-terminal-physical-data8-sdk-build-a1'),
 ('audit-job',b/'jobs/windows-terminal-physical-data8-closed-build-audit-a1'),
 ('native-job',b/'jobs/windows-terminal-physical-data8-native78-a1'),
 ('build-controls',b/'controls/terminal-physical-data8-win-a1'),
 ('audit-controls',b/'controls/terminal-physical-data8-audit-win-a1'),
 ('native-controls',b/'controls/terminal-physical-data8-native78-win-a1')]
result=[]
for role,folder in folders:
 assert folder.is_dir() and not folder.is_symlink() and not folder.is_junction()
 count=total=0;largest=[]
 for directory,children,files in os.walk(folder,followlinks=False):
  children[:]=[x for x in children if x!='.git']
  for name in (*children,*files):
   p=Path(directory)/name;assert not p.is_symlink() and not p.is_junction()
  for name in files:
   p=Path(directory)/name;size=p.stat().st_size;count+=1;total+=size
   largest.append((size,p.relative_to(folder).as_posix()));largest.sort(reverse=True);largest=largest[:3]
 result.append(dict(role=role,files=count,bytes=total,largest=largest))
assert json.loads((folders[2][1]/'terminal.json').read_bytes())['native_checks_passed'] is False
assert json.loads((folders[2][1]/'native-gate/process/result.json').read_bytes())['all_processes_closed'] is True
print(json.dumps(dict(folders=result,total_bytes=sum(x['bytes'] for x in result),
                     originals_changed=False,archive_created=False,scientific_verdict=None)))
