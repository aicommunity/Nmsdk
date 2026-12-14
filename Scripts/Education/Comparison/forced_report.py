"""Cross-check full MAT timing with each CSV. Reconstruct the factor contrasts per event."""
from native_forced import (Path,sys,read_rows,np,table,checksum,
                           target,root,series,report,jobs,decode,sample,cells,assess)
import gzip,hashlib
from paper_chart import Chart,muted,blue,rust,ink

def exported(base):
    src=base/'return-bits.csv'
    direct=root/'MATLAB/Direct'
    files={r['series']:r for r in read_rows(direct/'Archive-Index.csv')}
    edges=read_rows(src)
    ledger=[]
    for batch,s in series.items():
        parts={r['signal']:r for r in read_rows(direct/files[s]['ledger']) if r['series']==s}
        for name in sorted({r['signal'] for r in edges if r['batch']==batch}):
            values=[r for r in edges if r['batch']==batch and r['signal']==name]
            file=direct/'Signals'/s/(name+'.csv.gz')
            with gzip.open(file) as stream:
                h=hashlib.file_digest(stream,'sha256').hexdigest()
            assert h==parts[name]['first_sha256']==parts[name]['second_sha256']
            t,y=np.loadtxt(file,delimiter=',').T
            assert y[0]==0 and set(y)=={0.,1.}
            ix=np.flatnonzero(np.diff(y,prepend=0.))
            assert np.array_equal(ix+1,[int(r['index']) for r in values])
            assert np.array_equal(y[ix],[int(r['level']) for r in values])
            assert all(int(r['samples'])==len(t) for r in values)
            v=np.array([float(r['time_s']) for r in values])
            err=abs(t[ix]-v)
            ledger.append([batch,s,name,len(t),len(v),np.count_nonzero(err),np.max(err),h])
    assert len(ledger)==15
    with (target/'Timed-Inputs.csv.gz').open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        writer.write(src.read_bytes())
    table(report+'/Timing','batch series signal samples edges rounded max_error_s csv_sha256',ledger)

def metrics(base,src):
    runs=read_rows(target/'Runs.csv')
    actual=read_rows(target/'Comparison.csv')
    grouped={};records=[];deltas=[];changes=[];combined=[]
    for batch,name,b,hz,events,_ in jobs(src):
        selected=[r for r in runs if r['batch']==batch and int(r['Hz'])==hz and r['repeat']=='1']
        motor={}
        for r in selected:
            mode=r['mode']
            path=base/batch/str(hz)/mode/'1'
            with np.load(path/'states.npz') as data:q=dict(data)
            assert checksum(q)==r['arrays_sha256']
            motor[mode]=checksum({k:v for k,v in q.items() if k.startswith('NMotor.')})
            for k in cells:
                on,off=decode(sample(q,k),hz)
                m=events[k][::2]
                vals=assess(m,on,.15,1.)
                entry,=[s for s in actual if (s['batch'],int(s['Hz']),s['mode'],s['cell'])==(batch,hz,mode,k)]
                assert int(entry['paired_0p25ms'])==vals[8]
                match=len(on)==len(m)
                errors=1000*(on-m) if match else None
                if match:
                    grouped[batch,hz,mode,k]=errors
                    for i,(t,u,err) in enumerate(zip(m,on,errors)):
                        t_off=events[k][2*i+1] if 2*i+1<len(events[k]) else None
                        u_off=off[i] if i<len(off) else None
                        width=1000*((u_off-u)-(t_off-t)) if t_off is not None and u_off is not None else ''
                        records.append([batch,hz,mode,k,i+1,t,u,err,width])
                off_ref=events[k][1::2]
                same_widths=match and len(off_ref)==len(off)
                width_err=((off-on[:len(off)])-(off_ref-m[:len(off_ref)]))*1e3 if same_widths else None
                deltas.append([batch,hz,mode,k,len(m),len(on),vals[8],
                   np.abs(errors).max() if match else '',np.abs(width_err).max() if same_widths else '',
                   int(np.sum(np.abs(errors)>.25)) if match else '',vals[11],vals[12],vals[13]])
        if 'chain' in motor:
            assert motor['middle']==motor['chain']==motor['chain-forward']
            assert motor['mean']==motor['chain-return']==motor['chain-both']
            assert motor['mean']!=motor['middle']
            for a,z in [('middle','mean'),('middle','chain'),('mean','chain-both'),('chain','chain-return'),
                        ('chain','chain-forward'),('chain-return','chain-both'),('chain-forward','chain-both')]:
                for k in cells:
                    start=grouped[batch,hz,a,k]
                    end=grouped[batch,hz,z,k]
                    changes.append([batch,hz,k,a,z,motor[a]==motor[z],len(start),
                        np.sum(abs(start)<=.25),np.sum(abs(end)<=.25),np.max(abs(start)),np.max(abs(end)),
                        np.max(abs(start-end)),np.sqrt(np.mean((start-end)**2))])
    for k in cells:
        for hz in [8000,32000]:
            for mode in ['middle','mean']:
                a,z=[grouped[b,hz,mode,k] for b in ('newlong','n05precision')]
                combined.append([hz,k,mode,len(a),np.sum(abs(a)<=.25),np.sum(abs(z)<=.25),np.max(abs(a)),np.max(abs(z)),np.max(abs(a-z))])
    table(report+'/Events','batch Hz mode cell index matlab_s cpp_s delta_ms delta_duration_ms',records)
    table(report+'/Errors','batch Hz mode cell count_matlab count_native matched max_error_ms max_duration_error_ms outside first_bad_index bad_matlab_ms bad_native_ms',deltas)
    table(report+'/Factors','batch Hz cell first second same_motor count matched1 matched2 max1_ms max2_ms max_change_ms rms_change_ms',changes)
    table(report+'/Solver','Hz cell mode count matched7 matched9 max7_ms max9_ms max_change_ms',combined)
    chart(grouped)

def chart(grouped):
    q=Chart(1220,862)
    q.label(44,50,'N05. Время разрядов клетки Реншоу',30,weight=700)
    q.label(45,86,'Схема 2021 года, 50 Гц. Возврат на мотонейрон задан по данным Simulink с относительным допуском 10⁻⁹.',18,muted)
    q.rect(45,115,16,16,blue)
    q.label(72,129,'Отклонение до 0,25 мс включительно',17)
    q.rect(420,115,16,16,rust)
    q.label(448,129,'Отклонение свыше 0,25 мс',17)
    q.label(1173,129,'Одна отметка соответствует одному разряду',16,muted,'end')
    rows=[('middle','Обе записи, середина'),('mean','Обе записи, среднее'),
          ('chain','Цепь, середина'),('chain-return','Среднее на возврате'),
          ('chain-forward','Среднее на прямой связи'),('chain-both','Среднее на обеих связях')]
    for j,hz in enumerate([32000,64000]):
        y=182+j*292
        q.label(45,y,str(hz//1000)+' кГц',22,weight=700)
        q.label(618,y-10,'Номер разряда',16,muted,'middle')
        q.label(1027,y+9,'Совпало',16,muted,'middle')
        q.label(1141,y-10,'Максимум',16,muted,'middle')
        q.label(1141,y+9,'|Δt|, мс',16,muted,'middle')
        for k in (1,20,40,60,80,100,124):
            q.label(295+(k-.5)*5.25,y+12,k,14,muted,'middle')
        for i,(mode,title) in enumerate(rows):
            values=abs(grouped['n05precision',hz,mode,'Renshaw'])
            assert len(values)==124
            z=y+37+36*i
            q.label(45,z+5,title,17)
            for k,value in enumerate(values):
                q.rect(295+k*5.25,z-10,4.4,20,blue if value<=.25 else rust)
            n=int(np.sum(values<=.25))
            q.label(1027,z+5,str(n)+'/124',17,ink,'middle',700 if n==124 else 400)
            q.label(1141,z+5,format(max(values),'.4f').replace('.',','),17,ink,'middle')
            if i==1:q.line(45,z+18,1180,z+18)
    q.line(45,735,1173,735)
    q.label(45,765,'В первых двух строках каждого блока входы обеих клеток записаны в Simulink. В остальных строках',17,muted)
    q.label(45,792,'клетка Реншоу получает выход мотонейрона PulseLib. Проводимость рассчитывается в середине шага',17,muted)
    q.label(45,819,'либо усредняется за шаг на указанных связях. Начало каждого разряда сопоставлено по порядковому номеру.',17,muted)
    q.save('N05-Forced.svg')

if __name__=='__main__':
    dest,base=[Path(p) for p in sys.argv[1:]]
    exported(base)
    metrics(dest,base)
