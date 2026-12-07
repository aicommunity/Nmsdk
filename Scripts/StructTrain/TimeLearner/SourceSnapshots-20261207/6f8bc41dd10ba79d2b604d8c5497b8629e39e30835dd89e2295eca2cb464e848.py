from tl_data4_ops_20261206 import *
import argparse
p=argparse.ArgumentParser();p.add_argument('commit');p.add_argument('hosts',type=int,nargs='+');q=p.parse_args()
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
short=q.commit[:12];O=T/('tl-data4-storage-actor-'+short)
O.mkdir();index=build_projection(R,q.commit,['Scripts/'],O/'Scripts.pack');index['pack']['path']='Scripts.pack'
(O/'projection.json').write_text(json.dumps(index),encoding='utf-8')
script=(T/'tl_deploy_storage_actors_20261206.py').read_text(encoding='utf-8').replace('ba956d9cac03',short)
configs=[(str(h),BASE[h],PY.get(h,'python3'))for h in q.hosts]
script='\n'.join('configs='+repr(configs)if line.startswith('configs=')else line for line in script.splitlines())
script=script.replace("'tl-storage-actor-deploy-'","'tl-storage-actor-deploy-"+short+"-'")
exec(compile(script,'deploy','exec'))
