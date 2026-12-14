"""C2 one-factor controls corresponding to the nine extra branches of Paper2022."""
from campaign import assemble,exe,table,root,sys,load,save,read,np,Path,xml,setp,hashlib,json
from buffered import capture
from matlab_results import Run,events
import gzip

spec=root/'Experiments/SLX-controls.json'
folder=root/'Results/SLX-controls'

def design():
    cases=[]
    for name,n,d,mean,site,ksi,mode in [
        *[(f'Sum_S2D{d}',2,d,False,1,False,0) for d in range(4)],
        ('Near_S2D2',2,2,True,2,False,0),
        ('NearSum_S2D2',2,2,False,2,False,0),
        ('Ksi_S1D0',1,0,True,1,True,1),
        ('KsiRelay_S1D0',1,0,True,1,True,0),
        ('Zone2',1,0,True,1,False,3)]:
        cases.append(dict(id=name,Ns=n,Nd=d,Nsyn=1,Mode=mode,Gain=1.,site=site,clipped=True,
            properties=dict(UseAveragePotential=mean,UsePresynapticInhibition=ksi,InhibitionCoeff=1.),
            stimulus=dict(frequency=1.,start=.1 if mode==3 else .5,width=.001)))
    spec.write_text(json.dumps(dict(cases=cases,hz=32000,repeat=2,
        source='Neuroinfo21Msk and Paper2022. Unspecified physical values are the 2022 defaults in Parameter-Mapping.csv.',
        initial='Rdk reset and original stock initialization. Mode 3 starts at lower threshold in NArticleNeuron.',
        analysis='Measure the first 100 ms from each observed input. Compare native and reference to matching Simulink control.',
        topology='site=1 is distal, site=2 is proximal for Nd=2. NearSum is the original CSNM2x2 input and sum.',
        signals='generator level, potential in model units and event offset'),indent=2)+'\n',encoding='utf8')

def prepare(d,cases,hz):
    assemble(d,'SLXControl',hz,cases,'C2')
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    delay=round(cases[0]['stimulus']['start']*hz)*(1000000//hz)*1e-6
    setp(comp.find('PGenerator'),Delay=delay)
    for c in cases:
        if c['site']==1:continue
        uid=c['id']
        p=xml.SubElement(comp.find(uid+'/Parameters'),'SynapseSites',Type='simplevector',Size='1',elemType='int',PType='257',IoType='33')
        p.text=str(c['site'])
        item,=[a for a in links if a.find('Item').text=='PGenerator']
        old,=[slot for slot in item.findall('Connector') if slot.text=='N'+uid+'.Dendrite1_2.ExcSynapse1']
        old.text='N'+uid+'.Dendrite1_1.ExcSynapse1'
    save(d/'Model_00.xml',tree)
    tree.tag='SaveProperties'
    tree.find('Model').remove(links)
    save(d/'Parameters_00.xml',tree)

def run(base,matlab):
    specdata=json.loads(spec.read_text())
    folder.mkdir(exist_ok=True,parents=True)
    hz=specdata['hz']
    sim=Run(matlab/'101','B_matrix',0)
    rows=[];repeat=[]
    for i,cases in enumerate([specdata['cases'][0:4],specdata['cases'][4:8],specdata['cases'][8:]]):
        start=cases[0]['stimulus']['start']
        steps=round((start+.1)*hz)
        drive=sim.read('Stimulus' if start==.1 else 'Distal')
        edge,=events(*drive)
        assert abs(edge-start)<1.e-10
        for rep in [1,2]:
            d=base/f'group{i}-{rep}'
            if not d.exists():
                prepare(d,cases,hz)
                capture(exe,d,steps)
            stimulus=load(d,'PGenerator.Output')
            t=(stimulus[:,0]+1)/hz
            onset,=events(t,stimulus[:,2])-1/hz
            assert len(t)==steps and abs(onset-start)<1.e-10 and sum(stimulus[:,2])==hz//1000
            t=t-onset
            for c in cases:
                uid=c['id']
                label=uid if uid=='Zone2' else uid+'/CSNM LTZone'
                times,relay=sim.read(label,3)
                mt,potential=sim.read(label,2)
                ev=events(times,relay)-edge
                ev=ev[(ev>=0)&(ev<=.10000001)]
                v=load(d,'N'+uid+'.LTZone.OutputPotential')[:,2]
                level=load(d,'N'+uid+'.LTZone.Output')[:,2]
                y=load(d,uid+'.Output')[:,2:5]
                x=np.column_stack([t,stimulus[:,2],v,level,y])
                assert np.isfinite(x).all()
                digest=hashlib.sha256(x.tobytes()).hexdigest()
                repeat.append([uid,hz,rep,digest])
                if rep==2:
                    assert digest==next(a[-1] for a in repeat if a[0]==uid)
                    continue
                fired=y[:,1]>0
                part=t>0
                obs=np.interp(t[part],mt-edge,potential)
                for impl,values,pos in [('PulseLib',v,events(t,level)),('NArticleNeuron',y[:,0],t[fired]-1/hz+y[fired,2])]:
                    pos=pos[(pos>=0)&(pos<=.10000001)]
                    delta=values[part]-obs
                    first=1000*(pos[0]-ev[0]) if len(pos) and len(ev) else None
                    rows.append([uid,impl,hz,len(ev),len(pos),1000*ev[0] if len(ev) else None,1000*pos[0] if len(pos) else None,first,obs.max(),values[part].max(),abs(delta).max(),np.sqrt(np.mean(delta**2))])
                print(uid,len(ev),rows[-2][4],rows[-1][4],rows[-1][7],flush=True)
                with (folder/f'{uid}.csv.gz').open('wb') as fh:
                    with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                        np.savetxt(z,x,fmt='%.17g',delimiter=',',header='relative_end_s,input,native_au,level,reference_au,event,offset_s',comments='')
    table('Results/SLX-controls/Comparison','control implementation cpp_Hz matlab_count cpp_count matlab_first_ms cpp_first_ms delta_first_ms matlab_sampled_peak_au cpp_peak_au max_abs_au rms_au',rows)
    table('Results/SLX-controls/Repeat','control Hz trial sha256_numeric',repeat)
if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
