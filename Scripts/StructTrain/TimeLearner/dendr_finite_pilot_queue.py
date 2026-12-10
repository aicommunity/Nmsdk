"""Finite .14 management queue for two already declared Jump12 resource pilots.

No local scientific reader, model or build. No retries of model operations.
Only the named successor is launched, after kernel closure, successful source
publication, free existing reservations and its exact original preflight.
"""
import argparse
import json
from pathlib import Path
import subprocess
import time
import traceback

CURRENT='resource-pilot-classic-rs-c25pf-f20000-20261210-a1'
NEXT='resource-pilot-branch-rs-c25pf-f20000-20261210-a1'

# This complete program is syntax-checked before any SSH submission. A JSON
# payload supplies values; no textual replacement changes embedded programs.
REMOTE = r'''
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
base=Path('/home/user/dendr-timelearner2')
sys.path.insert(0,str(base/'sdk/historical-python-support-20261207-a1'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
job=payload['job'];assert job in (
 'resource-pilot-classic-rs-c25pf-f20000-20261210-a1',
 'finalize-resource-pilot-classic-rs-c25pf-f20000-20261210-a1',
 'resource-pilot-branch-rs-c25pf-f20000-20261210-a1',
 'finalize-resource-pilot-branch-rs-c25pf-f20000-20261210-a1')
preflight=payload.get('preflight',False);suffix='-preflight' if preflight else ''
control=base/'controls'/job;raw=(control/'request.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==payload['request_sha256'],'Declared queue packet changed'
q=json.loads(raw)
assert q['unit']=='dendr-timelearner2-'+job
unit=q['unit']+suffix+'.service';out=base/'readbacks'/(job+suffix)
def unit_state():
 r=subprocess.run(['systemctl','--user','show',unit,'-p','LoadState','-p','ActiveState','-p','MainPID'],capture_output=True,text=True)
 return dict(line.split('=',1) for line in r.stdout.splitlines() if '=' in line)
state=unit_state();live=int(state.get('MainPID','0'))>0 or state.get('ActiveState') in ('active','activating','deactivating')
terminal=out/'terminal.json'
if live:result=dict(state='live',unit=unit,handle=state)
elif terminal.exists():
 t=json.loads(terminal.read_bytes());assert t['execution']=='completed' and t['validity']=='valid',t
 if (out/'native-closures.json').exists():
  c=json.loads((out/'native-closures.json').read_bytes());assert c['all_processes_closed']
  assert all(inspect(Path(v['output'])/'process/contained')['all_processes_closed'] for v in c['cases'])
 if q['kind']=='dendr_timelearner2_resource_pilot' and not preflight:
  assert t['publication']['packing']['verification']['all_original_bytes_verified']
  assert t['publication']['restoration']['source_archive_modified'] is False
 result=dict(state='completed',unit=unit,handle=state,terminal=t)
elif out.exists():raise RuntimeError('Stopped queue phase without a valid terminal: '+str(out))
else:result=dict(state='not_started',unit=unit,handle=state)
if payload['action']=='start':
 assert result['state']=='not_started',result
 r=Reservations.read_snapshot(Path('/home/user/timelearner-refactor/resource-reservations.sqlite3'))
 if [v for v in r['leases'] if v['state']=='held']:
  print(json.dumps(dict(state='deferred_resources',unit=unit,reason='Main remains reserved')));sys.exit(0)
 primary=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
 is_finalizer=q['kind']=='dendr_timelearner2_Jump12_closed_pilot_finalizer'
 if is_finalizer:
  predecessor=base/'readbacks'/q['source_job_id'];t=json.loads((predecessor/'terminal.json').read_bytes())
  assert t['execution']=='completed' and t['validity']=='valid'
  c=json.loads((predecessor/'native-closures.json').read_bytes());assert c['all_processes_closed']
  assert all(inspect(Path(v['output'])/'process/contained')['all_processes_closed'] for v in c['cases'])
  worker='dendr_pilot_finalize.py';memory='8G';seconds=1800
 else:
  assert q['kind']=='dendr_timelearner2_resource_pilot' and q['schema_version']==3 and q['worker_host']=='Jump12'
  assert q['condition_id']=='dtl2_branch_span480_c25pf_rs_canonical_b2048_f'
  assert not (primary/'runs/study-control/scientific-intents'/(q['condition_id']+'-f20000.json')).exists()
  if not preflight:
   p=json.loads((base/'readbacks'/(job+'-preflight/terminal.json')).read_bytes())
   assert p['execution']=='completed' and p['validity']=='valid' and p['native_calls']==0
   assert p['job_sha256']==json.loads((control/'job.json').read_bytes())['sha256']
  assert shutil.disk_usage(base).free >=128*1024**3
  assert shutil.disk_usage(primary).free>=73*1024**3
  mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
  assert mem>=25*1024**3
  disk=Reservations.read_snapshot(Path('/home/user/timelearner-refactor/resource-reservations-disk2tb.sqlite3'))
  assert disk['available']['disk_bytes']>=9*1024**3
  worker='dendr_resource_pilot.py';memory='2G' if preflight else '8G';seconds=600 if preflight else 112000
 assert hashlib.sha256((control/worker).read_bytes()).hexdigest()==q['worker_sha256']
 for name,sha in q.get('files',{}).items():assert hashlib.sha256((control/name).read_bytes()).hexdigest()==sha,name
 args=['systemd-run','--user','--unit='+q['unit']+suffix,'--property=MemoryMax='+memory,
  '--property=MemorySwapMax=0','--property=TasksMax=256','--property=RuntimeMaxSec='+str(seconds),
  '--property=KillMode=control-group','/usr/bin/python3','-B',str(control/worker),str(control)]
 if preflight:args.append('--preflight')
 p=subprocess.run(args,capture_output=True,text=True);assert p.returncode==0,(p.returncode,p.stdout,p.stderr)
 result=dict(state='submitted',unit=unit,submission_stderr=p.stderr)
print(json.dumps(result))
'''


def call(job, requests, action='observe', preflight=False):
    payload=dict(job=job,action=action,preflight=preflight,request_sha256=requests[job])
    code='import json\npayload=json.loads('+repr(json.dumps(payload))+')\n'+REMOTE
    compile(code,'finite-queue-remote','exec')
    r=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8',
        'user@10.245.1.12','python3','-B','-'],input=code.encode(),capture_output=True,timeout=60,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode==255:raise ConnectionError(r.stderr.decode(errors='replace'))
    if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace'))
    return json.loads(r.stdout)


def run(output, declaration):
    requests=json.loads(declaration.read_bytes())['requests']
    assert set(requests)=={CURRENT,'finalize-'+CURRENT,NEXT,'finalize-'+NEXT}
    output.mkdir();lock=output/'owner.json'
    lock.write_text(json.dumps(dict(pid=__import__('os').getpid(),started_unix=time.time(),
        maximum_wall_seconds=48*3600,scientific_operations_retried=False)))
    steps=[(CURRENT,False,False),('finalize-'+CURRENT,False,True),
        (NEXT,True,True),(NEXT,False,True),('finalize-'+NEXT,False,True)]
    deadline=time.monotonic()+48*3600;log=output/'events.jsonl';last=None
    def event(value):
        with log.open('a',encoding='utf8') as stream:stream.write(json.dumps(dict(unix=time.time(),**value))+'\n')
    try:
        for job,preflight,may_start in steps:
            while True:
                if (output/'STOP').exists():
                    event(dict(state='stopped_before_next_submission',job=job));return
                assert time.monotonic()<deadline,'Finite queue wall budget exhausted'
                try:r=call(job,requests,preflight=preflight)
                except (subprocess.TimeoutExpired,ConnectionError) as e:
                    event(dict(state='observation_unavailable',job=job,error=repr(e)));time.sleep(30);continue
                identity=(job,preflight,r['state'],r.get('handle',{}).get('MainPID'))
                if identity!=last:event(dict(job=job,preflight=preflight,**r));last=identity
                if r['state']=='completed':break
                if r['state']=='not_started':
                    assert may_start,'Running predecessor was never started; no replacement allowed'
                    event(dict(job=job,preflight=preflight,**call(job,requests,'start',preflight)))
                time.sleep(30)
        (output/'terminal.json').write_text(json.dumps(dict(execution='completed',validity='valid',
            declared_successor=NEXT,all_phases_closed=True,scientific_operations_retried=False,scientific_verdict=None),indent=2))
    except BaseException as e:
        (output/'failure.json').write_text(json.dumps(dict(error=repr(e),traceback=traceback.format_exc(),
            automatic_native_retry=False,scientific_verdict=None),indent=2));raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    p.add_argument('declaration',type=Path);a=p.parse_args();run(a.output,a.declaration)
