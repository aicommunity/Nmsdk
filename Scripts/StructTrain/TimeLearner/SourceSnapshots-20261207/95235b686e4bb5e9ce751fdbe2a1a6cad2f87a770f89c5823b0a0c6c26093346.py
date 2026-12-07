from tl_data4_ops_20261206 import *
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
C='c87b40a877f0c32f67e4817a15620c6b5bd44e6d'
O=T/'tl-data4-storage-actor-c87b40a877f0'
if not O.exists():
 O.mkdir();index=build_projection(R,C,['Scripts/'],O/'Scripts.pack')
 (O/'projection.json').write_text(json.dumps(index),encoding='utf-8')
index=json.loads((O/'projection.json').read_bytes())
index['pack']['path']='Scripts.pack'
(O/'projection.json').write_text(json.dumps(index),encoding='utf-8')
script=(T/'tl_deploy_storage_actors_20261206.py').read_text(encoding='utf-8').replace('ba956d9cac03','c87b40a877f0')
script=script.replace("source-packet-c87b40a877f0'","source-packet-c87b40a877f0-a2'")
script=script.replace("configs=[('11'", "configs=[('17','/media/user/Data/TimeLearnerRefactor','python3'),('11'")
compile(script,'deploy','exec');exec(compile(script,'deploy','exec'))
