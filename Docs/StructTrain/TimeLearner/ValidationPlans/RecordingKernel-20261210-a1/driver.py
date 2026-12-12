import os,sys,json,subprocess,re,shutil,threading,traceback
from pathlib import Path
actor=Path('/media/user/Data/TimeLearnerRefactor/operators/recording-dd2686d8-20261210-a1');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.validation import run_suite
base=actor.parent.parent;control=Path(__file__).resolve().parent;q=load(control/'request.json')
require(control==base/'controls'/q['job_id'] and file_record(Path(__file__))['sha256']==q['driver_sha256'],'kernel_driver_binding')
require(file_record(control/'suite.json')['sha256']==q['suite_sha256'],'kernel_suite_changed')
out=base/'readbacks'/q['job_id'];require(not out.exists(),'kernel_outputs_exist')
os.nice(10);os.sched_setaffinity(0,{sorted(os.sched_getaffinity(0))[-2]})
registry=Reservations.open_existing(base/'resource-reservations.sqlite3')
require(shutil.disk_usage(base).free>=16*1024**3+256*1024**2,'kernel_disk_admission')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((control,'read'),(actor,'read'),(out,'write'))],
    ttl_seconds=1800,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=256*1024**2))
end=threading.Event();errors=[];baseline=None
def write(name,value):
    with (out/name).open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
def units():
    raw=subprocess.check_output(['systemctl','--user','list-units','--all','--type=service','--plain','--no-legend'],text=True,timeout=15)
    return {line.split()[0] for line in raw.splitlines() if line.split() and re.fullmatch(r'timelearner-[0-9a-f-]{36}\.service',line.split()[0])}
def close_owned():
    rows=[]
    if baseline is None:return rows
    for unit in sorted(units()-baseline):
        def state():
            raw=subprocess.check_output(['systemctl','--user','show',unit,'--property=ExecStart,ControlGroup,ActiveState,SubState,MainPID,KillMode,Restart,InvocationID,Result'],text=True,timeout=15)
            return dict(line.split('=',1) for line in raw.splitlines() if '=' in line)
        value=state()
        if str(out/'tmp')+'/' not in value.get('ExecStart',''):continue
        require(value['KillMode']=='control-group' and value['Restart']=='no','kernel_own_service_policy_changed')
        if value.get('MainPID','0')!='0' or value.get('SubState') not in ('exited','dead','failed'):
            subprocess.run(['systemctl','--user','stop',unit],check=True,timeout=20);value=state()
        group=value.get('ControlGroup','')
        populated=False
        if group:
            require(group.startswith('/user.slice/') and '..' not in group.split('/'),'kernel_own_group_path')
            path=Path('/sys/fs/cgroup')/group.lstrip('/')
            if path.exists():populated='populated 1' in (path/'cgroup.events').read_text().splitlines()
        require(value.get('MainPID','0')=='0' and not populated,'kernel_owned_service_still_live')
        rows.append(dict(unit=unit,state=value,all_processes_closed=True,ownership='new unit ExecStart inside this exact owned TMPDIR'))
    return rows
def guard():
    while not end.wait(5):
        try:
            registry.heartbeat(lease['token'],ttl_seconds=1800)
            require(shutil.disk_usage(base).free>=16*1024**3 and _allocated_output_bytes(out)<=192*1024**2,'kernel_resource_budget')
        except BaseException as error:
            errors.append(str(error));close_owned()
            unit=Path(Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]).name
            subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit],check=True);return
try:
    out.mkdir();(out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp');os.environ['PYTHONDONTWRITEBYTECODE']='1';sys.dont_write_bytecode=True
    write('reservation.json',lease);before=_source_snapshot(actor,q['actor_commit']);baseline=units();thread=threading.Thread(target=guard,daemon=True);thread.start()
    result=run_suite(load(control/'suite.json'),{},out/'validation')
    require(_source_snapshot(actor,q['actor_commit'])==before,'kernel_source_changed')
    require(file_record(Path(__file__))['sha256']==q['driver_sha256'] and not errors,'kernel_driver_or_monitor_changed')
    require(result['execution']=='completed' and result['assertion_status']=='passed' and not any(result[k] for k in ('failures','errors','skipped')),'kernel_suite_failed')
    write('native-closures.json',close_owned())
    write('terminal.json',dict(kind='nmsdk_recording_actual_kernel_validation',schema_version=1,execution='completed',
        testsRun=result['executed_tests'],result=file_record(out/'validation/result.json'),
        no_neural_models_calculated=True,scientific_verdict=None,full_R1_R4_acceptance=False))
except BaseException as error:
    if out.exists():write('failure.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None))
    raise
finally:
    end.set()
    if 'thread' in globals():thread.join(timeout=15)
    rows=close_owned()
    if out.exists():write('final-native-closures.json',rows)
    own=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    if set(map(int,(own/'cgroup.procs').read_text().split()))=={os.getpid()}:
        registry.release(lease['token'],note='Owned kernel tests, exact temporary native units and synchronous CLI children closed')
