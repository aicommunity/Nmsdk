"""Read and seal250 captured direct cases plus10 explicitly uncertain composites."""
import argparse,contextlib,importlib.util,io,json,os,re,socket,subprocess,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import distributed_main_completion as c
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
INPUT_ROOT='2d04f864c50668c291dc60a165a0fe94d2f7835a'

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--producer-root',required=True);a=p.parse_args()
    c.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060'and re.fullmatch('[0-9a-f]{40}',a.producer_root),'actual_authority_and_published_reader')
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');out=a.output.resolve();c.need(out.parent==data/'Experiments'and not out.exists(),'fresh_catalog_output')
    # This gate precedes every output, allocation and primary-data traversal.
    c.prerequisites()
    os.environ['PATH']=str(Path(GIT).parent)+';'+os.environ.get('PATH','')
    sdk=c.SDKS/c.MAIN[:8];sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    adapter_path=c.CTL/'qualified-science234-source-01/Seal-Server15Attempt.py'
    for root,name,path in [(INPUT_ROOT,'Seal-Server15Attempt.py',adapter_path),
        *[(a.producer_root,n,Path(__file__).with_name(n))for n in ('distributed_main_completion.py','Read-Server15DistributedMainCompletion.py','Seal-Server15Attempt.py')]]:
        published=subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner','show',root+':Scripts/StructTrain/AxoneTimeLearner/'+name],creationflags=0x08000000)
        c.need(path.read_bytes().replace(b'\r\n',b'\n')==published,'actual_published_source:'+name)
    input_adapter=load('distributed_catalog_input_adapter',adapter_path);output_adapter=load('distributed_catalog_output_adapter',Path(__file__).with_name('Seal-Server15Attempt.py'))
    input_adapter.root_identity(data,c.ARCHIVE)
    registry=c.CTL/'distributed-main-completion-capacity-v1'
    pool=DiskCapacity(registry)if registry.exists()else DiskCapacity.create(registry,data,c.ARCHIVE,'CC129017',128*1024**2)
    ticket=pool.reserve(out.name,'distributed_main_completion',a.producer_root,32*1024**2,str(uuid.uuid4()),purpose='analysis')
    value=c.collect(data,input_adapter);value.update(reader_producer_root=a.producer_root,
        reader_canonical_lf_sha256=c.sha(Path(c.__file__).read_bytes().replace(b'\r\n',b'\n')),
        input_archive_adapter=dict(path=str(adapter_path),producer_root=INPUT_ROOT,**c.record(adapter_path)))
    c.inventory(value);out.mkdir();(out/'result.json').write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    with contextlib.redirect_stdout(io.StringIO()):output_adapter.seal(argparse.Namespace(data_root=data,archive_id=c.ARCHIVE,attempt=out,
        role='analysis',seal_id=out.name,maximum_bytes=32*1024**2,maximum_files=100))
    pointer_path=data/'Seals'/out.name/'pointer.archive.json'
    with contextlib.redirect_stdout(io.StringIO()):output_adapter.verify(argparse.Namespace(data_root=data,archive_id=c.ARCHIVE,verify_pointer=pointer_path,maximum_bytes=32*1024**2,maximum_files=100))
    # The outer owner accounts this analysis allocation after its real Job closes.
    print(json.dumps(dict(analysis_complete=True,cases=260,original_runtime_uncertainty_preserved=True,capacity_ticket=str(ticket),pointer=str(pointer_path))))
    return 0

if __name__=='__main__':raise SystemExit(main())
