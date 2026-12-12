"""Supply only the missing __FILE__ registration inputs, without running tests."""
import ctypes, hashlib, os, shutil, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer823-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
GIB,MIB=support.GIB,support.MIB
import json
need(P['kind']=='axone_P8_fixtures823' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'inputs_only')
ctx=support.PeerControl(823,Path(__file__),P,source_files=4)
C=support.C.parent
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SRC=C/'nmsdk-axone-sdks/p8-local810-01'
SDK=C/'nmsdk-axone-sdks/686dbaf1'
BUILD=C/'nmsdk-axone-builds/p8-local811-01'
BIN=D/'Runtime/p8-local811-01'
EXE=BIN/'Test_PulseLib_StorageComponents.exe'
OUT=D/'Reviews/p8-recovery822-01'
RUN=OUT/'runtime'
CASE=OUT/'checks'
def receipt(own,stage,folder):
    origin=support.C/f'p8-peer{stage}-aqua3060-01'
    prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/'+folder+'/'
    for name in ('verification.json','owner.json'):
        need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt_'+folder)
    proof=support.read(origin/'verification.json')
    need(support.natural(support.read(origin/'owner.json')) and proof['complete'],'closed_'+folder)
    return proof


def snapshot():
    rows=[]
    for p in SRC.rglob('*'):
        need(not p.is_symlink() and not p.is_junction(),'no_link')
        if p.is_file():
            b=p.read_bytes()
            h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            rows.append((p.relative_to(SRC).as_posix(),h))
    digest=hashlib.sha256(''.join(h+' '+p+'\n' for p,h in sorted(rows)).encode()).hexdigest()
    return dict(rows),digest


def worker():
    v=dict(complete=False,Native=False)
    try:
        own,_=ctx.declaration()
        src=receipt(own,810,'p8-source810-closed')
        need(src['components']['Bin']['commit']==P['bin'],'fixed_bin')
        old=support.C/'p8-peer822-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-gate822-failed/'
        for n in ('verification.json','owner.json'):
            need((old/n).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+n),'negative_receipt')
        failed=support.read(old/'verification.json')
        result=CASE/'native-gate/process/result.json'
        need(not failed['complete'] and failed['gate_invoked'] and failed['process']==support.ref(result)
             and support.read(result)['returncode']==3221226505 and support.read(result)['all_processes_closed']
             and not (CASE/'native-gate/native.xml').exists(),'failure822')
        need(support.record(EXE)['sha256']==support.record(RUN/EXE.name)['sha256']==P['linked_exe'] and
             str(SRC/'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp').encode() in EXE.read_bytes(),
             'compiled_path')
        tree=D/'Reviews/p8-inputs823-01/fixtures823.tree'
        need(support.record(tree)['sha256']==P['tree'],'tree')
        before,original=snapshot()
        need(len(before)==3912 and original==src['namespace']==P['namespace'],'original')
        rows={}
        for line in tree.read_text().splitlines():
            meta,name=line.split('\t')
            mode,kind,h=meta.split()
            need(mode=='100644' and kind=='blob' and name.startswith('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/')
                 and Path(name).as_posix()==name and '..' not in Path(name).parts and ':' not in name,'relative')
            b=(SDK/'Bin'/name).read_bytes()
            need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,'exact_blob')
            rows['Bin/'+name]=(b,h)
        folder='Bin/'+P['paths'][-1]
        manifest=folder+'/manifest.json'
        cases=json.loads(rows[manifest][0])['condition_records']
        names={'Bin/'+n for n in P['paths'][:-1]}|{manifest}
        for item in cases:
            name=item['workspace_path']
            need(name.startswith(folder+'/cases/') and name.endswith('.json'),'case')
            b=rows[name][0].replace(b'\r\n',b'\n')
            need(len(b)==item['canonical_lf_bytes'] and hashlib.sha256(b).hexdigest()==item['canonical_lf_sha256'],'canonical')
            names.add(name)
        need(len(cases)==468 and names==set(rows) and len(names)==475 and
             len({s.lower() for s in names})==475 and not names.intersection(before),'exact_set')
        for n in names:
            need(not (SRC/n).exists() and (SRC/n).resolve().is_relative_to(SRC),'fresh')
        for n,(b,h) in sorted(rows.items()):
            path=SRC/n
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(b)
        after,digest=snapshot()
        need(after==before|{n:h for n,(b,h) in rows.items()},'only_supplement')
        v.update(complete=True,namespace=original,augmented_namespace=digest,augmented_files=len(after),
                 fixtures=len(rows),tree=support.ref(tree),negative=support.ref(result),exe=support.ref(EXE))
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
