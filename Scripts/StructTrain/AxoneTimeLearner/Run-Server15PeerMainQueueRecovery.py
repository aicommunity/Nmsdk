"""Continue only the failed236 bootstrap observer; preserve all science owners."""
import importlib.util,json,os,socket,sys
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SHARED=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1')
OWN=Path(__file__).resolve().parent;ORIGINAL=CTL/'peer-main-queue236-source-01';OUT=CTL/'peer-main-queue246-authority-n15-01'
sys.path[:0]=[str(OWN),str(ORIGINAL),str(CTL/'qualified-science234-source-01'),r'C:\Projects\nmsdk-axone-sdks\b80d969b']
import queue_authority_recovery as recovery
import qualified_axone_runtime as q

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def main():
    own=q.read(OWN/'source.json');accepted=q.read(CTL/'queue-authority246-source-qualification-01/result.json')
    assert accepted['finished']is True and accepted['complete']is True and accepted['tests_passed']==9
    assert accepted['producer_source_commit']==own['producer_source_commit']and accepted['models_executed']is False
    for r in own['files']:assert q.record(OWN/r['name'])=={k:r[k]for k in('bytes','sha256')}
    original_manifest=q.read(ORIGINAL/'source.json');assert original_manifest['producer_source_commit']==recovery.QUEUE_SOURCE
    for r in original_manifest['files']:assert q.record(ORIGINAL/r['name'])=={k:r[k]for k in('bytes','sha256')}
    predecessor=CTL/'peer-main-queue236-authority-n15-01/result.json';previous=q.read(predecessor);plan=q.read(SHARED/'plan.json')
    recovery.predecessor_valid(previous,plan)
    # No unpublished group can be silently reconstructed. This narrow handoff
    # is admitted only before the original observer issued any new group.
    for tag in('n15','n14','n08'):
        for item in os.scandir(SHARED/tag):
            if item.name.startswith('g')and item.name.endswith('.json'):raise RuntimeError('queue_recovery_existing_execution_ticket')
    branch=q.read(CTL/'queue-authority246-source-qualification-01/launch-fence.json');assert branch['complete']and branch['original_task_not_running']and branch['original_process_absent']
    assert branch['predecessor_record']==q.record(predecessor)and accepted['predecessor_record']==q.record(predecessor)
    old=load('queue246_original_observer',ORIGINAL/'Run-Server15PeerMainQueue.py')
    original_atomic=old.atomic
    reader=recovery.OptionalDocumentReader(old.q.read)
    def persist_denials(value):
        if OUT.exists():original_atomic(OUT/'optional-read-denials.json',dict(kind='axone_queue_optional_read_denials',models_executed=False,records=value))
    reader.on_denial=persist_denials
    old.read_optional=reader.read
    def atomic(path,value,new=False):
        if path==OUT/'result.json':
            value=dict(value,authority_implementation_commit=own['producer_source_commit'],
                predecessor=dict(path=str(predecessor),**q.record(predecessor)),
                observer_recovery_only=True,original_failed_authority_preserved=True,
                optional_observation_read_denials=reader.snapshot())
        return original_atomic(path,value,new)
    old.atomic=atomic
    # main() retains its own exclusive_dispatch lock, original plan/admission,
    # frozen234 publishers/finalizers, permanent node claims and scientific
    # limits. Only the optional observer read and provenance output are wrapped.
    sys.argv=[str(ORIGINAL/'Run-Server15PeerMainQueue.py'),'--output',str(OUT)]
    return old.main()

if __name__=='__main__':raise SystemExit(main())
