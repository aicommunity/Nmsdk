import json,sys,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes())
assert file_record(control/'sources.json')['sha256']==q['sources_sha256']
base=Path(q['root']);assert not base.exists()
assert shutil.disk_usage(base.anchor).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
base.mkdir(parents=True)
for role in json.loads((control/'sources.json').read_bytes()):
    target=base/'source' if role['relative']=='root' else base/'source'/role['relative']
    restore_repository(target,role['projection'],control)
    print('restored',role['relative'],flush=True)
(base/'source-closure.json').write_text(json.dumps(source_closure(base/'source'),indent=2)+'\n')
