from pathlib import Path
import os,sys,json,subprocess,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
original=(T/'tl_collect_fast_science_20261205.py').read_text('utf8');start=original.index(" s='''")+6;end=original.index("'''\n r=remote",start);script=original[start:end]
script=script.replace('Worker4-final-BranchNs-Fast3-DATA4-independent24-gallery48-20261205-r1','Worker4-final-BranchRs-AdditionalLT-initial-DATA4-independent24-gallery48-20261205-r1')
r=remote('final-BranchRsAdditionalLT-selected-figures','4',script);(T/'tl-final-BranchRsAdditionalLT-selected-figures-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
O=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-branch-rs-additional-lt-initial-selected-qa-a1');assert not O.exists();O.mkdir()
lines=[]
for v in r['selected']:
 dest=O/(v['label']+'.png');lines.append('get "'+v['path']+'" "'+dest.as_posix()+'"')
batch=T/'tl-final-BranchRsAdditionalLT-selected-download-20261205.sftp';batch.write_text('\n'.join(lines)+'\n','utf8')
p=subprocess.run(['sftp','-q','-oBatchMode=yes','-oConnectTimeout=8','-J','user@10.245.1.12','-b',str(batch),'user@10.245.1.4'],capture_output=True,timeout=60);assert p.returncode==0,p.stderr.decode(errors='replace')
for v in r['selected']:
 dest=O/(v['label']+'.png');raw=dest.read_bytes();assert len(raw)==v['size'] and hashlib.sha256(raw).hexdigest()==v['sha256'];v['local_copy']=dest.as_posix()
(O/'source-records.json').write_text(json.dumps(r['selected'],indent=2),'utf8')
print(json.dumps(dict(output=str(O),counts=r['receipt.json']['metrics']['Test']['pooled_counts'],selected=[dict(label=v['label'],source=v['path'],size=v['size'],local_copy=v['local_copy'])for v in r['selected']])))

