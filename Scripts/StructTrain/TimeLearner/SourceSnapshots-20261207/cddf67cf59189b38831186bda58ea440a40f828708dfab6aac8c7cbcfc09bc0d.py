import sys
sys.path.insert(0,'E:/Science-Repo/nmsdk-composite-recovery')
import hashlib,json,re,subprocess
from pathlib import Path
from Scripts.StructTrain.TimeLearner.property_drift import _masked,_close
p='Tests/Integration/Libraries/Test_PulseLib_FinalizationBoundary.cpp'
a=subprocess.check_output(['git','show','c73575fe545b00cc7c9bf170c81c185c30b7026a:'+p]);b=Path(p).read_bytes()
def assertions(raw):
 t=raw.decode('utf-8-sig').replace('\r\n','\n');m=_masked(t);out=[]
 for q in re.finditer(r'\b(?:ASSERT|EXPECT)_[A-Z_]+\s*\(',m):
  e=_close(m,q.end()-1,'(',')');out.append(t[q.start():e+1])
 return out
x,y=assertions(a),assertions(b)
assert len(x)==202 and x==y
p=Path('Docs/StructTrain/TimeLearner/FinalizationStagedDataAssertionReview-20261112.json');v=json.loads(p.read_text(encoding='utf-8-sig'));v['new_source_sha256']=hashlib.sha256(b).hexdigest();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('202 ordered assertions unchanged; current source digest refreshed')
