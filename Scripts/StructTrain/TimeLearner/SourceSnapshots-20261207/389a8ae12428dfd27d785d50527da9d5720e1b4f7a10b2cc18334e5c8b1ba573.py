from pathlib import Path
import datetime, json, sys
b = Path('C:/Projects/TimeLearnerWorker')
sys.path.insert(0, str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'))
sys.dont_write_bytecode = True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel, live, task
api, kernel = _kernel()
c = b/'controls/heldout-report-isolated-dm5'
r = dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         task=task('TimeLearner-Heldout-report-isolated-dm5'), files={}, owners=[])
for name in ('owner.json','terminal.json','exception.json','install-result.json',
             'render-process-result.json','report-result.json','render-exception.json',
             'resolved-packages.json','plotting-runtime.json','pip-bootstrap-pin.json'):
    p = c/name
    if p.is_file():
        value = json.loads(p.read_bytes())
        r['files'][name] = value
        if name == 'owner.json':
            r['controller_live'] = live(api, kernel, value)
for p in c.rglob('owned-process.json'):
    value = json.loads(p.read_bytes())
    r['owners'].append(dict(path=str(p), owner=value, live=live(api, kernel, value)))
cache = b/'report-cache/Classic-policy4-heldout-eight-dm5'
r['cache_exists'] = cache.exists()
r['cache_files'] = sum(p.is_file() for p in cache.rglob('*')) if cache.exists() else 0
r['png_files'] = len(list(cache.rglob('*.png'))) if cache.exists() else 0

if (c/'exception.json').exists():
    r['public_error_tail']={}
    for p in c.rglob('stderr.log'):
        r['public_error_tail'][str(p.relative_to(c))]=p.read_bytes()[-2500:].decode(errors='replace')
print(json.dumps(r))
