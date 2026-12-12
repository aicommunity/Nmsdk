"""N02/N03. Same UNet composition as Midpoint, now with a first-order relay input."""
from campaign import assemble,exe,table,root,sys,read,np,Path,xml,setp,hashlib,json,csv
from buffered import capture
from matlab_results import digest,events,Run,compare
import n02_frequency as freq
import legacy_networks as legacy
import historical
import midpoint

out=root/'Results/Inertia'
protocol=root/'Experiments/Inertia.json'

def design():
    batches=[]
    for b in json.loads(freq.description.read_text())['batches']:
        b.update(stop_s=1.,mode='A',kind='frequency')
        batches.append(b)
    for d in [3,2,1,0]:
        cs=json.loads(historical.spec.read_text())['batches'][-1]['cases']
        for c in cs:
            c['properties']['ZeroInitialChannels']=True
            c.update(site=4-d,cell='Size'+c['id'][1:].replace('1','')+' Cell')
        batches.append(dict(kind='size',group='SizeD'+str(d),source='011',mode='B_D'+str(d),
                            port=2-d%2,stop_s=.75,hz=[8000,32000],repeat=2,cases=cs))
    for b in json.loads(legacy.spec.read_text())['batches']:
        if b['source']!='N03':continue
        b['cases']=b['cases'][1:]
        for c in b['cases']:
            c['properties']['ZeroInitialChannels']=True
            c['cell']='Simple Cell MembraneCap'+('[2]' if c['id']=='Slow' else '')
        b.update(kind='capacity',source='015',mode='A' if b['interval_s']==.3 else 'B_T'+b['group'][4:],
                 port=1,hz=[4000,8000,16000,32000])
        batches.append(b)
    protocol.write_text(json.dumps(dict(batches=batches,revision='38938b6858dd26b4492f1f8e1c2b08bcbcd611a0',
        origin='Mask and link values as in N02-frequency.json, size-2015.json SizeD3Clip and legacy-networks.json. All three passive segments retained in N02. Zero ionic integrators, filter and transmitter, relay off.',
        units='Seconds, dimensionless potentials, electrical parameters in SI.',
        method='PulseLib S4 with exponential generator integration for linear drive, NArticleNeuron RK4. MATLAB ode45 as saved and separate RelTol=1e-7 control for frequency and capacity.',
        signals='Recorded input and both output onsets, relay levels, native filter, reference body, N03 dendrite.',
        measurement='From first input up to stop_s (exclusive), native SwitchOffset and NArticleNeuron event offset. First latency tolerance 0.25 ms, frequency 1%, equal counts, N03 peak tolerance 0.0005.'),indent=2)+'\n')

def prepare(d,b,hz):
    if b['kind']=='frequency':freq.prepare(d,b,hz)
    elif b['kind']=='capacity':legacy.prepare(d,b,hz)
    else:assemble(d,b['group'],hz,b['cases'],'C2')
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    if b['kind']=='capacity':
        tick=(1000000//hz)*1e-6
        setp(comp.find('StartPattern'),Delay=(round(hz*5)-.1)*tick)
        setp(comp.find('PGenerator'),Frequency=0.,PatternDuration=round(b['active_s']*hz)*tick)
    if b['kind']=='size':
        for c in b['cases']:
            if c['site']==1:continue
            uid=c['id']
            s=xml.SubElement(comp.find(uid+'/Parameters'),'SynapseSites',Type='simplevector',Size='1',elemType='int',PType='257',IoType='33')
            s.text=str(c['site'])
            src=tree.find("Model/Links/elem[Item='PGenerator']")
            target,=[x for x in src.findall('Connector') if x.text=='N'+uid+'.Dendrite1_3.ExcSynapse1']
            loc='Dendrite1_'+str(4-c['site']) if c['site']<4 else 'Soma1'
            target.text='N'+uid+'.'+loc+'.ExcSynapse1'
    midpoint.configure(tree,b,hz,4,align_delay=b['kind']=='size')
    midpoint.store_pair(tree,d)

def traces(raw,b,hz):
    t=(raw['tick'][:,0]+1)/hz
    for c in b['cases']:
        uid=c['id']
        zone='N'+uid+'.LTZone.'
        v=raw[zone+'OutputPotential'][:,0]
        level=raw[zone+'Output'][:,0]
        a,z=raw[zone+'SwitchOffset'].T
        assert np.array_equal((a>=0).astype(int)-(z>=0).astype(int),np.diff(level,prepend=0)),uid
        assert max(a.max(),z.max())<=1/hz
        data=dict(end_s=t,input=raw['PGenerator.Output'][:,0],filter_au=v,level=level,on_s=a,off_s=z)
        x=raw[uid+'.Output']
        data.update(ref_body_au=x[:,0],ref_event=x[:,1],ref_offset_s=x[:,2])
        if b['kind']=='capacity':
            y=raw[uid+'.Channels']
            data['ref_dendrite_au']=y[:,0]+y[:,2]
            data['dendrite_au']=sum(raw['N'+uid+'.Dendrite1_1.'+s+'Channel.Output'][:,0] for s in ['Exc','Inh'])
        yield uid,data

def run(base,protocol=protocol,out=out,prepare=prepare,traces=traces):
    out.mkdir(exist_ok=True,parents=True)
    records=[];sha=digest(exe)
    for b in json.loads(protocol.read_text())['batches']:
        name=b['group']
        for hz in b['hz']:
            for trial in range(1,b['repeat']+1):
                d=base/name/f'{hz}-{trial}'
                marker=d/'done.json'
                info=dict(batch=b,sha256=sha)
                if marker.exists():
                    prev=json.loads(marker.read_text())
                    # An appended frequency must not invalidate prior repeats.
                    # The folder fixes the actual rate. All case settings must match.
                    saved=prev['batch']
                    assert hz in saved['hz'] and saved['hz']==b['hz'][:len(saved['hz'])]
                    assert dict(saved,hz=b['hz'])==b and prev['sha256']==sha
                    info=prev
                else:
                    if d.exists():raise RuntimeError(d)
                    prepare(d,b,hz)
                    raw=capture(exe,d,round(hz*b['stop_s']),in_memory=True)
                    for uid,data in traces(raw,b,hz):
                        info[uid]=checksum(data)
                        if trial==1:np.savez_compressed(out/f'{name}-{uid}-{hz}.npz',**data)
                    marker.write_text(json.dumps(info))
                for c in b['cases']:
                    uid=c['id']
                    with np.load(out/f'{name}-{uid}-{hz}.npz') as x:assert checksum(x)==info[uid]
                    records.append([name,uid,hz,trial,info[uid],sha])
                if trial==1:first=info
                else:assert first==info
                print(name,hz,trial,flush=True)
            table((out.relative_to(root)/'Repeat').as_posix(),'group cell Hz trial numeric_sha256 console_sha256',records)

def checksum(data):
    h=hashlib.sha256()
    for name in sorted(data):
        h.update(name.encode())
        h.update(data[name].tobytes())
    return h.hexdigest()

if __name__=='__main__':
    if sys.argv[1]=='design':design()
    else:run(Path(sys.argv[1]).resolve())
