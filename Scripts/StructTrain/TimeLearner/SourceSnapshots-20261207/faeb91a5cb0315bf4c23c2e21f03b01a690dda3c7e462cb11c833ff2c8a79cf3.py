from tl_data4_ops_20261206 import *
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
commit='1d52086108c501f7689058d694346ab5ff52d0cc';short=commit[:12];O=T/('tl-data4-storage-actor-'+short);O.mkdir();index=build_projection(R,commit,['Scripts/'],O/'Scripts.pack');index['pack']['path']='Scripts.pack';(O/'projection.json').write_text(json.dumps(index),encoding='utf8')
s=(T/'tl_deploy_storage_actors_20261206.py').read_text(encoding='utf8').replace('ba956d9cac03',short)
s=s.replace("A=B/'operators/data4-storage-"+short+"-20261206'","A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-"+short+"-20261206'")
s=s.replace("result=namespace['restore_repository']", "A.parent.mkdir(parents=True,exist_ok=True)\nresult=namespace['restore_repository']")
configs=[(str(h),BASE[h],PY.get(h,'python3'))for h in(4,17,12)];s='\n'.join('configs='+repr(configs)if line.startswith('configs=')else line for line in s.splitlines());s=s.replace("'tl-storage-actor-deploy-'","'tl-storage-actor-deploy-"+short+"-'");exec(compile(s,'deploy-large-grant-actors','exec'))
