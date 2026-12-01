"""One actual M4 control with its own native archive and permanent disk debit."""
import argparse
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from main_capacity import DiskCapacity
from windows_group_reservation import load,need,write,record


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--request',type=Path,required=True)
    parser.add_argument('--native-group-ticket',type=Path); args=parser.parse_args()
    request_path=args.request.resolve(strict=True); request=load(request_path)
    need(request['kind']=='axone_native_group_control_slot_request' and request['schema_version']==1,
         'group_control_slot_request')
    source=Path(request['source_root']).resolve(strict=True); data=Path(request['data_root']).resolve(strict=True)
    protocol=source/request['protocol_workspace_path']; recipe=load(protocol); limits=recipe['execution_limits']
    need(recipe['protocol_id']=='P5-local-m4-observer-control-v3' and
         request['selected_test_id']==recipe['expected_test_ids'][0],'group_control_slot_protocol')
    attempt=data/'NativeChecks'/request['attempt_id']; need(not attempt.exists(),'group_control_slot_no_retry')
    pool=DiskCapacity(recipe['capacity_policy']['registry_directory']); capacity_path=Path(request['capacity_ticket']).resolve(strict=True)
    capacity=pool.admit(capacity_path,case_id='native_group_m4_control',root_commit=request['root_commit'],
        storage_id=request['archive_id'],minimum_bytes=limits['maximum_primary_bytes']+1024**3)
    producer=source/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py'
    spec=importlib.util.spec_from_file_location('native_control_slot_sealer',producer)
    seal=importlib.util.module_from_spec(spec); spec.loader.exec_module(seal)
    state={'kind':'axone_native_group_control_slot_result','schema_version':1,'complete':False,'native_checks_passed':False,
           'attempt_id':request['attempt_id'],'request':record(request_path),'native_process_started':None,'scientific_verdict':None}
    try:
        environment=dict(os.environ,GIT_OPTIONAL_LOCKS='0')
        environment['PATH']=request['git_directory']+os.pathsep+environment.get('PATH','')
        command=[sys.executable,'-I','-S','-B',str(source/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'),
            '--source-root',str(source),'--runtime',request['runtime'],'--cache',request['cache'],
            '--protocol',str(protocol),'--data-root',str(data),'--output',str(attempt),'--archive-id',request['archive_id'],
            '--expected-root-commit',request['root_commit'],'--partition','all','--case-id',request['selected_test_id'],
            '--wall-seconds',str(limits['maximum_wall_seconds']),'--memory-bytes',str(limits['maximum_memory_bytes']),
            '--study-capacity-reservation',str(capacity_path)]
        if args.native_group_ticket is not None:
            command+=['--native-group-ticket',str(args.native_group_ticket.resolve(strict=True))]
        write(Path('native-command.json'),{'arguments':command})
        completed=subprocess.run(command,env=environment,creationflags=subprocess.CREATE_NO_WINDOW)
        state['native_controller_returncode']=completed.returncode
        need((attempt/'result.json').exists(),'group_control_slot_native_terminal_missing')
        process=attempt/'native-gate/process/result.json'
        state['native_process_started']=load(process).get('child_resumed') is True if process.exists() else False
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=data,archive_id=request['archive_id'],attempt=attempt,role='native',
                seal_id=request['attempt_id'],maximum_bytes=8*1024**3,maximum_files=20000))
            pointer=data/'Seals'/request['attempt_id']/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=data,archive_id=request['archive_id'],verify_pointer=pointer,
                maximum_bytes=8*1024**3,maximum_files=20000))
        raw=load(pointer); debit=pool.commit_closed(capacity['ticket']['token'],raw['total_bytes'],raw)
        state.update(complete=True,native_checks_passed=raw['status']['native_checks_passed'],native_pointer=record(pointer),
                     quantity_commit=debit)
    except Exception: state['error']=traceback.format_exc()
    write(Path('slot-result.json'),state)
    print(json.dumps({k:state.get(k) for k in ('attempt_id','complete','native_checks_passed','error')}))
    return 0 if state['complete'] and state['native_checks_passed'] is True else 1


if __name__=='__main__': raise SystemExit(main())
