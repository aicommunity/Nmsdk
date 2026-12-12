"""Check one existing DOCX using a private, hash-pinned LibreOffice copy."""
from pathlib import Path
import subprocess
import sys
import traceback
import zipfile
import xml.etree.ElementTree as ET
import struct
import shutil
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer784-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_lo_sample784' and P['node']=='AQUA3060' and
       all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_tickets_allowed')),'role')
ctx=s.PeerControl(784,Path(__file__),P,source_files=5)
ROOT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-lo784-01')


def worker():
    result=dict(complete=False,models_executed=False,visual_review_pending=True)
    try:
        own,_=ctx.declaration()
        result.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        archive=ROOT/'lo.zip'
        source=ROOT.parent/'p8-word783-sample-01'/'Sample.docx'
        s.need(s.record(archive)==P['archive'] and s.record(source)==P['sample'],'pinned_sources')
        with zipfile.ZipFile(source) as z:
            xml=ET.fromstring(z.read('word/document.xml'))
            for tag in ('oMath','f','tbl'):
                s.need(len(xml.findall('.//{*}'+tag))==1,'one_'+tag)
        result.update(source=s.ref(source),one_equation_fraction_table=True)
        office=ROOT/'office';office.mkdir()
        with zipfile.ZipFile(archive) as z:
            files=z.infolist()
            s.need(0<len(files)<100000 and sum(f.file_size for f in files)<2*1024**3,'archive_bounds')
            seen=set()
            for f in files:
                p=Path(f.filename)
                s.need(not p.anchor and '..' not in p.parts and ':' not in f.filename and
                       p not in seen and not p.is_reserved(),'fresh_local_path')
                seen.add(p)
                z.extract(f,office)
            result['entries']=len(files)
        s.need(s.record(archive)==P['archive'],'archive_unchanged')
        for n,r in P['programs'].items():
            s.need(s.record(office/'program'/n)==r,'binary_'+n)
        out=ROOT/'sample';out.mkdir()
        doc=out/'Sample.docx';shutil.copyfile(source,doc)
        def run(key,args):
            r=subprocess.run(list(map(str,args)),cwd=out,capture_output=True,timeout=160,
                             creationflags=subprocess.CREATE_NO_WINDOW)
            result[key]=dict(exit=r.returncode,stdout=r.stdout[:2048].decode(errors='replace'),
                             stderr=r.stderr[:4096].decode(errors='replace'))
            s.need(r.returncode==0,key)
        run('conversion',[office/'program'/'soffice.com','-env:UserInstallation='+(ROOT/'profile').as_uri(),
                          '--headless','--nologo','--nodefault','--norestore','--convert-to','pdf:writer_pdf_Export',
                          '--outdir',out,doc])
        pdf=out/'Sample.pdf'
        s.need(512<pdf.stat().st_size<8000000 and pdf.read_bytes().startswith(b'%PDF-'),'pdf')
        result['pdf']=s.ref(pdf)
        run('render',[r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe','-NoProfile','-NonInteractive',
                      '-ExecutionPolicy','Bypass','-File',OWN/'render-owned784.ps1',out])
        png=out/'Page1.png'
        s.need(512<png.stat().st_size<8000000,'png_size')
        data=png.read_bytes()
        width,height=struct.unpack('>II',data[16:24])
        s.need(data[:8]==bytes.fromhex('89504e470d0a1a0a') and width==1240 and 1748<=height<=1758,'page')
        s.need(s.record(doc)==s.record(source)==P['sample'],'sample_unchanged')
        result.update(png=s.ref(png),width=width,height=height,complete=True)
    except Exception:
        result['error']=traceback.format_exc()
    s.save(ctx.out/'verification.json',dict(result,finished=True))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

