"""N03. Compare every pair and measure residual dendritic potential before each pulse."""
import gzip
from itertools import combinations
from inertia import checksum, out, protocol, events
from campaign import root, csv, json, np, hashlib, table

direct=root/'MATLAB/Direct'
folder='Results/Inertia/Summation/'

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def signal(series,name,port):
    key,=[r['key'] for r in rows(direct/'Ports/015/ports.csv')
          if r['block'].partition('/')[2]==name and int(r['port'])==port]
    raw=gzip.decompress((direct/'Signals'/series/(key+'.csv.gz')).read_bytes())
    source='N03-Repeat' if '_tol' in series else 'Signal-Repeat'
    record,=[x for x in rows(direct/(source+'.csv')) if x['series']==series and x['signal']==key]
    assert hashlib.sha256(raw).hexdigest()==record['first_sha256']==record['second_sha256']
    t,x=np.loadtxt(raw.splitlines(),delimiter=',').T
    assert np.isfinite(x).all() and np.all(np.diff(t)>=0) and t[0]==0 and t[-1]==10
    return t,x

def residual(t,v,on,stop):
    # Include the potential at the rising edge, before the next finite-width drive.
    before=np.interp(on,t,v)
    for i,(start,end) in enumerate(zip(on,np.r_[on[1:],stop])):
        span=(t>=start)&(t<end)
        y=v[span]
        j=y.argmax()
        yield [i+1,start,before[i],y[j],y[j]-before[i],1000*(t[span][j]-start)]

def main():
    repeat=rows(out/'Repeat.csv')
    previous=rows(out/'Dendrite.csv')
    pairs=[]; summary=[]; pulses=[]; growth=[]; transfer=[]; four=[]
    for b in json.loads(protocol.read_text())['batches']:
        if b['kind']!='capacity':continue
        group=b['group']
        stop=b['stop_s']
        for suffix in ('','_tol'):
            series='015-'+b['mode']+suffix+'-0'
            ti,stim=signal(series,'Two-output Pulse Generator',b['port'])
            on=events(ti,stim)
            off=ti[1:][(stim[:-1]>.5)&(stim[1:]<=.5)]
            assert np.allclose(on,np.arange(5,5+b['active_s'],b['interval_s']),atol=1.e-10,rtol=0)
            assert np.max(abs(off-on-.001))<1.e-10
            for case in b['cases']:
                uid=case['id']
                u,w=signal(series,case['cell'],3)
                for hz in b['hz']:
                    with np.load(out/f'{group}-{uid}-{hz}.npz') as raw:
                        a=dict(raw)
                    logs=[x for x in repeat if x['group']==group and x['cell']==uid and int(x['Hz'])==hz]
                    assert [x['trial'] for x in logs]==['1','2']
                    assert {x['numeric_sha256'] for x in logs}=={checksum(a)}
                    t=a['end_s']
                    edges=np.rint(on*hz).astype(int)
                    expected=np.zeros(len(t))
                    for i in edges:expected[i:i+hz//1000]=1
                    assert np.array_equal(a['input'],expected)
                    part=(t>=on[0])&(t<stop)
                    q=t[part]
                    data={'MATLAB':np.interp(q,u,w),'PulseLib':a['dendrite_au'][part],
                          'NArticleNeuron':a['ref_dendrite_au'][part]}
                    meta=[series,group,uid,hz]
                    keep=(u>=on[0])&(u<stop)
                    for model,field in [('PulseLib','dendrite_au'),('NArticleNeuron','ref_dendrite_au')]:
                        values=np.interp(u,t,a[field])
                        back=np.interp(q,u,values)
                        interp=back-data[model]
                        numeric=data['MATLAB']-back
                        assert np.allclose(interp+numeric,data['MATLAB']-data[model],rtol=0,atol=1.e-16)
                        k=np.argmax(abs(data['MATLAB']-data[model]))
                        transfer.append(meta+[model,abs(values[keep]-w[keep]).max(),abs(interp).max(),
                                              q[k],interp[k],numeric[k],data['MATLAB'][k]-data[model][k]])
                    maximum=[]
                    for left,right in combinations(data,2):
                        diff=abs(data[left]-data[right])
                        maximum.append(diff.max())
                        if left=='MATLAB':
                            old,=[r for r in previous if r['series']==series and r['group']==group and
                                  r['cell']==uid and int(r['Hz'])==hz and r['implementation']==right]
                            assert diff.max()==float(old['max_error_au'])
                        bad=np.flatnonzero(diff>.0005)
                        pairs.append(meta+[left,right,len(q),diff.max(),np.sqrt(np.mean(diff**2)),
                                           q[diff.argmax()],q[bad[0]] if len(bad) else None,len(bad)])
                    summary.append(meta+maximum+[max(maximum),max(maximum)<=.0005])
                    if suffix and hz==32000:
                        for model,(clock,v) in {'MATLAB':(u,w),'PulseLib':(t,a['dendrite_au']),
                                                'NArticleNeuron':(t,a['ref_dendrite_au'])}.items():
                            measures=list(residual(clock,v,edges/hz,stop))
                            pulses.extend(meta+[model]+r for r in measures)
                            peaks=[]
                            for i in [0,3]:
                                start=edges[i]/hz
                                segment=(clock>=start)&(clock<start+.15)
                                peaks.append(v[segment].max())
                            four.append(meta+[model,b['interval_s'],*peaks,peaks[1]/peaks[0],measures[3][2]])
                            first,last=measures[0],measures[-1]
                            growth.append(meta+[model,len(on),first[3],last[2],last[3],last[3]/first[3]])
    assert len(summary)==48 and len(pairs)==144 and len(growth)==18
    head='series group cell Hz '
    table(folder+'Pairs',head+'left right samples maximum_au rms_au worst_s first_outside_s outside',pairs)
    table(folder+'Comparison',head+'MP MA PA maximum_au pass',summary)
    table(folder+'Pulses',head+'model pulse start_s residual_au peak_au increment_au delay_ms',pulses)
    table(folder+'Growth',head+'model inputs first_peak_au last_residual_au last_peak_au peak_ratio',growth)
    table(folder+'FirstFour',head+'model interval_s first_peak_au fourth_peak_au ratio fourth_residual_au',four)
    table(folder+'Sampling',head+'model max_at_solver_au max_resampling_au worst_s resampling_au remainder_au total_au',transfer)
    for r in growth:
        if r[4]=='MATLAB':print(*r[1:3],*r[5:])
    for hz in [4000,8000,16000,32000]:
        for tol in (False,True):
            subset=[r for r in summary if r[3]==hz and ('tol' in r[0])==tol]
            print(hz,tol,sum(r[-1] for r in subset),max(r[-2] for r in subset))

def figure():
    import pymupdf as pdf
    page=pdf.open()
    p=page.new_page(width=930,height=530)
    ink=(.09,.18,.27)
    grid=(.81,.85,.87)
    def label(x,y,text,size=13,color=ink):
        p.insert_text((x,y),text,fontsize=size,fontname='arial',fontfile='C:/Windows/Fonts/arial.ttf',color=color)
    label(30,38,'Временная суммация в дендрите',24)
    label(30,66,'Потенциал в условных единицах за первые 150 мс после каждого из четырёх импульсов',15)
    for row,(uid,top,scale,col) in enumerate([('Mixed',130,.03,(.08,.35,.60)),('Slow',330,.0025,(.00,.47,.40))]):
        label(30,top-34,'Ёмкость дендрита '+('1 нФ' if row==0 else '100 нФ'),16,col)
        for k,period in enumerate([150,300,600]):
            left=102+268*k
            label(left+56,top-12,f'Интервал {period} мс')
            for frac in [0,.5,1.]:
                y=top+116*(1-frac)
                p.draw_line((left,y),(left+226,y),color=grid,width=.6)
                if not k:label(26,y+4,format(frac*scale,'.5f').rstrip('0').rstrip('.').replace('.',','),12)
            with np.load(out/f'N03T{period}-{uid}-32000.npz') as data:
                v=data['dendrite_au']
            for i in range(4):
                first=160000+32*i*period-1
                xx=left+58*i
                part=v[first:first+4800]
                idx=sorted(set(range(0,len(part),12))|{int(part.argmax()),len(part)-1})
                points=[(xx+52*j/4800,top+116*(1-part[j]/scale)) for j in idx]
                p.draw_polyline(points,color=col,width=1.5)
                p.draw_circle(points[0],2.4,color=col,fill=col)
                label(xx+21,top+135,str(i+1),12)
    label(30,495,'Точка показывает потенциал перед импульсом. Цифры обозначают порядковый номер импульса.',14)
    label(30,517,'PulseLib, 32 кГц. Шкалы потенциала различаются. Промежутки между окнами пропущены.',13)
    p.get_pixmap(matrix=pdf.Matrix(1.7,1.7)).save(root/folder/'FirstFour.png')
    page.close()

if __name__=='__main__':
    main()
    import sys
    if sys.argv[1:]==['figure']:figure()
