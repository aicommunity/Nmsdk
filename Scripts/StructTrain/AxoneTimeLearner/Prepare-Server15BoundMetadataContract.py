"""Create the exact, non-scientific CPP25 worker contract on archive authority."""
import argparse,ast,hashlib,json,re,socket
from pathlib import Path
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True)
    p.add_argument('--producer-sha256',required=True);a=p.parse_args()
    assert socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.producer_root)
    ctl=Path(r'C:\Projects\nmsdk-axone-control');exchange=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange')
    producer=ctl/'Run-AxoneBoundMetadataWorker.py';assert sha(producer)==a.producer_sha256
    ast.parse(producer.read_bytes())
    transport=exchange/'Runtime/0af2f8e0-01/transport.json';t=json.loads(transport.read_bytes())
    assert t['preparation_complete'] and t['compiled_root_commit']=='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
    out=exchange/'Control/cpp-metadata-bound-217-01';assert not out.exists();out.mkdir(parents=True)
    contract=dict(kind='axone_bound_worker_cpp25_contract',schema_version=1,
        compiled_root_commit=t['compiled_root_commit'],producer_root_commit=a.producer_root,
        producer=dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+producer.name,
            bytes=producer.stat().st_size,sha256=sha(producer)),runtime_transport_sha256=sha(transport),
        maximum_wall_seconds=600,memory_bytes=2*1024**3,models_executed_by_checks=False,
        scientific_execution_authorized=False,expected_cases=25)
    (out/'contract.json').write_text(json.dumps(contract,indent=2)+'\n')
    print(json.dumps(dict(contract=str(out/'contract.json'),producer_root=a.producer_root,complete=True)))
if __name__=='__main__':main()
