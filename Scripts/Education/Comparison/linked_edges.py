"""Verify the intercellular transition schedule in the actual native components."""
from linked_grid import (out,base,read,unique,check,oscillation,inertia,metrics,validate_inputs,matlab,events,
                         np,json,Path,subprocess,io,digest,checksum,table,anchors,sys)
from native import xml,setp
from native_forced import decode,sample

def seed(program,pair,hz):
    raw=subprocess.check_output([program,str(hz),pair])
    x=np.loadtxt(io.BytesIO(raw))
    ticks=x[:,0].astype(int)
    check(x.shape[1]==8 and np.array_equal(ticks,x[:,0]) and np.all(np.diff(ticks)>0)
          and ticks[0]>=0 and ticks[-1]<hz and np.all(x[:,7]<8),pair)
    waves={}
    for pos,col in [('A',1),('B',4)]:
        v=np.full((hz,3),-1.)
        v[ticks,1:]=x[:,col+1:col+3]
        v[:,0]=np.cumsum((v[:,1]>=0).astype(int)-(v[:,2]>=0).astype(int))
        check(np.array_equal(v[ticks,0],x[:,col]) and np.isin(v[:,0],[0.,1.]).all() and
              np.all((v[:,1:]==-1.)|((v[:,1:]>=0)&(v[:,1:]<=1/hz))),pair)
        decode(v,hz)
        waves[pair+pos]=v
    return raw,waves

def prepare(d,b,hz,waves):
    oscillation.prepare(d,b,hz)
    doc=inertia.read(d/'Model_00.xml')
    comp=doc.find('Model/Components')
    links=doc.find('Model/Links')
    def connect(src,prop,dst,slot):
        row=next((x for x in links if x.find('Item').text==src and x.find('Item').get('Name')==prop),None)
        if row is None:
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=src
        xml.SubElement(row,'Connector',Type='ULinkSide',Name=slot,Index='-1').text=dst
    for pair in ('Six','Long'):
        for name,value in [('Level',waves[pair+'B'][:,:1]),('Times',waves[pair+'B'][:,1:])]:
            key=pair+name
            path=d/(key+'.ini')
            lines=[]
            for i in np.r_[0,np.flatnonzero(np.any(np.diff(value,axis=0)!=0,axis=1))+1]:
                line=','.join(format(s,'.17g') for s in value[i])
                lines.append(f'[{(i+.5)/hz:.17g}]\nValue={{{line}}}\n')
            lines.append('[2]\nValue={'+','.join('0' for _ in value[0])+'}\n')
            path.write_text(''.join(lines),encoding='ascii')
            gen=xml.Element(key,Class='NFileGenerator')
            params=xml.SubElement(gen,'Parameters')
            setp(gen,FileName=path.resolve().as_posix(),Activity=True)
            params.find('FileName').set('Type','s')
            comp.insert(0,gen)
            connect(key,'Output','Recorder','InputMatrixData')
    for cell in b['cases']:
        uid=cell['id']
        obj=comp.find('N'+uid)
        setp(obj,LTZoneClassName='NPulseLTZoneProfile')
        obj.find('Components/LTZone').set('Class','NPulseLTZoneProfile')
        for site,src in zip(cell['sites'],cell['sources']):
            if src=='PGenerator':continue
            mem='Dendrite1_'+str(4-abs(site)) if abs(site)<4 else 'Soma1'
            part=obj.find('Components/'+mem)
            setp(part,SynapseClassName='NPulseSynapseEdges')
            for syn in part.find('Components'):
                if syn.tag.startswith(('ExcSynapse','InhSynapse')):
                    syn.set('Class','NPulseSynapseEdges')
                    setp(syn,UseMeanConductance=True)
            dst='N'+uid+'.'+mem+('.InhSynapse1' if site<0 else '.ExcSynapse1')
            source='N'+src+'.LTZone'
            row,=[e for e in links if e.find('Item').text==source and e.find('Item').get('Name')=='Output']
            link,=[e for e in row.findall('Connector') if e.text==dst and e.get('Name')=='Input']
            if src.endswith('B'):
                row.remove(link)
                connect(src[:-1]+'Level','Output',dst,'Input')
                connect(src[:-1]+'Times','Output',dst,'InputSwitchOffset')
            else:connect(source,'SwitchOffset',dst,'InputSwitchOffset')
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    oscillation.midpoint.store_pair(doc,d)

def run(work,program,hz,trial):
    d=work/str(hz)/str(trial)
    b=json.loads((out/'Pairs.json').read_text())['batches'][0]
    b['hz']=[hz]
    waves={};seeds={}
    for pair in ['Six','Long']:
        seeds[pair],w=seed(program,pair,hz)
        waves.update(w)
    prepare(d,b,hz,waves)
    for k,data in seeds.items():(d/(k+'.txt')).write_bytes(data)
    q=inertia.capture(inertia.exe,d,hz,in_memory=True)
    check(np.array_equal(np.flatnonzero(q['PGenerator.Output'][:,0]),np.arange(round(.15*hz),round(.151*hz))),hz)
    states={'input':q['PGenerator.Output'][:,0]}
    for pair in ['Long','Six']:
        actual=np.column_stack([q[pair+'Level.Output'],q[pair+'Times.Output']])
        check(np.array_equal(actual,waves[pair+'B']),pair)
        states[pair+'Return']=actual
    for cell in b['cases']:
        uid=cell['id']
        v=sample(q,uid)
        diff=np.flatnonzero((v!=waves[uid]).any(axis=1))
        if diff.size:
            i=diff[0]
            print(uid,len(diff),i,v[i],waves[uid][i],np.max(abs(v-waves[uid])),flush=True)
        states[uid]=v
        states[uid+'Body']=sum(q[f'N{uid}.Soma{j}.{k}Channel.Output'][:,0]
                               for j in range(1,cell['Ns']+1) for k in ['Exc','Inh'])/cell['Ns']
    np.savez_compressed(d/'states.npz',**states)
    for k,v in waves.items():check(np.array_equal(v,states[k]),k)
    print(hz,trial,'all edges identical',flush=True)



def archive(work,program):
    rows=[]
    protocol=json.loads((out/'Pairs.json').read_text())
    protocol['batches'][0]['hz']=[32000,128000]
    protocol.update(signals='Native A to B via LTZone Output and SwitchOffset. Return via measured fixed point, equality required at every tick. Compare to the separate paired Article2022 program.',
                    native='NSPNeuronBio, NPulseLTZoneProfile, NPulseChannelMidpoint, NPulseSynapseEdges with UseMeanConductance for recurrent connections. External input via NPulseSynapseMidpoint.',
                    reference='N02PairTiming mode 3, both Article2022 states advanced only to the earliest change, LocateConductanceCuts enabled.',
                    matlab='OscillationSystem A_tol, ode45, RelTol 1e-7 and 1e-9, MaxStepSize 0.001 s.')
    (out/'Edges.json').write_text(json.dumps(protocol,indent=2)+'\n')
    for hz in [32000,128000]:
        for trial in [1,2]:
            d=work/str(hz)/str(trial)
            check(not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines()),d)
            with np.load(d/'states.npz') as data:
                trace=checksum(data)
                log=[hz,trial,digest(inertia.exe),digest(program),trace,digest(d/'trace.tsv')]
                check(np.array_equal(np.flatnonzero(data['input']),np.arange(round(.15*hz),round(.151*hz))),hz)
                for pair in ['Six','Long']:
                    raw,waves=seed(program,pair,hz)
                    check(raw==(d/(pair+'.txt')).read_bytes(),pair)
                    log.append(digest(d/(pair+'.txt')))
                    for k,v in waves.items():check(np.array_equal(v,data[k]),k)
                    check(np.array_equal(data[pair+'Return'],data[pair+'B']),pair)
                if trial==1:
                    np.savez_compressed(out/f'Edges-{hz}.npz',**dict(data))
                else:check(log[2:]==rows[-1][2:8],log)
                for file in ['Model_00.xml','Parameters_00.xml']:
                    tree=inertia.read(d/file)
                    check(len(tree.findall('.//*[@Class="NPulseLTZoneProfile"]'))==4,file)
                    log.append(digest(d/file))
                rows.append(log)
    table(base+'NativeRuns','Hz trial console_sha256 seed_sha256 numeric_sha256 trace_sha256 six_sha256 long_sha256 model_sha256 parameters_sha256',rows)

def results():
    summary=[];pairs=[]
    for r in anchors():
        if r['group']!='Pairs':continue
        c=r['case']
        i=int(c.endswith('B'))
        for hz in [32000,128000]:
            with np.load(out/f'Edges-{hz}.npz') as data:
                log=[x for x in read(base+'NativeRuns') if int(x['Hz'])==hz]
                check([x['numeric_sha256'] for x in log]==[checksum(data)]*2,log)
                check(np.array_equal(data[c[:-1]+'Return'],data[c[:-1]+'B']),c)
                native=data[c+'Body']
                onset=decode(data[c],hz)[0]
                validate_inputs(r,dict(input=data['input']),hz,False)
            with np.load(out/f'Reference/{c[:-1]}-{hz}-cuts.npz') as ref:
                x=ref['samples']
                log=[z for z in read(base+'ReferenceRuns') if (z['pair'],int(z['Hz']),z['policy'])==(c[:-1],hz,'cuts')]
                check([z['array_sha256'] for z in log]==[checksum(ref)]*2,log)
            idx=np.flatnonzero(np.diff(x[:,i+2],prepend=0)>0)
            article=idx/hz+x[idx,i+4]
            grid=np.arange(hz+1)/hz
            for e in [7,9]:
                t,y=matlab(r,e,3)
                m=events(*matlab(r,e,1))
                signals=[(t,y/int(r['Ns'])),(grid,np.r_[0,native]),(grid,np.r_[0,x[:,i]])]
                spikes=[m,onset,article]
                errors=[];times=[];freq=[]
                for name,j,k in [('MP',0,1),('MA',0,2),('PA',1,2)]:
                    a,b=spikes[j],spikes[k]
                    gap=1000*max(abs(a-b)) if len(a)==len(b) else None
                    rate=100*abs(np.mean(np.diff(a))/np.mean(np.diff(b))-1)
                    result=metrics(*signals[j],*signals[k])
                    pairs.append([c,hz,e,name,len(a),len(b),gap,rate,*result])
                    times.append(gap);freq.append(rate);errors.append(result[0])
                gap=max(times) if None not in times else None
                summary.append(['Pairs',c,hz,e,len(m),gap,max(freq),*errors,max(errors),max(errors)<=.0005,
                                gap is not None and gap<=.25 and max(freq)<=1])
    check(len(summary)==16 and len(pairs)==48,len(summary))
    return summary,pairs

def report():
    s,p=results()
    table(base+'Edges','group cell Hz e count event_ms frequency_pct MP MA PA maximum_au pass_curve pass_time',s)
    table(base+'EdgePairs','cell Hz e pair count_left count_right event_ms frequency_pct maximum_au at_ms first_over_ms rms_right_grid_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au',p)
    for r in s:print(r[1],r[2],r[3],r[5],r[-3])

if __name__=='__main__':
    if len(sys.argv)==5:run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),int(sys.argv[3]),int(sys.argv[4]))
    else:
        if len(sys.argv)==3:archive(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
        else:check(len(sys.argv)==1,'use: linked_edges.py [work seed [Hz trial]]')
        report()
