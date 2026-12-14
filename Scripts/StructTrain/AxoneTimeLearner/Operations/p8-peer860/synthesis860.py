"""Produce a versioned final scientific manuscript from closed sources."""
import csv, sys, subprocess, traceback, shutil, struct
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer860-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_final860' and P['node']=='AQUA3060' and
       all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed','new_claims_allowed','new_tickets_allowed')),'role')
ctx=s.PeerControl(860,Path(__file__),P,source_files=7)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews')
OUT=D/'p8-final860-01'
office=D/'p8-lo784-01'/'office'


def worker():
    v=dict(complete=False,models_executed=False,final_report=True)
    try:
        own,_=ctx.declaration()
        from report_text860 import compose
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
        evidence={}
        for tag,(o,h) in P['proofs'].items():
            folder=s.C/f'p8-peer{tag}-aqua3060-01'
            for name,sha in [('owner.json',o),('verification.json',h)]:
                f=folder/name
                s.need(s.record(f)['sha256']==sha,'evidence_'+tag)
            s.need(s.natural(s.read(folder/'owner.json')),'owner')
            record=s.read(folder/'verification.json')
            s.need(record['complete'],'complete_'+tag)
            evidence[tag]=record
            if tag in ('792','793','794'):
                r=record['reading'];s.need(s.ref(r['path'])==r,'reconstruction')
                shutil.copyfile(r['path'],src/Path(r['path']).name)
        s.need(evidence['792']['exact_lags']==[2] and all(evidence[t]['closed_loop_baseline_verified'] for t in ('793','794')),'probe')
        inventory=evidence['828']['gate']['inventory']
        s.need(inventory['expected']==inventory['observed']==24 and not inventory['failed_test_ids'] and
               evidence['828']['assertions_passed'] and not evidence['828']['independent_Test_executed'],'native')
        for q in evidence['842']['cases']:
            s.need(q['train']['learning_presentations']==120 and q['output_spikes']==q['joint_output_spikes']==0,'activity')
        images['circuit']=copy('p8-stem837-scientific-01','Figures/circuit.png')
        e='p8-pairs852-scientific-01';f='p8-ledger850-scientific-01'
        for key in ('fronts','gain','static'):images[key]=copy(e,key+'.png')
        rows={}
        for base,names in [(e,['inputs','comparisons','static','paths']),(f,['managed','two_receivers','partial_test','jobs','activity','teacher','test','ranges','actors'])]:
            for name in names:
                with copy(base,'Tables/'+name+'.csv').open(encoding='utf-8-sig',newline='') as stream:
                    rows[name]=list(csv.DictReader(stream))
        s.need(len(rows['jobs'])==18 and len(rows['paths'])==232 and len(rows['static'])==12,'source_counts')
        import collections
        def exact(path,sha):
            s.need(s.record(path)['sha256']==sha,'source_'+path.name)
            shutil.copyfile(path,src/(path.parent.name+'-'+path.name))
            s.need(s.record(src/(path.parent.name+'-'+path.name))==s.record(path),'copy')
            return s.read(path)
        key='p8-evaluation613-n15-span200-r01-seq-01'
        tests={25:exact(D/'p8-whole-Evaluation527-reading-01/independent-reading.json','b5ca8b1e65d903e1561001ae95645bedf18ec600815d1379844a55fb6f937622'),
            200:exact(D/'p8-frozen616-span200-independent-01'/key/'independent-whole-Evaluation-reading.json','a4f9d33ff7905d1fe5e600e0ed1da0dbd80096a15f7fcdbf782327c382081556'),
            480:exact(D/'p8-full-frozen480-reader711-01/independent-whole-Evaluation-reading.json','7e725ec601a8b62cdda8db109e2bc848e7eaff60132201d044729b6da0e00cd6')}
        fpbase=D/'p8-fp-timing853-scientific-01'
        fm=exact(fpbase/'manifest.json','9d3ed774a440fb7a03548603d5894c539d17b3028b2b434611a93be47d95b1f8')
        summary=exact(fpbase/'summary.json',fm['files']['summary.json']['sha256'])
        s.need(summary['TN_minimum_span']==14 and [q['span'] for q in summary['rows']]==[1,12,13],'timing')
        for q in rows['jobs']:
            if q['status']=='closure_pending':
                s.need(q['ms'] in ('200','480'),'missing')
                q.update(status='full_read',proof='847' if q['ms']=='200' else '711')
        s.need(collections.Counter(q['status'] for q in rows['jobs'])=={'full_read':6,'partial_timeout':12},'closed')
        def write(name,data):
            with (OUT/name).open('x',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
        write('Jobs.csv',rows['jobs'])
        final=[]
        for m in rows['managed']:
            ms=int(m['ms']);q=dict(m)
            if ms in tests:
                x=tests[ms];r,=x['recipients'];t=r['primary_Test'];hist=r['historical_readout']
                data=[j for j in x['rows']['R01'] if j['phase']=='IndependentTest']
                counts=collections.Counter(tuple(j['terminal_packet_counts']) for j in data)
                s.need(x['complete'] and x['windows']==266 and len(data)==257 and
                    (t['TP'],t['FP'],t['FN'],t['TN'])==((1,2,0,254) if ms==25 else (1,0,0,256)) and
                    hist['criterion_satisfied'] and hist['TP']==1 and hist['TN']==7 and r['cold_native_waveform_equal_to_primary_target']
                    and r['cold_spike_onsets_equal_to_primary_target'] and not t['target_trials_with_outside_spikes']
                    and max(len(j['native_spike_onset_ticks']) for j in data)==1,'metrics')
                q.update(test_windows=257,history_windows=8,cold_windows=1,cold_equal=True,**{j:t[j] for j in ('TP','FP','FN','TN','criterion_satisfied')},
                    extra_count_windows=257-counts[(4,)*4],multiple_responses=0)
            else:
                z,=[u for u in rows['partial_test'] if u['phase']=='IndependentTest' and u['ms']==str(ms)]
                q.update(test_windows=z['complete_windows'],history_windows=0,cold_windows=0,cold_equal=None,TP=None,FP=None,FN=None,TN=None,criterion_satisfied=None,
                    extra_count_windows=int(z['windows_5_each'])+int(z['windows_6_each']),multiple_responses=int(z['multiple']))
            final.append(q)
        write('FiveSpans.csv',final)
        v['structure']=compose(OUT,images,*(s.read(copy(n,'Results.json')) for n in (a,b,c)),rows)
        s.need(v['structure']==dict(tbl=7,oMath=2,drawing=9,pageBreakBefore=22),'docx_structure')
        doc=OUT/'Report.docx';original=s.record(doc)
        def run(k,args):
            r=subprocess.run([str(x) for x in args],cwd=OUT,timeout=220,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
            v[k]=dict(exit=r.returncode,stdout=r.stdout[:2048].decode('cp866',errors='replace'),stderr=r.stderr[:2048].decode('cp866',errors='replace'))
            s.need(r.returncode==0,k)
        run('conversion',[office/'program'/'soffice.com','-env:UserInstallation='+(ctx.out/'profile').as_uri(),
                          '--headless','--nologo','--nodefault','--norestore','--convert-to','pdf:writer_pdf_Export','--outdir',OUT,doc])
        s.need(20000<(OUT/'Report.pdf').stat().st_size<16000000,'pdf_size')
        run('render',[r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe','-NoProfile','-NonInteractive',
                      '-ExecutionPolicy','Bypass','-File',OWN/'pages854.ps1',OUT])
        count=int(v['render']['stdout'].strip())
        for i in range(1,count+1):
            f=OUT/f'Page{i:02}.png'
            s.need(10000<f.stat().st_size<5000000 and struct.unpack('>II',f.read_bytes()[16:24])==(1240,1754),'page_dimensions')
            f.rename(pages/f.name)
        verify();s.need(s.record(doc)==original,'immutable_docx')
        s.save(src/'recipe.json',dict(root=own['root_commit'],bin=own['bin_commit'],policy=P,scope='final',pages=count,
                structure=v['structure'],full_goal_complete=False))
        members={p.relative_to(OUT).as_posix():s.record(p) for p in OUT.rglob('*') if p.is_file()}
        s.need(sum(rec['bytes'] for rec in members.values())<32*s.MIB,'size_bound')
        s.save(OUT/'manifest.json',dict(kind=P['kind'],destination=P['destination'],files=members,models_executed=False,final_report=True))
        v.update(complete=True,manifest=s.ref(OUT/'manifest.json'),page_count=count)
    except Exception:v['error']=traceback.format_exc()
    s.save(ctx.out/'verification.json',dict(v,finished=True))
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
