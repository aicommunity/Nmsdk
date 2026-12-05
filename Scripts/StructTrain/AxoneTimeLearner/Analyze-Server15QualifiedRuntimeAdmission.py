"""Independently verify 11 real control outputs and their full sample readers."""
import argparse,importlib.util,os,socket,sys,traceback
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_runtime_control as c
import qualified_axone_runtime as q
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--contract-directory',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    c.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','numerical_reader_authority')
    index=c.read(a.contract_directory/'index.json');node=index['execution_node'];profile=index['runtime_profile'];root=index['compiled_root_commit']
    q.metadata_label(profile,node);sys.path.insert(0,str(Path(r'C:\Projects\nmsdk-axone-sdks')/root[:8]))
    os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
    spec=importlib.util.spec_from_file_location('numerical_admission_seal',Path(__file__).parent/'Seal-Server15Attempt.py')
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal);seal.root_identity(DATA,c.ARCHIVE)
    out=a.output.resolve();c.need(out.is_relative_to(DATA/'Experiments')and not out.exists(),'numerical_reader_fresh_output');out.mkdir()
    final=dict(kind='axone_qualified_runtime_numerical_admission',schema_version=1,analysis_complete=False,model_executed=False,
        scientific_matrix_executed=False,compiled_root_commit=root,execution_node=node)
    try:
        def ref(path):return dict(archive_relative=path.relative_to(DATA).as_posix(),**q.record(path))
        roles=['serial']+['p'+str(i).zfill(2)for i in range(10)];cases=[];starts=[];ends=[]
        for role in roles:
            contract=c.read(a.contract_directory/(role+'.json'));c.validate(contract,node)
            c.need(q.record(a.contract_directory/(role+'.json'))==index['contracts'][role],'numerical_reader_contract')
            label=c.label(profile,node,role);native=DATA/'Seals'/label/'pointer.archive.json';analysis=DATA/'Seals'/(label+'-analysis-01')/'pointer.archive.json'
            cases.append(dict(role='serial'if role=='serial'else'parallel',native_pointer=ref(native),analysis_pointer=ref(analysis)))
            if role!='serial':
                process=c.read(q.member(DATA,c.read(native)['attempt_relative'])/'native-gate/process/result.json')
                starts.append(int(process['process_times']['creation_filetime']));ends.append(int(process['process_times']['exit_filetime']))
        final.update(analysis_complete=True,runtime_fingerprint=contract['runtime_fingerprint'],serial_windows=9,parallel_windows=90,
            samples_per_window=30001,common_ten_process_overlap_seconds=(min(ends)-max(starts))/10000000,cases=cases)
        context=dict(root=root,node=node,runtime=dict(runtime_fingerprint=contract['runtime_fingerprint']))
        q.validate_numerical_evidence(context,DATA,final,seal)
    except Exception:final.update(analysis_complete=False,error=traceback.format_exc())
    c.write(out/'result.json',final);return 0 if final['analysis_complete']else 1

if __name__=='__main__':raise SystemExit(main())
