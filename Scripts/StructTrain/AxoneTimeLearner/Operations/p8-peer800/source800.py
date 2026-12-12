"""Materialize the pinned 799 test target sources, no configure or execution."""
import hashlib, sys, traceback, zipfile
from pathlib import Path, PurePosixPath
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer800-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_sources800' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=1800) and
     not P['Native_allowed'] and not P['compiler_allowed'],'source_only')
ctx=support.PeerControl(800,Path(__file__),P,source_files=4)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
IN=D/'Reviews/p8-inputs799-01'
OUT=Path(r'C:\Projects\nmsdk-axone-sdks\p8-local800-01')
ROOT='5b8355de66147530487ef18483b43f3b01be3744'


def oid(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def worker():
    value=dict(complete=False,compiler_executed=False,Native_executed=False,components={})
    try:
        own,_=ctx.declaration()
        files=P['files']
        need(set(files)=={p.name for p in IN.iterdir()} and len(files)==16,'pack_inventory')
        for name,record in files.items():
            need(support.record(IN/name)==record,'input_'+name)
        OUT.mkdir(exist_ok=False)
        links={'Root':ROOT}
        destinations={}
        for repo in ['Root','Rdk','Bin','Libraries/Nmsdk-PulseLib','Libraries/Nmsdk-MotionControlLib',
                     'Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib']:
            key=Path(repo).name
            dest=OUT if repo=='Root' else OUT/repo
            expected={}
            for line in (IN/(key+'.tree')).read_text(encoding='utf-8-sig').splitlines():
                meta,name=line.split('\t',1)
                mode,kind,digest=meta.split()
                if kind=='commit':
                    need(repo=='Root' and mode=='160000' and name not in links,'unique_link')
                    links[name]=digest
                    continue
                need(kind=='blob' and mode in ('100644','100755') and name not in expected,'blob_'+name)
                expected[name]=digest
            with zipfile.ZipFile(IN/(key+'.zip')) as archive:
                need(archive.comment.decode()==links[repo],'pinned_'+key)
                members=[i for i in archive.infolist() if not i.is_dir()]
                need(len(members)==len(expected)>0 and set(expected)=={i.filename for i in members},'scope_'+key)
                for member in members:
                    name=member.filename
                    rel=PurePosixPath(name)
                    need(not rel.is_absolute() and '..' not in rel.parts and ':' not in name and '\\' not in name
                         and '.git' not in rel.parts and member.file_size<=512*support.MIB,'path_'+name)
                    path=dest/name
                    need(path.resolve().is_relative_to(OUT) and path not in destinations,'private_'+name)
                    data=archive.read(member)
                    need(oid(data)==expected[name],'git_blob_'+name)
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with path.open('xb') as f:f.write(data)
                    destinations[path]=expected[name]
            value['components'][repo]=dict(commit=links[repo],blobs=len(expected))
        need(set(links)==set(value['components']),'all_gitlinks')
        verify(destinations)
        cfg=support.read(OUT/'Bin'/P['fixture'])
        need(cfg['pulse_commit']==links['Libraries/Nmsdk-PulseLib'] and cfg['test_source_blob']==destinations[
            OUT/'Tests/Integration/Libraries/Test_PulseLib_AxoneLifecycle.cpp'],'bound_fixture')
        ctx.declaration()
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                     source=str(OUT),files=len(destinations),namespace=namespace(destinations))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


def namespace(entries):
    rows=sorted((p.relative_to(OUT).as_posix(),h) for p,h in entries.items())
    return hashlib.sha256(''.join(h+' '+p+'\n' for p,h in rows).encode()).hexdigest()


def verify(entries):
    actual={}
    for p in OUT.rglob('*'):
        need(not p.is_symlink() and not p.is_junction(),'no_link')
        if p.is_file():actual[p]=oid(p.read_bytes())
    need(actual==entries,'physical_snapshot')


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
