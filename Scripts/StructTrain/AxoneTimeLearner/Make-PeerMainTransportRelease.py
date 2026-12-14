"""Independently verify ten saved Native archives and transport; run no model."""
import argparse,json,os,socket,sys
from pathlib import Path
sys.dont_write_bytecode=True;sys.path[:0]=[str(Path(__file__).parent),r'C:\Projects\nmsdk-axone-sdks\b80d969b']
import peer_main_native_transport_release as release
from Scripts.StructTrain.TimeLearner.runtime import source_closure
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract-directory',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--producer-source-commit',required=True);args=parser.parse_args()
    assert os.name=='nt'and socket.gethostname().upper()=='AQUA3060'and not args.output.exists()
    args.output.mkdir();before=source_closure(release.SDK)
    release.build(args.contract_directory,args.output/'transport-complete.json',args.producer_source_commit)
    assert source_closure(release.SDK)==before
    (args.output/'result.json').write_text(json.dumps(dict(kind='axone_peer_main_transport_release_builder',finished=True,complete=True,models_executed=False,compiled_source_unchanged=True),indent=2)+'\n')
if __name__=='__main__':main()
