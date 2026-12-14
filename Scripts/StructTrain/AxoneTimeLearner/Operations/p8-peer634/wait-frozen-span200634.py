"""Wait for the declared queued200 first start; capture metadata only."""
import base64
import importlib.util
from pathlib import Path
import subprocess
import sys
import time
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer634-source-01')
spec=importlib.util.spec_from_file_location('watch634_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_queued200_actual_start_capture634' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_claims_allowed'] is P['new_reservations_allowed'] is False and
    P['span_ms']==200 and P['maximum_wait_seconds']==172800 and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=180000),'exact_bounded_startup_watcher')
ctx=support.PeerControl(634,Path(__file__),P,source_files=5)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
ATTEMPT='p8-evaluation613-n15-span200-r01-seq-01'
PRIMARY=D/'Cohorts/p8-frozen-evaluation613-aqua3060-01'/ATTEMPT
DEST=D/'Reviews/p8-frozen-evaluation616-span200-startup-01'
FILES=['case-launch.json','accepted-admission.json','first-native-claim.json','gate-specification.json','resource-preflight.json',
    *['owned-job/'+n for n in ('owned-process.json','request.json','limits-before-exec.json')],
    *['native-gate/process/'+n for n in ('owned-process.json','request.json','limits-before-exec.json')],
    'native-gate/data-inputs-before.json']


def need(value,reason):support.need(value,'watch634_'+reason)


def worker():
    result=dict(complete=False,finished=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,scientific_completion_attested=False)
    try:
        own,_=ctx.declaration()
        original=support.C/'p8-peer616-source-01'
        need(support.record(original/'source.json')==P['original_source_record'] and
            support.record(original/'protocol.json')==P['original_protocol_record'],'immutable_original616_source')
        # Parse the fixed read-only collector before beginning the long wait.
        ps='powershell.exe'
        script=OWN/'capture-frozen-span200634.ps1'
        parse="$t=$null;$e=$null;[System.Management.Automation.Language.Parser]::ParseFile('"+str(script).replace("'","''")+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){exit 1}"
        encoded=base64.b64encode(parse.encode('utf-16le')).decode('ascii')
        checked=subprocess.run([ps,'-NoProfile','-NonInteractive','-EncodedCommand',encoded],capture_output=True,timeout=60,creationflags=0x08000000)
        need(checked.returncode==0 and len(checked.stdout)+len(checked.stderr)<=65536,'collector_parser')
        support.save(ctx.out/'waiting-for-actual-start.json',dict(attempt_id=ATTEMPT,span_ms=200,
            maximum_wait_seconds=P['maximum_wait_seconds'],required_static_members=FILES,
            owner_identity_invented=False,Native_replayed=False))
        deadline=time.monotonic()+P['maximum_wait_seconds']
        while not all((PRIMARY/name).is_file() for name in FILES):
            need(time.monotonic()<deadline,'startup_wait_timeout_is_not_retry_authority');time.sleep(5)
        first=support.read(PRIMARY/'first-native-claim.json');source=support.read(original/'source.json')
        need(first['kind']=='axone_P8_frozen_Evaluation_first_physical_claim' and first['schema_version']==2 and
            first['attempt_id']==ATTEMPT and first['execution_node']=='AQUA3060' and
            first['producer_root']==source['root_commit'] and first['producer_bin']==source['bin_commit'] and
            first['Train_allowed'] is first['Cal_allowed'] is first['automatic_native_retry_allowed'] is False,'actual_original_frozen200_claim')
        done=subprocess.run([ps,'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(script)],
            capture_output=True,timeout=120,creationflags=0x08000000)
        for suffix,raw in [('stdout.log',done.stdout),('stderr.log',done.stderr)]:
            need(len(raw)<=65536,'bounded_collector_output');(ctx.out/('collector-'+suffix)).write_bytes(raw)
        need(done.returncode==0,'actual_live_startup_capture_without_restart')
        rows=support.read(DEST/'raw-inventory.json')
        need(type(rows) is list and 20<=len(rows)<=22,'finite_actual_startup_inventory')
        for row in rows:
            path=Path(row['name']);need(not path.is_absolute() and not path.drive and '..' not in path.parts,'relative_receipt')
            need(support.record(DEST/path)=={k:row[k] for k in ('bytes','sha256')},'every_startup_receipt_byte')
        observed=support.read(DEST/'observed-running.json')
        native=support.read(PRIMARY/'native-gate/process/owned-process.json')
        need(observed['stage']==616 and observed['node']=='AQUA3060' and observed['scientific_completion_attested'] is False and
            any(v['pid']==native['pid'] and v['creation_filetime']==native['creation_filetime'] and v['live_now'] is True
                for v in observed['actors']),'actual_kernel_start_observation')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            startup_inventory=support.ref(DEST/'raw-inventory.json'),actual_Native=native,
            binding_publication_and_independent_reading_still_required=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
