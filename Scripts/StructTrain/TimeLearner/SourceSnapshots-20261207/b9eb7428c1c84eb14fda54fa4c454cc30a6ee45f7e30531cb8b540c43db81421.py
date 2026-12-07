from tl_data4_ops_20261206 import *
import time
major={(17,'current-legacy-space-a1'),(17,'extra-frozen-log-groups-a1'),(17,'frozen-Git-pack-copies-a1'),(14,'windows-result-pack-a1'),(4,'linux-result-pack-a1'),(11,'elder-result-pack-a4')}
previous=None
for i in range(31):
 q=subprocess.run([sys.executable,'-B',str(T/'tl_data4_compact_all_work_progress_20261206.py')],capture_output=True,timeout=100);assert q.returncode==0,q.stderr.decode(errors='replace')
 rows=json.loads((T/'tl-data4-compact-all-work-progress-20261206.json').read_bytes());compact=[];events=[]
 for row in rows:
  h=row['host']
  if row.get('error'):events.append(dict(host=h,error=row['error']));continue
  for role,state in row['items'].items():
   if 'progress.json'in state:compact.append([h,role,state['progress.json'].get('cases_completed'),state['progress.json'].get('cases_total')])
   if 'failure.json'in state and 'loose-files-and-root-metadata-a1'not in role:events.append(dict(host=h,role=role,failure=state['failure.json']))
   if(h,role)in major and 'result.json'in state:events.append(dict(host=h,role=role,completed=state['result.json']))
 if compact!=previous:print(json.dumps(dict(progress=compact,major_events=events)),flush=True);previous=compact
 if events:print('NEW_COMPLETION_OR_FAILURE_REQUIRES_REVIEW',flush=True);break
 time.sleep(30)
