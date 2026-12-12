"""Create eight private candidate SDK clones; no compiler, models or old mutations."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer749-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_reference749_private_SDK' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('compiler_allowed','Native_allowed','models_allowed','old_SDK_mutation_allowed')) and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600),'finite749_source_only')
ctx=support.PeerControl(749,Path(__file__),P,source_files=4)
OLD=C.parent/'nmsdk-axone-sdks/686dbaf1';NEW=C.parent/'nmsdk-axone-sdks/p8-reference749-01'
PAYLOAD=C/'p8-sdk749-payload-01';OUT=D/'Reviews/p8-reference749-private-SDK-01'
HEADS={'':'8765214eaff4c04c3abe72f260e03130db3c1535','Bin':'0d71379ecd0f88346bb8b479e47c086347babb87',
 'Libraries/Nmsdk-PulseLib':'cdf64ee8fed7c1e7ccf204ff463fc9d801cbb16f','Rdk':'d59225a760d62de3ebb5843a0355e8130d6d0dc0',
 'Libraries/Nmsdk-MotionControlLib':'85e4494e8596b0998feebff7da2f8d421a6df66f',
 'Libraries/Rdk-BasicLib':'2927cad5a7456b301217b7abb228f12c9a359ea9',
 'Libraries/Rdk-CvBasicLib':'c471297811367abd348c6258bdaeaf8e1a40c7bd',
 'Libraries/Rdk-HardwareLib':'de40b008e990105856726e01230dde19f42a90a9'}
BUNDLES={'':('root.bundle','work/axone_timelearner/748-reference-runtime-sdk'),
 'Bin':('Bin.bundle','work/axone_timelearner/749-sdk-bin-source'),
 'Libraries/Nmsdk-PulseLib':('Pulse.bundle','work/axone_timelearner/747-reference-only-diagnostics')}
sequence=0
def git(*args):
    global sequence
    done=subprocess.run([str(support.GIT),'-c','pack.threads=1','-c','pack.windowMemory=64m',*args],capture_output=True,timeout=600,creationflags=0x08000000)
    support.need(len(done.stdout)+len(done.stderr)<=4*1024**2,'bounded_git_output')
    for suffix,data in (('stdout.log',done.stdout),('stderr.log',done.stderr)):
        with (OUT/('git-'+str(sequence)+'-'+suffix)).open('xb') as stream:stream.write(data)
    sequence+=1;support.need(done.returncode==0,'git_operation_'+str(sequence));return done.stdout.decode('utf-8').strip()
def worker():
    value=dict(complete=False,compiler_executed=False,Native_executed=False,models_executed=False,old_SDK_modified=False,
        scientific_runtime_admitted=False,new_build_started=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        support.need(not NEW.exists() and NEW.parent==OLD.parent and shutil.disk_usage(C).free>=64*GIB,'fresh_owned_SDK_and_free_C')
        support.need(set(P['payload'])=={'root.bundle','Bin.bundle','Pulse.bundle'},'exact_three_git_bundles')
        for name,row in P['payload'].items():support.need(support.record(PAYLOAD/name)==row and row['bytes']<=64*1024**2,'exact_declared_payload')
        before=source_closure(OLD);oldheads={}
        for part in HEADS:
            source=OLD/part
            support.need(Path(git('-C',str(source),'rev-parse','--show-toplevel')).resolve()==source.resolve(),'actual_old_repo_not_parent_alias')
            oldheads[part]=git('-C',str(source),'rev-parse','HEAD')
        support.need(oldheads['']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c' and
            oldheads['Bin']=='e079fc8d44b29ae2434548ba9eafe65a06f2b8a9' and
            oldheads['Libraries/Nmsdk-PulseLib']=='a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4','exact_original_compiled_basis')
        for n,(part,head) in enumerate(HEADS.items()):
            source=OLD/part;target=NEW/part
            git('clone','--no-local','--no-checkout','--no-tags',str(source),str(target))
            git('-C',str(target),'config','core.autocrlf','false')
            metadata=Path(git('-C',str(target),'rev-parse','--absolute-git-dir')).resolve()
            support.need(metadata.is_relative_to(NEW.resolve()) and not (metadata/'objects/info/alternates').exists(),'private_objects_and_metadata')
            if part=='Bin':
                pattern=Path(git('-C',str(source),'rev-parse','--path-format=absolute','--git-path','info/sparse-checkout'))
                support.need(pattern.is_file() and pattern.stat().st_size<=65536,'known_Bin_sparse')
                cone=git('-C',str(source),'config','--default','false','--get','core.sparseCheckoutCone')
                git('-C',str(target),'config','core.sparseCheckout','true');git('-C',str(target),'config','core.sparseCheckoutCone',cone)
                dest=metadata/'info/sparse-checkout';dest.parent.mkdir(exist_ok=True);dest.write_bytes(pattern.read_bytes())
            if part in BUNDLES:
                filename,branch=BUNDLES[part]
                git('-C',str(target),'bundle','verify',str(PAYLOAD/filename))
                git('-C',str(target),'fetch','--no-tags',str(PAYLOAD/filename),branch)
            git('-C',str(target),'-c','submodule.recurse=false','checkout','-q','-b','work/axone_timelearner/749-private-reference-sdk',head)
            support.need(git('-C',str(target),'rev-parse','HEAD')==head and
                Path(git('-C',str(target),'rev-parse','--show-toplevel')).resolve()==target.resolve(),'exact_new_repo_identity')
        closure=source_closure(NEW)
        support.need(closure['root']['head']==HEADS[''] and source_closure(OLD)==before,'clean_candidate_and_old_SDK_unchanged')
        for part,head in HEADS.items():
            support.need(git('-C',str(NEW/part),'rev-parse','HEAD')==head,'all_eight_heads')
            if part:support.need(git('-C',str(NEW),'rev-parse','HEAD:'+part)==head,'candidate_root_gitlink')
        total=0;files=0
        for path in NEW.rglob('*'):
            support.need(not path.is_symlink() and not path.is_junction(),'no_reparse_in_new_sdk')
            if path.is_file():total+=path.stat().st_size;files+=1
            support.need(total<=16*GIB and files<=500000,'bounded_private_sdk_size')
        support.save(OUT/'candidate-source-closure.json',closure)
        value.update(complete=True,producer_root=own['root_commit'],source_root=str(NEW),candidate_heads=HEADS,
            source_closure=support.ref(OUT/'candidate-source-closure.json'),private_sdk_bytes=total,private_sdk_files=files,
            original_source_closure_unchanged=True,independent_source_audit_and_build_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())