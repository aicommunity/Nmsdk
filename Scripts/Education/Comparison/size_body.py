"""MultiSizeCells. Record the original third port and both independent C++ body potentials."""
import gzip, io, shutil
import inertia as old
from matlab_results import store
from inertia import root, np, sys, json, xml, Path, table, digest, events
from model_selection import read, unique, check
from linked_curves import metrics, relay_events

folder='Results/Inertia/Body/'
out=root/folder
protocol=out/'Protocol.json'

def prepare(d,b,hz):
    old.prepare(d,b,hz)
    tree=old.read(d/'Model_00.xml')
    links=tree.find('Model/Links')
    for c in b['cases']:
        for j in range(1,c['Ns']+1):
            for sign in ['Exc','Inh']:
                src=f"N{c['id']}.Soma{j}.{sign}Channel"
                row=xml.SubElement(links,'elem',Type='ULink')
                xml.SubElement(row,'Item',Type='ULinkSide',Name='Output',Index='-1').text=src
                xml.SubElement(row,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    links.set('Size',str(len(links)))
    old.midpoint.store_pair(tree,d)

def traces(raw,b,hz):
    for c,(uid,data) in zip(b['cases'],old.traces(raw,b,hz)):
        check(c['id']==uid,uid)
        with np.load(old.out/f"{b['group']}-{uid}-{hz}.npz") as prior:
            check(set(data)==set(prior),uid)
            for k,v in data.items():check(np.array_equal(v,prior[k]),(b['group'],uid,hz,k,np.max(abs(v-prior[k]))))
        data['parts_au']=np.column_stack([sum(raw[f'N{uid}.Soma{j}.{s}Channel.Output'][:,0] for s in ['Exc','Inh'])
                                          for j in range(1,c['Ns']+1)])
        data['body_au']=data['parts_au'].mean(axis=1)
        yield uid,data

def run(work):
    spec=json.loads(old.protocol.read_text())
    spec['batches']=[b for b in spec['batches'] if b['kind']=='size']
    spec.update(signals='Native soma segments and their mean, reference body, input, relay, filter, event offsets. MATLAB port 3 is the sum of soma contributions.',
                method='PulseLib S4 and NArticleNeuron RK4. Compare to ode45 RelTol 1e-3 and 1e-9.',
                measurement='0 to 0.75 s. Mean body potential on both grids, maximum 0.0005. Event time from 0.5 s, tolerance 0.25 ms.')
    out.mkdir(exist_ok=True,parents=True)
    protocol.write_text(json.dumps(spec,indent=2)+'\n')
    old.run(work,protocol,out,prepare,traces)


def archive(base):
    dest=out/'MATLAB'
    src=base/'011'
    dest.mkdir(exist_ok=True,parents=True)
    for f in [src/'ports.csv',src/'source.txt',base/'versions.csv']:
        shutil.copyfile(f,dest/f.name)
    name,sha=(src/'source.txt').read_text(encoding='utf-8-sig').splitlines()[:2]
    check(digest(base/'NeuroMatlab'/name)==sha and
          digest(base/'NeuroMatlab/NeuroModelerLibrary.mdl')==digest(Path('.lab/NeuroMatlab/NeuroModelerLibrary.mdl')),name)
    ledger=[]
    for d in range(4):
        for suffix in ['','_tol']:
            mode=f'B_D{d}'+suffix
            first,second=[src/f'{mode}_0_{i}' for i in [1,2]]
            target=dest/mode
            target.mkdir(exist_ok=True)
            files=sorted(p.name for p in first.glob('*.csv'))
            check(len(files)==18 and files==sorted(p.name for p in second.glob('*.csv')),mode)
            legacy=base.parent/'legacy1/011'/first.name
            for file in files:
                a,z=first/file,second/file
                if file!='settings.csv':check(digest(a)==digest(z),file)
                prior=legacy/file
                oldhash=digest(prior) if not suffix and prior.is_file() else ''
                if oldhash:check(digest(a)==oldhash,a)
                ledger.append([mode,file,digest(a),digest(z),oldhash])
                if file.startswith('b'):store(a,target/(file+'.gz'))
                else:shutil.copyfile(a,target/file)
            a,z=[unique(list(old.csv.DictReader((p/'settings.csv').open(encoding='utf-8-sig')))) for p in [first,second]]
            check(a['Repeat']=='1' and z['Repeat']=='2' and a==dict(z,Repeat='1'),a)
            if suffix:
                for file in ['masks.csv','treatment.csv']:
                    check(digest(target/file)==digest(dest/f'B_D{d}'/file),file)
    check(sum(bool(x[-1]) for x in ledger)==52,len(ledger))
    table(folder+'MATLAB/Repeat','mode file run1_sha256 run2_sha256 original_sha256',ledger)

def compare():
    log=read(folder+'MATLAB/Repeat')
    ports=read(folder+'MATLAB/ports')
    repeat=read(folder+'Repeat')
    pairs=[];summary=[]
    for b in json.loads(protocol.read_text())['batches']:
        group=b['group']
        for suffix in ['','_tol']:
            mode=b['mode']+suffix
            series='011-'+mode+'-0'
            def load(label,port):
                key=unique([x for x in ports if x['block']=='MultiSizeCells/'+label and int(x['port'])==port])['key']
                file=key+'.csv'
                data=gzip.decompress((out/'MATLAB'/mode/(file+'.gz')).read_bytes())
                row=unique([r for r in log if (r['mode'],r['file'])==(mode,file)])
                check(old.hashlib.sha256(data).hexdigest()==row['run1_sha256']==row['run2_sha256'],file)
                t,v=np.loadtxt(io.BytesIO(data),delimiter=',').T
                check(t[0]==0 and t[-1]==2 and np.all(np.diff(t)>=0) and np.isfinite(v).all(),key)
                return t,v
            settings=unique(read(folder+'MATLAB/'+mode+'/settings'))
            check(settings['Mode']==mode and settings['Solver']=='ode45' and
                  float(settings['RelTol'])==(1e-9 if suffix else .001) and
                  json.loads(settings['Metadata'])['MaxStepSize']==.001,settings)
            for gen in ['Two-output Pulse Generator','Two-output Pulse Generator2']:
                for port in (1,2):
                    t,v=load(gen,port)
                    on=events(t,v)
                    off=t[1:][np.diff(v)<-.5]
                    active=gen.endswith('2')==(group in ['SizeD0','SizeD1']) and port==b['port']
                    if active:
                        check(len(on)==len(off)==1 and abs(on[0]-.5)<1e-12 and abs(off[0]-.501)<1e-12,mode)
                    else:check(np.all(v==0),mode)
            for c in b['cases']:
                uid=c['id']
                tm,y=load(c['cell'],3)
                ts,p=load(c['cell'],2)
                check(np.array_equal(tm,ts) and c['properties']['UseAveragePotential'],uid)
                stop=b['stop_s']
                mat=events(ts,p)
                check(np.all((mat>=.5)&(mat<stop)),mat)
                y/=c['Ns']
                inside=tm<stop
                mt=np.r_[tm[inside],stop]
                mv=np.r_[y[inside],np.interp(stop,tm,y)]
                for hz in b['hz']:
                    with np.load(out/f'{group}-{uid}-{hz}.npz') as data:
                        trials=[r for r in repeat if (r['group'],r['cell'],int(r['Hz']))==(group,uid,hz)]
                        check(sorted(r['trial'] for r in trials)==['1','2'] and
                              {r['numeric_sha256'] for r in trials}=={old.checksum(data)},trials)
                        check(np.array_equal(np.flatnonzero(data['input']),np.arange(round(.5*hz),round(.501*hz))),group)
                        check(np.array_equal(data['parts_au'].mean(axis=1),data['body_au']),uid)
                        grid=np.r_[0,data['end_s']]
                        signals=[(mt,mv),(grid,np.r_[0,data['body_au']]),(grid,np.r_[0,data['ref_body_au']])]
                        spikes=[mat,*relay_events(data,hz)]
                        errs=[];gaps=[];rates=[]
                        for pair,i,j in [('MP',0,1),('MA',0,2),('PA',1,2)]:
                            a,z=spikes[i],spikes[j]
                            gap=1000*max(abs(a-z)) if len(a)==len(z) else None
                            m=metrics(*signals[i],*signals[j])
                            rate_a,rate_z=[1/np.mean(np.diff(e)) for e in (a,z)]
                            rate_error=100*abs(rate_a-rate_z)/rate_a
                            rates.append(rate_error)
                            pairs.append([series,group,uid,hz,pair,len(a),len(z),gap,*m,
                                          1000*(a[0]-z[0]),rate_a,rate_z,rate_error])
                            errs.append(m[0])
                            gaps.append(gap)
                        gap=max(gaps) if None not in gaps else None
                        summary.append([series,group,uid,hz,len(mat),gap,max(rates),*errs,max(errs),max(errs)<=.0005,gap is not None and gap<=.25])
    check(len(summary)==80 and len(pairs)==240,len(summary))
    return summary,pairs

def report():
    s,p=compare()
    table(folder+'Comparison','series group cell Hz count event_ms frequency_pct MP MA PA maximum_au pass_curve pass_time',s)
    table(folder+'Pairs','series group cell Hz pair count_left count_right event_ms maximum_au at_ms first_over_ms rms_right_grid_au peak_delta_au peak_left_ms peak_right_ms max_left_grid_au max_right_grid_au first_delta_ms left_Hz right_Hz frequency_pct',p)
    for suffix in [False,True]:
        for hz in [8000,32000]:
            rows=[r for r in s if ('tol' in r[0])==suffix and r[3]==hz]
            print(suffix,hz,sum(r[-1] for r in rows),sum(r[-2] for r in rows),max(r[-3] for r in rows),
                  max(r[5] or 0 for r in rows))

if __name__=='__main__':
    if len(sys.argv)==3:
        run(Path(sys.argv[1]))
        archive(Path(sys.argv[2]))
    else:check(len(sys.argv)==1,'use: size_body.py [cpp-folder matlab-folder]')
    report()
