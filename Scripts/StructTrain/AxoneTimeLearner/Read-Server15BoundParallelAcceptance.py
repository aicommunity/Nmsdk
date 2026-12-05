"""Read both actual accepted parallel groups and their real quantity ledger."""
import argparse,contextlib,hashlib,importlib.util,io,json,os,socket,sys
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060' and not a.output.exists()
    sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    adapter=CTL/'bound-parallel-220-readers-01/Seal-Server15Attempt.py'
    spec=importlib.util.spec_from_file_location('bound_parallel_final_seal',adapter);seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    rows=[]
    for tag in('n08','n14'):
        owner=CTL/('bound-parallel-220-owner-'+tag+'-01/result.json');value=read(owner);job=value['reader_owned_job']
        assert value['finished'] and value['complete'] and value['parallel_windows']==90 and value['serial_windows']==9
        assert value['common_native_overlap_seconds']>0 and value['all_native_and_outer_jobs_closed'] and value['temporary_archive_drive_released']
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
        assert job['all_processes_closed'] and not job['descendants_terminated']
        pointer=Path(value['summary_pointer']['path']);assert record(pointer)==value['summary_pointer']
        with contextlib.redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=2**30,maximum_files=2000))
        report=read(DATA/read(pointer)['attempt_relative']/'result.json')
        assert report['analysis_complete'] and len(report['rows'])==10 and report['samples_per_window']==30001
        rows.append(dict(node=tag,parallel_workers=10,parallel_windows=90,serial_windows=9,samples_per_window=30001,
            common_native_overlap_seconds=value['common_native_overlap_seconds'],owner=record(owner),
            summary_pointer=record(pointer),reader_owned_job=job))
    pool=DiskCapacity(CTL/'bound-runtime-control-primary-capacity-v1')
    with pool.transaction()as db:
        values=db.execute('SELECT attempt_id,state,actual FROM allocations').fetchall();quantities=pool.quantities(db)
        assert len(values)==50 and all(row['state']=='committed'for row in values) and quantities['reserved_bytes']==0
        accounting={row['attempt_id']:row['actual']for row in values}
    result=dict(kind='axone_bound_parallel_control_independent_acceptance',complete=True,
        compiled_root_commit='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e',models_executed_by_reader=False,
        parallel_profile_qualified=True,scientific_matrix_executed=False,distributed_scientific_dispatch_implemented=False,
        parallel_windows=180,samples_per_window=30001,nodes=rows,capacity_quantities=quantities,accounted_outputs=accounting,
        native_repeated=False,training_repeated=False,archive_adapter=record(adapter))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x')as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(dict(complete=True,parallel_windows=180,accounted_outputs=len(values),reserved_bytes=quantities['reserved_bytes'])))
if __name__=='__main__':main()
