"""Finite metadata-only selection; never executes a model or retries science."""
import sys,subprocess,time,json,os
from pathlib import Path
sys.dont_write_bytecode=True
W=Path(__file__).parent;limit=json.loads((W/'start.json').read_bytes())['stop_new_operations_unix']-7200;target=W/'selection-watch-progress.json'
while time.time()<limit:
 p=subprocess.run([sys.executable,'-B',str(W/'prepare-selected-search.py')],capture_output=True,text=True,timeout=120,creationflags=0x08000000)
 value=dict(recorded_unix=time.time(),returncode=p.returncode,output=p.stdout,error=p.stderr,scientific_DATA_decoders=0,Native_calls=0)
 tmp=target.with_suffix('.pending.json');tmp.write_bytes((json.dumps(value,indent=2)+'\n').encode());os.replace(tmp,target)
 if p.returncode:raise RuntimeError('metadata_selection_failed_without_scientific_retry:'+p.stderr)
 branch=next(r for r in json.loads(p.stdout) if r['topology']=='branch')
 if branch['status'] in ('three_search_cases_prepared_not_launched','no_four_reference_condition'):break
 time.sleep(30)
else:raise TimeoutError('global_selection_headroom_exhausted_no_model_launched')
