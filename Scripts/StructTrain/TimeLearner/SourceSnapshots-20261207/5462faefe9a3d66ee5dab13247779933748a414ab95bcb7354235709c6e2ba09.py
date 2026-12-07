from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,shutil
B=Path('/home/user/Nmsdk-experiments');names=['classic-rs-cold32-snapshot-r6-jump12-20261202','Jump12-L8-actual-DATA4-native-import-20261203-r1','Jump12-L8-actual-DATA4-baseline8-20261203-r1','Jump12-L8-native-threshold-candidate-20261203-r1-native','Jump12-L8-real-confirmation-and-frozen-Test16-20261203-r1','Jump12-L8-DATA4-audit-import-prepare-20261203-r3','Jump12-L8-actual-DATA4-native-import-executor-20261203-r2','Jump12-L8-native-threshold-candidate-20261203-r1'];print(json.dumps(dict(roots={n:(B/'readbacks'/n).is_dir()for n in names},registries=[str(p)for p in B.glob('resource-reservations*.sqlite3')],disk_free=shutil.disk_usage(B).free,data2_marker=json.loads(Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/data.root.json').read_bytes()))))
'''
r=remote('L8-primary-collection-scope','12',s);(T/'tl-L8-primary-collection-scope-20261203.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
