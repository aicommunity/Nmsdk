"""Fake-runtime metadata probe for private Windows fixtures; never loads SDK DLLs."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path[:0] = [str(Path(__file__).parent), r'C:\Projects\nmsdk-axone-sdks\2d04abb4']
import shared_m4_group_admission as g
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load, write

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--native-group-ticket', type=Path, required=True)
args, _ = parser.parse_known_args()
ticket = args.native_group_ticket.resolve(strict=True); value = load(ticket)
# The physical layer is explicitly fake. Kernel identity/membership/lock and
# exact registered ticket checks below use the original unmodified backend.
g.binding_valid = lambda path, spec: dict(explicitly_fake_physical_binding=True)
g.check_primary_association = lambda *args: None
g.gate_entry = lambda: Path(__file__).resolve(strict=True)
write(Path.cwd() / 'ready.json', dict(kind='fake_shared_m4_group_probe', native_model_executed=False))
deadline = time.monotonic() + 60
while not (ticket.parent / 'release.json').exists():
    if time.monotonic() >= deadline: raise TimeoutError('fixture_release_timeout')
    time.sleep(.01)
report = dict(kind='fake_shared_m4_group_probe', native_model_executed=False, admitted=False)
try:
    keys = ('source_root', 'source_root_commit', 'data_root', 'archive_id')
    requested = {k: value[k] for k in keys}
    requested.update(runtime=value['runtime_directory'], protocol=value['protocol']['path'],
        selected_test_id=value['selected_test_id'], output=value['output_directory'],
        memory_bytes=value['memory_bytes'], wall_seconds=value['wall_seconds'])
    report.update(admitted=True, admission=g.admit(ticket, **requested))
except Exception as error: report.update(admitted=False, error=str(error))
write(Path.cwd() / 'admission.json', report)
raise SystemExit(0 if report['admitted'] else 1)
