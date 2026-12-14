"""Render the retained LibreOffice PDF from 784 without another conversion."""
from pathlib import Path
import subprocess
import sys
import traceback
import zipfile
import xml.etree.ElementTree as ET
import struct
import shutil
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer785-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_lo_sample785' and P['node']=='AQUA3060' and
       all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_tickets_allowed')),'role')
ctx=s.PeerControl(785,Path(__file__),P,source_files=5)
ROOT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-lo784-01')


def worker():
    result=dict(complete=False,models_executed=False,visual_review_pending=True)
    try:
        own,_=ctx.declaration()
        result.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        source=ROOT/'sample'/'Sample.docx'
        original=ROOT/'sample'/'Sample.pdf'
        s.need(s.record(source)==P['sample'] and s.record(original)==P['pdf'],'original_784')
        out=ROOT.parent/'p8-lo785-01'/'sample';out.mkdir(parents=True)
        doc=out/source.name;pdf=out/original.name
        shutil.copyfile(source,doc);shutil.copyfile(original,pdf)
        result.update(source=s.ref(doc),original_pdf=s.ref(original))
        def run(key,args):
            r=subprocess.run(list(map(str,args)),cwd=out,capture_output=True,timeout=160,
                             creationflags=subprocess.CREATE_NO_WINDOW)
            result[key]=dict(exit=r.returncode,stdout=r.stdout[:2048].decode('cp866',errors='replace'),
                             stderr=r.stderr[:4096].decode(errors='replace'))
            s.need(r.returncode==0,key)
        s.need(s.record(pdf)==P['pdf'],'exact_copy')
        result['pdf']=s.ref(pdf)
        run('render',[r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe','-NoProfile','-NonInteractive',
                      '-ExecutionPolicy','Bypass','-File',OWN/'render-owned785.ps1',out])
        png=out/'Page1.png'
        s.need(512<png.stat().st_size<8000000,'png_size')
        data=png.read_bytes()
        width,height=struct.unpack('>II',data[16:24])
        s.need(data[:8]==bytes.fromhex('89504e470d0a1a0a') and width==1240 and 1748<=height<=1758,'page')
        s.need(s.record(pdf)==s.record(original)==P['pdf'],'unchanged_pdf')
        s.need(s.record(doc)==s.record(source)==P['sample'],'sample_unchanged')
        result.update(png=s.ref(png),width=width,height=height,complete=True)
    except Exception:
        result['error']=traceback.format_exc()
    s.save(ctx.out/'verification.json',dict(result,finished=True))
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

