"""Exercise metadata and kernel admission only; never launches a native binary."""
import argparse
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import admit
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load,write


def wait(path):
    if path is not None:
        deadline = time.monotonic()+15
        while not path.exists():
            if time.monotonic() > deadline: raise TimeoutError('admission fixture release missing')
            time.sleep(.025)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ticket',type=Path,required=True); parser.add_argument('--release',type=Path)
    parser.add_argument('--after-release',type=Path); parser.add_argument('--wrong-test-id',action='store_true')
    args = parser.parse_args(); write(Path('ready.json'),{'ready':True},replace=True); wait(args.release)
    result = {'kind':'axone_native_group_admission_probe','schema_version':1,'admitted':False,
              'native_model_executed':False,'scientific_execution_authorized':False}
    try:
        path = args.ticket.resolve(strict=True); ticket = load(path)
        value = admit(path,source_root=ticket['source_root'],source_root_commit=ticket['source_root_commit'],
            data_root=ticket['data_root'],archive_id=ticket['archive_id'],runtime=ticket['runtime_directory'],
            protocol=ticket['protocol']['path'],selected_test_id='forged/test' if args.wrong_test_id else ticket['selected_test_id'],
            output=ticket['output_directory'],memory_bytes=ticket['memory_bytes'],wall_seconds=ticket['wall_seconds'])
        result.update(admitted=True,admission=value)
    except Exception as error: result['error'] = str(error)
    write(Path('admission.json'),result); wait(args.after_release)
    return 0 if result['admitted'] else 3


if __name__ == '__main__':
    raise SystemExit(main())
