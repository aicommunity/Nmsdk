"""Negative integration controls. Mutations of an open parent must fail before measurement."""
from copy import deepcopy
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import read,write,require,sha
from TimeLearner.packet_project_worker import run,properties


def test(parent,dest,exe=None):
    original=read(parent/'job.json')
    require(original['node']==17 and original['train'] and original['method']=='D','open D job on .17')
    template=Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25/C3-D'
    if exe:
        dest.mkdir()
    for mutation in ['displace','replace','shuffle','unknown_mode']:
        job=deepcopy(original)
        spec=job['calibration']
        ext=spec['continuation']
        if mutation=='displace':
            ext['model']['request']['length']+=1
        if mutation=='replace':
            ext['model']['sha256']='0'*64
        if mutation=='shuffle':
            # Same JSON values in a new string. The parent digest binds its exact source.
            ext['source']=json.dumps(json.loads(ext['source']),indent=1)
        if mutation=='unknown_mode':
            ext['mode']='unregistered'
        target=dest/mutation
        job['limit']=90
        if exe:
            target.mkdir()
            write(target/'job.json',job)
            run(target/'project',template,target/'job.json',exe,[],17)
        require(read(target/'job.json')==job,'mutation not applied')
        result=properties(target/'project')
        use=read(target/'project/usage.json')
        require(use['code']==0 and use['task']==sha(target/'job.json') and
                use['parameters']==sha(target/'project/Parameters_00.xml') and not use['raw'] and
                result['PacketPhase']=='Failed' and result['PacketError']=='packet_parent_binding' and
                result['PacketWindows']=='0' and not result['PacketModel'],'invalid continuation accepted')
        print(mutation,result['PacketError'])


if __name__=='__main__':
    test(*map(Path,sys.argv[1:]))
