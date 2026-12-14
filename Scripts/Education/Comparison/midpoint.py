"""Independent PulseLib stages for the 2022 matrix, using ordinary UNet links."""
from campaign import assemble,exe,table,root,sys,load,save,read,np,Path,xml,setp,hashlib,json,csv
from buffered import capture
from matlab_results import events,digest,Run
from zero_start import description
import gzip

out=root/'Results/Midpoint'
protocol=json.loads((root/'Experiments/Midpoint.json').read_text())
assert description.name==protocol['base'] and protocol['repeat']==2
batches=json.loads(description.read_text())['batches']
def prepare(d,b,hz,stage,detail=False):
    assemble(d,b['group'],hz,b['cases'],'C2',detail=detail)
    tree=read(d/'Model_00.xml')
    configure(tree,b,hz,stage,align_delay=True)
    store_pair(tree,d)

def configure(tree,b,hz,stage,align_delay=False):
    comp=tree.find('Model/Components')
    links=tree.find('Model/Links')
    start=b['cases'][0]['stimulus']['start']
    if align_delay:setp(comp.find('PGenerator'),Delay=(round(hz*start)-.1)*(1000000//hz)*1e-6)
    for c in b['cases']:
        if c['Mode']==2:continue
        uid='N'+c['id']
        n=comp.find(uid)
        parts=n.find('Components')
        if stage>=4:
            setp(n,ExcGeneratorClassName='NPulseRestSource',InhGeneratorClassName='NPulseRestSource')
            for name in ['NegGenerator','PosGenerator']:parts.find(name).set('Class','NPulseRestSource')
        if stage>=3:
            setp(n,LTZoneClassName='NPulseLTZoneMidpoint')
            zone=parts.find('LTZone')
            zone.set('Class','NPulseLTZoneMidpoint')
            p=zone.find('Parameters')
            for name in ['UseSpikeStabilizer','UseLTZIntegtation']:
                if p.find(name) is not None:p.remove(p.find(name))
            opts=c.get('properties',{})
            if opts.get('UseGeneratorInertia'):
                setp(zone,TimeConstant=opts['GeneratorTimeConstant'])
            link=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(link,'Item',Type='ULinkSide',Name='SwitchOffset',Index='-1').text=uid+'.LTZone'
            xml.SubElement(link,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
        nd=c['Nd']
        tags=['Dendrite1_'+str(q) for q in range(nd,0,-1)]+['Soma'+str(i+1) for i in range(c['Ns'])]
        for j,tag in enumerate(tags):
            part=parts.find(tag)
            if stage>=1:
                setp(part,SynapseClassName='NPulseSynapseMidpoint')
                for s in part.find('Components'):
                    if s.tag.startswith(('ExcSynapse','InhSynapse')):s.set('Class','NPulseSynapseMidpoint')
            if stage>=2:
                for kind in ['ExcChannel','InhChannel']:
                    setp(part,**{kind+'ClassName':'NPulseChannelMidpoint'})
                    ch=part.find('Components/'+kind)
                    ch.set('Class','NPulseChannelMidpoint')
                    setp(ch,UpstreamSegment=0<j<=nd)
    links.set('Size',str(len(links)))

def store_pair(tree,d):
    links=tree.find('Model/Links')
    save(d/'Model_00.xml',tree)
    tree.tag='SaveProperties'
    tree.find('Model').remove(links)
    save(d/'Parameters_00.xml',tree)

def trace(d,c,hz,stage):
    p=load(d,'PGenerator.Output')
    t=(p[:,0]+1)/hz
    start,=events(t,p[:,2])-1/hz
    assert abs(start-c['stimulus']['start'])<1.e-10 and sum(p[:,2])==hz//1000
    uid=c['id'];zone='N'+uid+'.LTZone.'
    v=load(d,zone+'OutputPotential')[:,2]
    level=load(d,zone+'Output')[:,2]
    y=load(d,uid+'.Output')[:,2:5]
    off=np.full((len(v),2),-1.)
    if stage>=3 and c['Mode']!=2:
        off=load(d,zone+'SwitchOffset')[:,2:]
        assert off.shape==(len(v),2)
        assert np.array_equal((off[:,0]>=0).astype(int)-(off[:,1]>=0).astype(int),np.diff(level,prepend=0)),uid
        assert off.max()<=1/hz
    data=np.column_stack([t,(t-start)*1000,p[:,2],v,level,y,off])
    assert np.isfinite(data).all()
    return data

def run(base):
    out.mkdir(exist_ok=True,parents=True)
    records=[]
    version=digest(exe)
    for stage,hz in protocol['runs']:
        folder=out/f'S{stage}'
        folder.mkdir(exist_ok=True)
        for b in batches:
            group=b['group']
            steps=round(hz*b['stop_s'])
            for trial in [1,2]:
                d=base/f'S{stage}'/group/f'{hz}-{trial}'
                marker=d/'done.json'
                if not marker.exists():
                    if d.exists():raise RuntimeError('Incomplete run: '+str(d))
                    prepare(d,b,hz,stage)
                    capture(exe,d,steps)
                info=dict(batch=b,sha256=version,stage=stage,hz=hz)
                for c in b['cases']:
                    uid=c['id']
                    x=trace(d,c,hz,stage)
                    assert len(x)==steps
                    info[uid]=hashlib.sha256(x.tobytes()).hexdigest()
                    records.append([stage,group,uid,hz,trial,info[uid]])
                    if trial==2:continue
                    if hz==32000:
                        old=np.loadtxt(root/f'Results/ZeroStart/{group}-{uid}-32000.csv.gz',delimiter=',',skiprows=1)
                        assert np.array_equal(x[:,[0,1,2,5,6,7]],old[:,[0,1,2,5,6,7]])
                        if c['Mode']==2:assert np.array_equal(x[:,3:5],old[:,3:5])
                    with (folder/f'{group}-{uid}-{hz}.csv.gz').open('wb') as fh:
                        with gzip.GzipFile(filename='',fileobj=fh,mode='wb',mtime=0) as z:
                            np.savetxt(z,x,fmt='%.17g',delimiter=',',header='end_s,relative_end_ms,input,native_au,level,reference_au,event,offset_s,native_on_s,native_off_s',comments='')
                if marker.exists():assert info==json.loads(marker.read_text())
                else:marker.write_text(json.dumps(info))
                if trial==1:first=info
                else:assert first==info
            print(stage,hz,group,flush=True)
        table('Results/Midpoint/Repeat','stage group case Hz trial sha256_numeric',records)

if __name__=='__main__':run(Path(sys.argv[1]).resolve())
