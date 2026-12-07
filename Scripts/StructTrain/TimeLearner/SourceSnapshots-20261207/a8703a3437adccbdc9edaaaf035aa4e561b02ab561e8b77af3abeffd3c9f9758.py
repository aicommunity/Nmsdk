from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,ctypes,sys
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-all33-Soma-LT-gallery-win8-20261130-r2';q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor']);from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r=dict(controller_live=live(api,k,json.loads((C/'owner.json').read_bytes())))
for n in ['terminal.json','failure.json','progress.json']:
 if(C/n).is_file():r[n]=json.loads((C/n).read_bytes())
O=B/'jobs'/C.name;r['cadence_png_so_far']=len(list((O/'figures-cadence').glob('*.png')));r['declared_batches']=[256,27];print(json.dumps(r))
'''
r=remote('Win8-batched283-gallery-final-readback','8',s,py='C:/Python313/python.exe');print(json.dumps(r)[:1500])
