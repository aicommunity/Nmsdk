from pathlib import Path
import datetime,json,shutil,sys
b=Path('C:/Projects/TimeLearnerWorker')
sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();r=dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scopes={})
for name,taskname in [('heldout-report-isolated-dm5','TimeLearner-Heldout-report-isolated-dm5'),
                      ('heldout-cache-archive-dm10','TimeLearner-Heldout-cache-archive-dm10')]:
    c=b/'controls'/name;d=dict(task=task(taskname),files={},owners=[])
    for leaf in ['owner.json','terminal.json','exception.json','waiting.json','install-result.json',
                 'render-process-result.json','report-result.json','render-exception.json',
                 'pack-process-result.json','package-result.json']:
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
print(json.dumps(r))
