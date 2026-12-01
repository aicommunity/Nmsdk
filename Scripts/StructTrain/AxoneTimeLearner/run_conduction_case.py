"""One group-owned P1 numerical condition; retain failed closed captures."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner import conduction_execution as x
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import record,write

def run(a):
    c=x.context(a);h=x.h;r=x.r;limits=c.config['execution_limits']
    h.need(a.native_group_ticket is not None and a.capacity_reservation is not None,'conduction_group_only_dispatch')
    runtime=a.runtime.resolve(strict=True);cache=a.cache.resolve(strict=True)
    attempt=c.data/'NativeChecks'/c.attempt;out=c.data/'Experiments'/('dispatch-'+c.attempt)
    h.need(not attempt.exists() and not out.exists() and not (c.data/'Seals'/c.attempt).exists(),'conduction_primary_no_retry')
    claim=x.claim(c,a.root_commit)
    ticket_path=a.capacity_reservation.resolve(strict=True)
    admitted=c.pool.admit(ticket_path,case_id=c.config['id'],root_commit=a.root_commit,storage_id=h.ARCHIVE,
        minimum_bytes=limits['maximum_primary_bytes']+x.GIB)
    h.need(admitted['ticket']['attempt_id']==c.attempt,'conduction_reserved_attempt_changed')
    h.need(shutil.disk_usage(c.data).free>=limits['minimum_free_bytes']+limits['maximum_primary_bytes']+x.GIB,
        'conduction_case_free_disk')
    out.mkdir();state=dict(kind='axone_conduction_case_dispatch',schema_version=1,condition_id=c.config['id'],
        root_commit=a.root_commit,attempt_id=c.attempt,complete=False,finished=False,native_checks_passed=False,
        native_process_closure_verified=False,primary_claim=record(claim),capacity_ticket=record(ticket_path))
    def save():write(out/'state.json',state,replace=True)
    try:
        args=[sys.executable,'-I','-S','-B',str(c.source/(h.SCRIPTS+'Run-Server15NativeGate.py')),
            '--source-root',str(c.source),'--runtime',str(runtime),'--cache',str(cache),'--protocol',str(c.source/r.PROTOCOL),
            '--data-root',str(c.data),'--output',str(attempt),'--archive-id',h.ARCHIVE,'--expected-root-commit',a.root_commit,
            '--partition','all','--case-id',r.e.PREFIX+c.config['id'],'--wall-seconds',str(limits['maximum_wall_seconds']),
            '--memory-bytes',str(limits['maximum_memory_bytes']),'--main-condition',str(c.source/c.index['configurations'][c.config['id']]['workspace_path']),
            '--capacity-reservation',str(ticket_path),'--native-group-ticket',str(a.native_group_ticket.resolve(strict=True))]
        write(out/'request.json',dict(arguments=args,limits=limits));save()
        with (out/'stdout.log').open('xb') as stdout,(out/'stderr.log').open('xb') as stderr:
            q=subprocess.run(args,stdout=stdout,stderr=stderr,env=c.env,creationflags=0x08000000)
        state['supervisor_returncode']=q.returncode
        h.need((attempt/'result.json').is_file(),'conduction_no_terminal_capture_reservation_retained')
        with redirect_stdout(io.StringIO()):
            c.seal.seal(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,attempt=attempt,role='native',seal_id=c.attempt,
                maximum_bytes=64*x.GIB,maximum_files=1000000))
            pointer=c.data/'Seals'/c.attempt/'pointer.archive.json'
            c.seal.verify(SimpleNamespace(data_root=c.data,archive_id=h.ARCHIVE,verify_pointer=pointer,maximum_bytes=64*x.GIB,maximum_files=1000000))
        p=h.read(pointer);account=c.pool.commit_closed(admitted['ticket']['token'],p['total_bytes'],p)
        state.update(complete=True,native_process_closure_verified=p['status']['process_closure']=='bound_windows_job_closed',
            native_pointer=record(pointer),native_checks_passed=p['status']['native_checks_passed'],quantity_commit=account)
        h.need(not account['over_capacity'] and not account['exceeded_reservation'],'conduction_case_quantity_overrun')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return state

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','data-root','runtime','cache','native-group-ticket','capacity-reservation'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--condition-id',required=True)
    v=run(p.parse_args());print(json.dumps({k:v.get(k) for k in ('complete','native_checks_passed','error')}))
    return 0 if v['complete'] and v['native_checks_passed'] is True and not v.get('error') else 1
if __name__=='__main__':raise SystemExit(main())
