"""Produce a versioned interim scientific manuscript from closed sources."""
import sys, subprocess, traceback, shutil, struct
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer790-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_interim790' and P['node']=='AQUA3060' and
       all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed','new_claims_allowed','new_tickets_allowed')),'role')
ctx=s.PeerControl(790,Path(__file__),P,source_files=7)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews')
OUT=D/'p8-interim790-01'
office=D/'p8-lo784-01'/'office'


def worker():
    v=dict(complete=False,models_executed=False,final_report=False)
    try:
        own,_=ctx.declaration()
        from report_text790 import compose
        def verify():
            for n,pin in P['programs'].items():s.need(s.record(office/'program'/n)==pin,'LO')
            for n,pin in P['sources'].items():s.need(s.record(D/n/'manifest.json')==pin,'manifest_'+n)
        verify()
        OUT.mkdir();src=OUT/'Sources';src.mkdir();pages=OUT/'Pages';pages.mkdir()
        def copy(n,rel):
            base=D/n;f=base/rel;pin=s.read(base/'manifest.json')['files'][rel]
            s.need(s.record(f)==pin,'exact_'+rel)
            dst=src/n/rel;dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(f,dst);shutil.copyfile(base/'manifest.json',src/n/'manifest.json')
            s.need(s.record(dst)==pin,'copy')
            return dst
        a,b,c,d='p8-timing789-01','p6-summary788-01','p8-fp-order787-scientific-01','p8-leaf767-recovery-scientific-zoom-01'
        images={k:copy(n,'Figures/'+name+'.png') for k,n,name in
                [('train',a,'train25'),('delays',a,'delays'),('states',b,'states'),('fp',c,'precedence'),('lt',d,'threshold-recrossing')]}
        v['structure']=compose(OUT,images,*(s.read(copy(n,'Results.json')) for n in (a,b,c)))
        s.need(v['structure']==dict(tbl=2,oMath=2,drawing=5,pageBreakBefore=9),'docx_structure')
        doc=OUT/'Report.docx';original=s.record(doc)
        def run(k,args):
            r=subprocess.run([str(x) for x in args],cwd=OUT,timeout=220,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
            v[k]=dict(exit=r.returncode,stdout=r.stdout[:2048].decode('cp866',errors='replace'),stderr=r.stderr[:2048].decode('cp866',errors='replace'))
            s.need(r.returncode==0,k)
        run('conversion',[office/'program'/'soffice.com','-env:UserInstallation='+(ctx.out/'profile').as_uri(),
                          '--headless','--nologo','--nodefault','--norestore','--convert-to','pdf:writer_pdf_Export','--outdir',OUT,doc])
        s.need(20000<(OUT/'Report.pdf').stat().st_size<16000000,'pdf_size')
        run('render',[r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe','-NoProfile','-NonInteractive',
                      '-ExecutionPolicy','Bypass','-File',OWN/'pages790.ps1',OUT])
        count=int(v['render']['stdout'].strip())
        for i in range(1,count+1):
            f=OUT/f'Page{i:02}.png'
            s.need(10000<f.stat().st_size<5000000 and struct.unpack('>II',f.read_bytes()[16:24])==(1240,1754),'page_dimensions')
            f.rename(pages/f.name)
        verify();s.need(s.record(doc)==original,'immutable_docx')
        s.save(src/'recipe.json',dict(root=own['root_commit'],bin=own['bin_commit'],policy=P,scope='interim',pages=count,
                structure=v['structure'],full_goal_complete=False))
        members={p.relative_to(OUT).as_posix():s.record(p) for p in OUT.rglob('*') if p.is_file()}
        s.need(sum(rec['bytes'] for rec in members.values())<32*s.MIB,'size_bound')
        s.save(OUT/'manifest.json',dict(kind=P['kind'],destination=P['destination'],files=members,models_executed=False,final_report=False))
        v.update(complete=True,manifest=s.ref(OUT/'manifest.json'),page_count=count)
    except Exception:v['error']=traceback.format_exc()
    s.save(ctx.out/'verification.json',dict(v,finished=True))
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

