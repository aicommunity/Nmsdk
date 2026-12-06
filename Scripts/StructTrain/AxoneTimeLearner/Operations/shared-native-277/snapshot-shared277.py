"""Collect compact exact build/source/artifact evidence; do not replay anything."""
import ast,hashlib,json,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');OWN=C/'shared-native277-readback-source-01';OUT=C/'shared-native277-readback-01'
REVIEW=DATA/'Reviews/shared-native277-readback-01';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def worker():
    state=dict(kind='axone_shared277_compact_readback',finished=False,complete=False,models_executed=False,compiler_repeated=False,native216_started=False)
    try:
        publication=read(OWN/'publication.json')
        for field,repo in(('root_pack',CACHE),('bin_pack',CACHE/'Bin')):
            pack=publication[field];path=C/pack['name'];assert record(path)=={k:pack[k]for k in('bytes','sha256')}
            with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',publication['root_commit']+':'+publication['workspace_path']],creationflags=0x08000000)
        assert raw==Path(__file__).read_bytes()and record(__file__)==publication['entry_record'];ast.parse(raw)
        source=read(C/'shared-native277-source-envelope-01/result.json');artifact=read(C/'shared-native277-artifact-owner-01/result.json')
        assert source['complete']and source['finished']and natural(source['owned_job'])and source['qualification']['checks']['tests_run']==32
        assert artifact['complete']and artifact['finished']and natural(artifact['owned_job'])and artifact['verification']['complete']and not artifact['models_executed']
        assert artifact['verification']['native216_started']is False and artifact['verification']['scheduler_coordination_still_required']is True
        original=read(C/'shared-sdk275-build-owner-01/result.json');built=read(C/'shared-sdk275-build-owner-01/build-controller/result.json')
        assert original['finished']and original['complete']is False and original['build_owned_job']['all_processes_closed']
        assert built['finished']and built['complete']and built['full_sdk_compiled']and built['linked_required_native_test_inventory']==216
        pairs=[(C/'shared-sdk275-source-01/source.json','build275-source'),(C/'shared-sdk275-build-owner-01/result.json','build275-owner'),
            (C/'shared-sdk275-build-owner-01/build-controller/result.json','build275-controller'),
            (DATA/'Builds/build-axone-shared-3fad7436-01/build-result.json','build275-commands'),
            (DATA/'Reviews/build-axone-shared-3fad7436-01/result.json','build275-job'),
            (C/'shared-sdk275-auxiliary-owner-01/result.json','build275-observer-owner'),
            (C/'shared-sdk275-auxiliary-observer-01/result.json','build275-observer'),
            (DATA/'Reviews/shared-sdk275-preflight-01/verification.json','build275-preflight'),
            (DATA/'Reviews/shared-sdk275-preparation-01/verification.json','build275-preparation'),
            (C/'shared-native277-source-01/source.json','source277-manifest'),
            (C/'shared-native277-source-envelope-01/result.json','source277-owner'),
            (C/'shared-native277-source-qualification-01/result.json','source277-qualification'),
            (DATA/'Reviews/shared-native277-source-checks-01/checks.json','source277-checks'),
            (DATA/'Reviews/shared-native277-source-checks-01/result.json','source277-check-job'),
            (C/'shared-native277-artifact-owner-01/result.json','artifact277-owner'),
            (DATA/'Reviews/shared-native277-artifact-admission-01/verification.json','artifact277-admission'),
            (DATA/'Reviews/shared-native277-artifact-admission-01/result.json','artifact277-job')]
        dest=OUT/'files';assert not dest.exists();dest.mkdir();records=[];total=0
        for p,label in pairs:
            read(p);raw=p.read_bytes();assert len(raw)<=1024**2;total+=len(raw);assert total<=8*1024**2
            name='shared277-'+label+'.json';target=dest/name;target.write_bytes(raw);assert record(p)==record(target)
            records.append(dict(name=name,original_path=str(p),**record(target)))
        protocol=Path(source['qualification']['generated_protocol']['path']);raw=protocol.read_bytes();assert len(raw)<=1024**2
        canonical=raw.replace(b'\r\n',b'\n');relative='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-training-foundations-3fad7436-v1.json'
        published=subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',publication['bin_commit']+':'+relative],creationflags=0x08000000)
        assert canonical==published
        bridge=dict(kind='axone_shared277_protocol_EOL_bridge',complete=True,bin_commit=publication['bin_commit'],workspace_path=relative,
            generated=dict(path=str(protocol),**record(protocol)),Git_blob_canonical_lf=dict(bytes=len(canonical),sha256=hashlib.sha256(canonical).hexdigest()),
            source_tools_root=source['qualification']['root_commit'],compiled_root='3fad74364933325d415c4dc6bfb25d9ec74f8eb8',byte_exact_without_EOL_normalization=False)
        target=dest/'shared277-protocol-EOL-bridge.json';save(target,bridge);records.append(dict(name=target.name,original_path='generated_in_bounded_readback',**record(target)))
        save(dest/'transport-manifest.json',dict(kind='axone_shared277_compact_transport',complete=True,observed_utc=datetime.now(timezone.utc).isoformat(),files=records,models_executed=False,compiler_repeated=False))
        state.update(complete=True,files=len(records),total_bytes=total+target.stat().st_size,source_checks=32,full_SDK_compiled=True,linked_cases=216,physical_tests_executed=0,
            transport_manifest=record(dest/'transport-manifest.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_shared277_readback_owner',finished=False,complete=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1800)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);assert natural(job);proof=read(REVIEW/'verification.json');assert proof['finished']and proof['complete'];state.update(complete=True,verification=proof)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
