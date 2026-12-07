from pathlib import Path
import datetime,hashlib,importlib.util,json,shutil,sys
b=Path('C:/Projects/TimeLearnerWorker')
sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py'
assert hashlib.sha256(observer.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,observer);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();r=dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scopes={})
for name,taskname in [('dimension-lifecycle-native-dn31','TimeLearner-Dimension-lifecycle-native-dn31'),
                      ('classic-third-pulse-sensitivity-dn32','TimeLearner-Classic-third-pulse-sensitivity-dn32'),
                      ('heldout-report-isolated-dm5','TimeLearner-Heldout-report-isolated-dm5'),
                      ('heldout-cache-archive-dm10','TimeLearner-Heldout-cache-archive-dm10'),
                      ('dimension-lifecycle-native-dn2','TimeLearner-Dimension-lifecycle-native-dn2'),
                      ('classic-third-pulse-sensitivity-dn7','TimeLearner-Classic-third-pulse-sensitivity-dn7'),
                      ('heldout-cache-validated-archive-dn10','TimeLearner-Heldout-cache-validated-archive-dn10'),
                      ('dimension-lifecycle-native-dn12','TimeLearner-Dimension-lifecycle-native-dn12'),
                      ('classic-third-pulse-sensitivity-dn13','TimeLearner-Classic-third-pulse-sensitivity-dn13'),
                      ('heldout-cache-validated-archive-dn18','TimeLearner-Heldout-cache-validated-archive-dn18'),
                      ('dimension-lifecycle-native-dn22','TimeLearner-Dimension-lifecycle-native-dn22'),
                      ('classic-third-pulse-sensitivity-dn23','TimeLearner-Classic-third-pulse-sensitivity-dn23')]:
    c=b/'controls'/name;d=dict(task=task(taskname),files={},owners=[])
    for leaf in ['owner.json','terminal.json','exception.json','waiting.json','install-result.json',
                 'render-process-result.json','report-result.json','render-exception.json',
                 'pack-process-result.json','package-result.json','capacity.json','prepared.json','validation.json']:
        p=c/leaf
        if p.is_file():
            value=json.loads(p.read_bytes());d['files'][leaf]=value
            if leaf=='owner.json':d['controller_live']=live(api,k,value)
    for p in c.rglob('owned-process.json'):
        value=json.loads(p.read_bytes());d['owners'].append(dict(path=str(p),owner=value,live=live(api,k,value)))
    r['scopes'][name]=d
cache=b/'report-cache/Classic-policy4-heldout-eight-dm5'
r['cache_png_files']=len(list(cache.rglob('*.png'))) if cache.exists() else 0
r['cache_bytes']=sum(p.stat().st_size for p in cache.rglob('*')if p.is_file()) if cache.exists() else 0
r['free_bytes']=shutil.disk_usage(b).free

r['native_jobs']={}
for name in ['native-dimension-lifecycle-closure-dn31','classic-policy4-third-pulse-eight-dn32']:
    out=b/'jobs'/name;row=dict(exists=out.exists(),files={},owners=[])
    for leaf in ['terminal.json','exception.json','gate-result.json','process-result.json']:
        p=out/leaf
        if p.is_file():row['files'][leaf]=json.loads(p.read_bytes())
    for p in out.rglob('owned-process.json'):
        value=json.loads(p.read_bytes());row['owners'].append(dict(path=str(p),owner=value,live=live(api,k,value)))
    r['native_jobs'][name]=row

r['public_pack_error_tail']={}
for name in ['heldout-cache-validated-archive-dn10','heldout-cache-validated-archive-dn18']:
    root=b/'controls'/name
    if (root/'exception.json').exists():
        p=root/'pack-process/stderr.log'
        if p.exists():r['public_pack_error_tail'][name]=p.read_bytes()[-3500:].decode(errors='replace')
print(json.dumps(r))
