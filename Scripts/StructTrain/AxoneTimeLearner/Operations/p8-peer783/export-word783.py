"""Finite owned Word DOCX and PDF sample; no model execution."""
import ctypes as C
from pathlib import Path
import subprocess
import sys
import time
import traceback
import uuid
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer783-source-01');sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_owned_Word_export783' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_tickets_allowed')),'metadata_role')
ctx=s.PeerControl(783,Path(__file__),P,source_files=5)


def sample(path):
    from zipfile import ZipFile, ZIP_DEFLATED
    from xml.etree import ElementTree as ET
    def para(text,align='both',indent=0):
        return f'<w:p><w:pPr><w:spacing w:line="360" w:lineRule="auto"/><w:ind w:firstLine="{indent}"/><w:jc w:val="{align}"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="28"/></w:rPr><w:t>{text}</w:t></w:r></w:p>'
    def math(text):
        return f'<m:r><m:t>{text}</m:t></m:r>'
    head=para('Проверка временной шкалы','center')
    body=para('Частота расчёта задаёт шаг времени. Для перевода номера такта в секунды используют формулу',indent=709)
    eq=f'<w:p><w:pPr><w:tabs><w:tab w:val="center" w:pos="4677"/><w:tab w:val="right" w:pos="9354"/></w:tabs><w:spacing w:before="240" w:after="240"/></w:pPr><w:r><w:tab/></w:r><m:oMath>{math("t = ")}<m:f><m:num>{math("n")}</m:num><m:den>{math("f")}</m:den></m:f></m:oMath><w:r><w:rPr><w:rFonts w:ascii="Times New Roman"/><w:sz w:val="28"/></w:rPr><w:tab/><w:t>(1)</w:t></w:r></w:p>'
    note=para('где n — номер такта от начала окна, f — частота расчёта в герцах. В таблице 1 приведён шаг времени для выбранной частоты.')
    borders=''.join(f'<w:{e} w:val="single" w:sz="6" w:color="000000"/>' for e in ('top','bottom','left','right','insideH','insideV'))
    rows=''.join('<w:tr>'+''.join('<w:tc><w:tcPr><w:tcW w:w="4677" w:type="dxa"/></w:tcPr>'+para(cell,'center')+'</w:tc>' for cell in pair)+'</w:tr>' for pair in [('Частота, кГц','Шаг, мкс'),('20','50')])
    table=f'<w:tbl><w:tblPr><w:tblW w:w="9354" w:type="dxa"/><w:tblBorders>{borders}</w:tblBorders></w:tblPr><w:tblGrid><w:gridCol w:w="4677"/><w:gridCol w:w="4677"/></w:tblGrid>{rows}</w:tbl>'
    xml=f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><w:body>{head}{body}{eq}{note}{para("Таблица 1 — Шаг расчёта","left")}{table}{para("Один такт на этой сетке соответствует 50 мкс.",indent=709)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:bottom="1134" w:left="1701" w:right="850" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>'
    ET.fromstring(xml)
    with ZipFile(path,'x',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml',xml)




def worker():
    result=dict(complete=False,models_executed=False,documents_opened=False,renderer_qualified=False)
    api=None;job=None;process=None;assigned=False;resumed=False
    try:
        own,_=ctx.declaration()
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        api=_Windows();exe=Path(P['word_path'])
        s.need(s.record(exe)==P['word_record'],'exact_observed_Word_binary')
        memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
        s.need(memory.available_physical>=1536*1024**2,'available_memory_for_probe')
        folder=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-word783-sample-01');folder.mkdir()
        doc=folder/'Sample.docx';sample(doc);before=s.record(doc)
        name='Local\\AxoneWordProbe783-'+str(uuid.uuid4());job=api.create_job(None,name);api.check(job)
        limits=api.Limits();limits.basic.flags=8712;limits.basic.processes=8;limits.job_memory=1024**3
        api.check(api.set_job(job,9,C.byref(limits),C.sizeof(limits)))
        s.save(ctx.out/'word-limits-before.json',api.limits(job))
        startup=api.Startup();startup.cb=C.sizeof(startup);startup.flags=1;startup.show=0
        process=api.Process();command=C.create_unicode_buffer(subprocess.list2cmdline([str(exe),'/x','/q','/a',str(doc)]))
        api.check(api.create_process(str(exe),command,None,None,False,4|0x08000000,None,str(ctx.out),C.byref(startup),C.byref(process)))
        api.check(api.assign(job,process.process));assigned=True
        belongs=api.W.BOOL();api.check(api.in_job(process.process,job,C.byref(belongs)))
        identity=api.identity(process.process)
        s.need(belongs.value and Path(identity['executable']).samefile(exe),'owned_actual_Word_before_resume')
        s.save(ctx.out/'word-owned-process.json',dict(identity,pid=int(process.pid),job_name=name,suspended_until_limits_applied=True))
        s.need(api.resume(process.thread)!=0xffffffff,'resume_Word');resumed=True;api.close(process.thread);process.thread=None
        user=C.WinDLL('user32',use_last_error=True);callback_type=C.WINFUNCTYPE(api.W.BOOL,api.W.HWND,api.W.LPARAM)
        user.EnumWindows.argtypes=[callback_type,api.W.LPARAM];user.EnumWindows.restype=api.W.BOOL
        user.GetWindowThreadProcessId.argtypes=[api.W.HWND,C.POINTER(api.W.DWORD)];user.GetWindowThreadProcessId.restype=api.W.DWORD
        user.GetClassNameW.argtypes=[api.W.HWND,api.W.LPWSTR,C.c_int];user.GetClassNameW.restype=C.c_int
        user.PostMessageW.argtypes=[api.W.HWND,api.W.UINT,api.W.WPARAM,api.W.LPARAM];user.PostMessageW.restype=api.W.BOOL
        windows=[]
        @callback_type
        def observe(hwnd,_):
            pid=api.W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(pid))
            if pid.value==process.pid:
                value=C.create_unicode_buffer(256);user.GetClassNameW(hwnd,value,256)
                if value.value=='OpusApp':windows.append(int(hwnd))
            return True
        deadline=time.monotonic()+90
        while time.monotonic()<deadline and api.running(process.process) and not windows:
            user.EnumWindows(observe,0)
            if not windows:time.sleep(.25)
        s.need(windows,'own_Word_main_window_observed')
        hwnd=windows[0];pid=api.W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(pid))
        s.need(pid.value==process.pid and api.identity(process.process)['creation_filetime']==identity['creation_filetime'],'same_owned_window_before_close')
        s.save(ctx.out/'word-window.json',dict(hwnd=hwnd,pid=int(pid.value),class_name='OpusApp',sample=str(doc)))
        observed=[]
        @callback_type
        def describe(h,_):
            owner=api.W.DWORD();user.GetWindowThreadProcessId(h,C.byref(owner))
            if owner.value==process.pid:
                label=C.create_unicode_buffer(256);user.GetClassNameW(h,label,256)
                item=[int(h),label.value]
                if label.value in ('NUIDialog','#32770','OpusApp'):
                    text=C.create_unicode_buffer(256)
                    user.GetWindowTextW.argtypes=[api.W.HWND,api.W.LPWSTR,C.c_int]
                    user.GetWindowTextW(h,text,256)
                    item.append(text.value if label.value!='OpusApp' else ('sample' if 'Sample' in text.value else 'no sample title'))
                observed.append(item)
            return True
        time.sleep(12)
        user.EnumWindows(describe,0)
        result.update(owned_windows=observed)
        s.need(api.running(process.process) and api.identity(process.process)['creation_filetime']==identity['creation_filetime'],'same_process_after_wait')
        result.update(sample_docx=before)
        helper=Path(r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe')
        run=subprocess.run([str(helper),'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',
            str(OWN/'render-owned783.ps1'),str(process.pid),str(identity['creation_filetime']),str(hwnd),str(folder)],
            timeout=55,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
        result.update(helper_exit=run.returncode,stdout=run.stdout[:2048].decode(errors='replace'),stderr=run.stderr[:4096].decode(errors='replace'))
        user.GetWindowThreadProcessId(hwnd,C.byref(pid))
        s.need(pid.value==process.pid and api.identity(process.process)['creation_filetime']==identity['creation_filetime'],'same_owned_frame_after_export')
        api.check(user.PostMessageW(hwnd,0x10,0,0))
        deadline=time.monotonic()+30
        while time.monotonic()<deadline and api.pids(job):time.sleep(.25)
        s.need(not api.pids(job),'own_Word_job_naturally_closed')
        code=api.W.DWORD();api.check(api.exit_code(process.process,C.byref(code)))
        s.need(code.value==0 and s.record(exe)==P['word_record'],'natural_zero_exit_and_unchanged_binary')
        s.need(run.returncode==0 and s.record(doc)==before,'helper_and_unchanged_input')
        for filename,magic in [('Sample.pdf',b'%PDF-'),('Page1.png',bytes.fromhex('89504e470d0a1a0a'))]:
            file=folder/filename
            s.need(512<file.stat().st_size<8000000 and file.read_bytes().startswith(magic),'bounded_render_output')
            result[filename]=s.record(file)
        result.update(documents_opened=True,sample_rendered=True,visual_review_pending=True)
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            word_identity=identity,word_pid=int(process.pid),word_job=name,word_returncode=int(code.value),
            word_resumed_after_limits=True,own_window_observed=True,natural_Word_closure=True)
    except Exception:result['error']=traceback.format_exc()
    finally:
        if 'folder' in locals() and (folder/'phase.log').exists() and (folder/'phase.log').stat().st_size<32768:
            result['phases']=(folder/'phase.log').read_text(encoding='utf-8')
        if api and process:
            if assigned and api.pids(job):
                api.check(api.terminate_job(job,1));result['own_probe_force_closed']=True
                deadline=time.monotonic()+10
                while time.monotonic()<deadline and api.pids(job):time.sleep(.1)
                result['word_job_all_processes_closed']=not api.pids(job)
            if process.process and api.running(process.process):
                if assigned:api.terminate_job(job,1)
                else:api.terminate_process(process.process,1)
                api.wait(process.process,10000);result['own_probe_force_closed']=True
            if process.thread:api.close(process.thread)
            if process.process:api.close(process.process)
        if api and job:api.close(job)
    result.update(finished=True,word_assigned_before_resume=assigned and resumed)
    s.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
