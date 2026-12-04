"""Own one fresh ten-case physical recovery; never release original Train claims."""
import argparse
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace
import uuid

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','runtime','cache'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--root-commit',required=True);a=p.parse_args()
    source=a.source_root.resolve(strict=True);sys.path[:0]=[str(source),str(source/'Scripts/StructTrain/AxoneTimeLearner')]
    from Scripts.StructTrain.AxoneTimeLearner import main_physical_recovery as r
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity,record
    need=r.need;need(socket.gethostname().upper()=='AQUA3060','server15_required')
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    data=r.DATA;attempt_id='physical-recovery-'+a.root_commit[:8]+'-01';output=data/'NativeChecks'/attempt_id
    control=Path(r'C:\Projects\nmsdk-axone-control')/(attempt_id+'-dispatch')
    need(not output.exists() and not control.exists() and not(data/'Seals'/attempt_id).exists(),'fresh_physical_recovery_attempt')
    control.mkdir();state=dict(kind='axone_main_physical_recovery_dispatch',schema_version=1,root_commit=a.root_commit,
        native_started=False,finished=False,complete=False,new_training=False,original_claims_released=False,
        independent_physical_audit_complete=False,classification_evaluated=False,scientific_verdict=None)
    def save():(control/'state.json').write_bytes((json.dumps(state,indent=2)+'\n').encode())
    save()
    try:
        recipe=r.read(source/r.PROTOCOL);pool=DiskCapacity(recipe['capacity_policy']['registry_directory'])
        ticket=pool.reserve(attempt_id,recipe['capacity_case_id'],a.root_commit,r.limits()['maximum_primary_bytes']+1024**3,str(uuid.uuid4()))
        state['capacity_ticket']=dict(path=str(ticket),**record(ticket));save()
        command=[sys.executable,'-I','-S','-B',str(source/r.SCRIPTS/'Run-Server15NativeGate.py'),
            '--source-root',str(source),'--runtime',str(a.runtime),'--cache',str(a.cache),'--protocol',str(source/r.PROTOCOL),
            '--data-root',str(data),'--output',str(output),'--archive-id',r.ARCHIVE,'--expected-root-commit',a.root_commit,
            '--partition','all','--wall-seconds','1800','--memory-bytes',str(2*1024**3),'--study-capacity-reservation',str(ticket)]
        (control/'request.json').write_bytes((json.dumps(dict(command=command,new_training=False),indent=2)+'\n').encode())
        state['native_started']=True;save()
        with(control/'stdout.log').open('xb')as stdout,(control/'stderr.log').open('xb')as stderr:
            q=subprocess.run(command,stdout=stdout,stderr=stderr,creationflags=0x08000000)
        state['native_gate_returncode']=q.returncode;save()
        need((output/'result.json').exists(),'physical_recovery_no_terminal_record_reservation_retained')
        seal=r.load_seal(source)
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=data,archive_id=r.ARCHIVE,attempt=output,role='native',seal_id=attempt_id,
                maximum_bytes=2*1024**3,maximum_files=20000))
            pointer=data/'Seals'/attempt_id/'pointer.archive.json'
            seal.verify(SimpleNamespace(data_root=data,archive_id=r.ARCHIVE,verify_pointer=pointer,maximum_bytes=2*1024**3,maximum_files=20000))
        archived=r.read(pointer);state['native_pointer']=dict(path=str(pointer),**record(pointer))
        state['quantity_commit']=pool.commit_closed(r.read(ticket)['token'],archived['total_bytes'],archived)
        state['native_checks_passed']=archived['status']['native_checks_passed'];state['complete']=q.returncode==0 and state['native_checks_passed'] is True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();print(json.dumps(state));return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
