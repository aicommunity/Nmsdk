from pathlib import Path
import hashlib,importlib.util,json,os,sys,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');P=Path('E:/Science-Repo/pulselib-physical-before-history');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
job='Worker4-physical-before-history-native10-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','codex/timelearner-physical-before-history-sdk-20261202'],text=True).strip()
pulse=subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip()
root_template=json.loads((T/'Jump12-observer-profiles-sdk-20261130-controls/root-projection.json').read_bytes())
pulse_template=json.loads((T/'tl-observer-pair-packet-inputs-20261202.json').read_bytes())['pulse_projection']
receipts=[]
for repo,rev,prefixes,name in [(R,commit,root_template['prefixes'],'root'),(P,pulse,pulse_template['prefixes'],'pulse')]:
 projection=build_projection(repo,rev,prefixes,D/(name+'.pack'));projection['pack']['path']=name+'.pack'
 (D/(name+'-projection.json')).write_text(json.dumps(projection,indent=2)+'\n','utf8')
 receiver=T/('physical-snapshot-'+name+'-offline-receiver-20261202');assert not receiver.exists()
 receipts.append(dict(name=name,receipt=restore_repository(receiver,projection,D)))
(D/'git_source_restore.py').write_bytes((R/'Scripts/StructTrain/TimeLearner/git_source_restore.py').read_bytes())
old=json.loads((T/'tl-C0-terminal-fixture120-sdk-dispatch-20261202.json').read_bytes())['request']
plan=dict(job_id=job,root_commit=commit,pulse_commit=pulse,old_declaration=old['old_declaration'],old_packet_root=old['old_packet_root'],offline_restore=receipts)
(D/'source-plan.json').write_text(json.dumps(plan,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,root=commit,pulse=pulse,offline_restores=len(receipts),pack_bytes=sum(p.stat().st_size for p in D.glob('*.pack')))))
