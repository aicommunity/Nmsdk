"""Read the ten already closed g01 cases once with the actual frozen CLI."""
import json,os,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
QUAL=CTL/'reader-cli249-source-qualification-01';SOURCE=QUAL/'source';OUT=CTL/'reader-cli249-g01-owner-01'
assert not OUT.exists();OUT.mkdir();sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
state=dict(kind='axone_closed_g01_recovered_frozen_reader_owner',finished=False,complete=False,models_executed=False,training_repeated=False,Native_repeated=False)
def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    proof=read(QUAL/'result.json');assert proof['finished']is True and proof['complete']is True and proof['tests_passed']==8 and proof['compiled_source_unchanged']is True
    state['producer_source_commit']=proof['producer_source_commit'];state['phase']='first_full_numeric_reading_of_saved_g01';save()
    args=['--contract-directory',r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-b80d969b-g01-n14-01',
        '--output',str(CTL/'reader-cli249-g01-finalizer-02'),'--predecessor',str(CTL/'qualified-science235-g01-finalizer-01/result.json'),
        '--producer-source-commit',proof['producer_source_commit']]
    with OwnedWorker(python=sys.executable,entry=SOURCE/'Finalize-Server15PeerMainGroupRecovered.py',arguments=args,
        output=DATA/'Reviews/reader-cli249-g01-finalizer-02-job',memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=145800)as worker:job=worker.wait()
    state['finalizer_owned_job']=job;save();actual=read(CTL/'reader-cli249-g01-finalizer-02/result.json')
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False and actual['complete']is True
    state.update(complete=True,phase='closed_ten_full_numeric_readers_complete_queue_handoff_still_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
