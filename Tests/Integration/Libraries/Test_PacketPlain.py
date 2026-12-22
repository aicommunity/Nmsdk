"""Linux opt-in. Train once, then reopen a real receiver and check every sample."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument('method', choices=['A','D'])
    args = parser.parse_args()
    root = args.source.resolve()
    sys.path.insert(0,str(root/'Scripts/StructTrain'))
    from TimeLearner.common_temporal_comparison import require
    from TimeLearner.packet_project_worker import run, properties, sha, write
    from TimeLearner.limits.development import task
    from TimeLearner.limits.plain_trial import run_trial
    from TimeLearner.limits.labelled_reader import verify

    method = args.method
    template = root/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+method)
    goal = [20,60,100,520]
    calibration = [[20,200,360,520]]
    with tempfile.TemporaryDirectory(prefix='plain-') as name:
        work = Path(name)
        exe = work/'NeuroModelerConsole'
        shutil.copy2(args.binary,exe)
        shutil.copy2(args.binary.with_suffix('.ini'),exe.with_suffix('.ini'))
        job = dict(task(method,1,goal,'exact',calibration),node=0,binary=sha(exe),limit=900)

        def execute(key,spec):
            folder = work/key
            folder.mkdir()
            write(folder/'job.json',spec)
            run(folder/'project',template,folder/'job.json',exe,[],0)
            return properties(folder/'project')

        # D uses external control, held high past both confirmations. A clears automatically.
        train = execute('fit',dict(job,export=True,hold_request=method=='D'))
        require(verify(work/'fit')['success'] and not train['PacketExportError']
                and not train['PacketExportDirectory'],'confirmation or export')
        windows = [goal,[20,201,365,520]]
        cold = execute('cold',dict(job,train=False,model=train['PacketModel'],
                                  inputs=dict(version=2,windows=windows)))
        require(json.loads(cold['PacketResponses'])==([[631],[]] if method=='A' else [[544],[]]),
                'positive and negative responses')
        run_trial(argparse.Namespace(executable=exe,expected_sha=sha(exe),training=work/'fit',
                  reference=work/'cold',destination=work/'plain',loader=None,indices=[0,1],samples=1600))
        if method=='A':
            # A second request with an inseparable calibration must leave the saved model intact.
            failed = execute('failed',dict(job,calibration=task(method,1,goal,'tolerant',calibration)['calibration'],
                                          model=train['PacketModel'],export=True))
            require(failed['PacketPhase']=='Failed' and failed['PacketError']=='packet_training_gap'
                    and failed['PacketModel']==train['PacketModel'] and not (work/'failed/project/network').exists(),
                    'published a partial classifier')


if __name__=='__main__':
    main()
