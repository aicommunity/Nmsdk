"""Bound and account the registered P1 reader; no native model execution."""
from __future__ import annotations
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sys
import time
import uuid

CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
NATIVE=CTL/'node-conduction-190-dispatch-01/source/Scripts/StructTrain/AxoneTimeLearner'
READER=CTL/'node-conduction-190-first-readers-03/source/Scripts/StructTrain/AxoneTimeLearner'
ANALYSIS_ROOT='a3d4a8366c637e1d8c81df0806b03cc804af6aa4'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--groups',nargs='+',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--analysis-number',type=int,default=1)
    p.add_argument('--reader-profile',type=Path,help='Published auxiliary reader registration, independent of native actor')
    a=p.parse_args();reader=READER;analysis_root=ANALYSIS_ROOT
    if a.reader_profile is not None:
        profile=json.loads(a.reader_profile.read_bytes())
        if profile.get('kind')!='axone_node_conduction_reader_registration' or profile.get('schema_version')!=1:
            raise RuntimeError('node_p1_reader_owner_profile_schema')
        reader=Path(profile['directory']).resolve(strict=True);analysis_root=profile['root_commit']
        if not reader.is_relative_to(CTL) or not re.fullmatch('[0-9a-f]{40}',analysis_root):
            raise RuntimeError('node_p1_reader_owner_profile_scope')
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('node_p1_reader_owner_server15')
    if not 1<=a.analysis_number<=99 or len(a.groups)!=len(set(a.groups)) or not 1<=len(a.groups)<=2 or not all(re.fullmatch('p1-node-b[0-9]{3}',g) for g in a.groups):raise RuntimeError('node_p1_reader_owner_finite_scope')
    sys.dont_write_bytecode=True;sys.path[:0]=[str(NATIVE),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    git=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd')
    os.environ['PATH']=str(git)+os.pathsep+os.environ.get('PATH','')
    import node_conduction_execution as x
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.run_main_matrix_case import tree_bytes
    spec=importlib.util.spec_from_file_location('p1_reader_owner_seal',reader/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    data,_,_=seal.root_identity(DATA,x.ARCHIVE);out=a.output.resolve()
    x.need(not out.exists() and out.is_relative_to(CTL),'node_p1_reader_owner_fresh_output');out.mkdir()
    pool=DiskCapacity(CTL/'node-conduction-primary-capacity-v1');state=dict(kind='axone_node_conduction_reader_owner',schema_version=1,
        finished=False,complete=False,models_executed=False,analysis_producer_root=analysis_root,cases=[])
    for group_id in a.groups:
        group=x.read(data/'Dispatch/P1/node-envelope-v1'/group_id/'group.json')
        label=group_id+'-analysis-'+str(a.analysis_number).zfill(2);output=data/'Experiments'/label
        x.need(not output.exists() and not (data/'Seals'/label).exists(),'node_p1_reader_owner_no_output_overwrite')
        if a.analysis_number>1:
            previous=x.read(data/'Seals'/(group_id+'-analysis-'+str(a.analysis_number-1).zfill(2))/'pointer.archive.json')
            x.need(previous['status']['analysis_complete'] is False,'node_p1_reader_owner_retry_requires_negative_reader')
        ticket=pool.reserve(label,group_id.replace('-','_')+'_reader',x.ROOT,256*1024**2,str(uuid.uuid4()),purpose='analysis')
        with OwnedWorker(python=sys.executable,entry=reader/'Finalize-Server15NodeConduction.py',
            arguments=['--group-id',group_id,'--analysis-producer-root',analysis_root,'--output',str(output)],
            output=data/'Reviews'/(label+'-job'),memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=14400) as worker:
            stop=None
            while True:
                if tree_bytes([output])>=252*1024**2:stop='reader_output_limit'
                elif shutil.disk_usage(data).free<64*1024**3:stop='reader_disk_limit'
                job=worker.cancel() if stop else worker.poll()
                if job is not None:break
                time.sleep(.25)
        x.need(job['all_processes_closed'] is True,'node_p1_reader_owner_closure_unknown')
        with contextlib.redirect_stdout(io.StringIO()):
            seal.seal(argparse.Namespace(data_root=data,archive_id=x.ARCHIVE,attempt=output,role='analysis',seal_id=label,maximum_bytes=256*1024**2,maximum_files=30000))
            pointer=data/'Seals'/label/'pointer.archive.json'
            seal.verify(argparse.Namespace(data_root=data,archive_id=x.ARCHIVE,verify_pointer=pointer,maximum_bytes=256*1024**2,maximum_files=30000))
        debit=pool.commit_analysis_closed(x.read(ticket)['token'],x.read(pointer),job);proof=x.read(output/'result.json')
        row=dict(group_id=group_id,owned_job=job,analysis_pointer=str(pointer),analysis_complete=proof['analysis_complete'],
            accepted_conditions=proof.get('accepted_conditions'),failed_cases=proof.get('failed_cases'),error=proof.get('error'),quantity_commit=debit)
        if proof.get('group_pointer'):
            gp=Path(proof['group_pointer']);meta=x.reference(data,group['metadata_ticket']);token=x.read(meta)['token']
            with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=x.ARCHIVE,verify_pointer=gp,maximum_bytes=4*1024**3,maximum_files=30000))
            with pool.transaction() as db:allocation=db.execute('SELECT state,closure_record FROM allocations WHERE token=?',(token,)).fetchone()
            if allocation['state']=='reserved':row['metadata_finalization_quantity_commit']=pool.commit_analysis_closed(token,x.read(gp),job)
            else:x.need(allocation['state']=='committed' and json.loads(allocation['closure_record'])['analysis_pointer']==x.read(gp),
                'node_p1_reader_owner_metadata_debit_changed')
        state['cases'].append(row);x.write(out/(group_id+'.json'),row)
        print(json.dumps(dict(group=group_id,accepted=proof.get('accepted_conditions'),complete=proof['analysis_complete'],error=proof.get('error'),
            failure_reasons=sorted({v['error'].strip().splitlines()[-1] for v in proof.get('failed_cases',[])}))),flush=True)
    state.update(finished=True,complete=all(v['analysis_complete'] for v in state['cases']));x.write(out/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
