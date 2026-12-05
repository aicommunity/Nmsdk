"""Issue a read-only receipt after exact 10+1 dispatch files exist in Bin Git."""
import argparse,json,os,socket,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import peer_main_evaluation as p
import qualified_axone_runtime as q
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--contract-directory',type=Path,required=True);parser.add_argument('--bin-commit',required=True);a=parser.parse_args()
    p.need(os.name=='nt'and socket.gethostname().upper()=='AQUA3060','publication_receipt_authority')
    directory=a.contract_directory.resolve(strict=True);p.need(directory.is_relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control').resolve(strict=True)),'publication_receipt_scope')
    index=q.read(directory/'index.json');p.need(index['kind']=='axone_peer_main_dispatched_group_contract'and len(index['contracts'])==10,'publication_receipt_ten_cases')
    prefix=f'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/peer-main-dispatch-v1/g{index["group_ordinal"]:02d}/'
    for name in ['index.json',*[r['filename']for r in index['contracts']]]:
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin',
            'show',a.bin_commit+':'+prefix+name],creationflags=0x08000000)
        p.need(published==(directory/name).read_bytes(),'publication_receipt_actual_git_bytes')
    receipt=dict(kind='axone_peer_main_configuration_git_publication',schema_version=1,complete=True,models_executed=False,
        group_ordinal=index['group_ordinal'],execution_node=index['execution_node'],producer_root_commit=index['producer_root_commit'],
        bin_commit=a.bin_commit,index_record=q.record(directory/'index.json'),verified_configuration_count=11,
        configuration_records={r['filename']:{k:r[k]for k in('bytes','sha256')}for r in index['contracts']})
    p.publication_valid(receipt,index,q.record(directory/'index.json'))
    with(directory/'publication.json').open('x',encoding='utf-8',newline='\n')as f:json.dump(receipt,f,indent=2);f.write('\n')

if __name__=='__main__':main()
