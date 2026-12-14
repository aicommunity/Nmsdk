"""Private fake-PE fixture for unchanged schema1 admission; never runs Native."""
import argparse
from pathlib import Path
import sys
import time

sys.path[:0]=[r'C:\Projects\nmsdk-axone-sdks\2d04abb4']
from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load,write

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--request',type=Path,required=True)
parser.add_argument('--native-group-ticket',type=Path,required=True)
args=parser.parse_args();ticket=args.native_group_ticket.resolve(strict=True);value=load(ticket)
write(Path.cwd()/'ready.json',dict(kind='fake_external_m4_control_probe',native_model_executed=False))
deadline=time.monotonic()+60
while not (ticket.parent/'release.json').exists():
    if time.monotonic()>deadline:raise TimeoutError('fixture_release_timeout')
    time.sleep(.01)
report=dict(kind='fake_external_m4_control_probe',native_model_executed=False,admitted=False)
try:
    requested={k:value[k] for k in ('source_root','source_root_commit','data_root','archive_id')}
    requested.update(runtime=value['runtime_directory'],protocol=value['protocol']['path'],
        selected_test_id=value['selected_test_id'],output=value['output_directory'],
        memory_bytes=value['memory_bytes'],wall_seconds=value['wall_seconds'])
    report.update(admitted=True,admission=common.admit(ticket,**requested))
except Exception as error:report.update(admitted=False,error=str(error))
write(Path.cwd()/'admission.json',report)
raise SystemExit(0 if report['admitted'] else 1)
