from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/capacitance-admission-ad97-20261130';j='Ctrim-declaration-tests-and-four-native-preflights-M40-20261130';O=B/'readbacks'/j;r={}
for n in ['failure.json','terminal.json','declaration-tests-result.json']:
 if(O/n).exists():r[n]=json.loads((O/n).read_bytes())
for n in ['declaration-tests.stderr']:
 if(O/n).exists():r[n]=(O/n).read_text(errors='replace')[-5000:]
r['source']=dict(head=subprocess.run(['git','-C',str(A),'rev-parse','HEAD'],text=True,capture_output=True).stdout,exists=(A/'Scripts/StructTrain/TimeLearner/capacitance_training.py').exists());r['journal']=subprocess.run(['journalctl','--user','-u','timelearner-'+j,'--no-pager','-n','18','-o','cat'],text=True,capture_output=True).stdout;print(json.dumps(r))
'''
print(remote('Ctrim-first-admission-failure-details','17',s))
