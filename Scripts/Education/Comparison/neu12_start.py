"""Factor the choice of generator, position, membrane defaults and channel overrides."""
from neu12_replay import *
import itertools

def probe(base,global_off=False,missing=None,before=False):
    b=json.loads(plan.read_text())['batches'][0]
    rows=[]
    for src,position,membrane,channels in itertools.product(('pulse','file'),(0,1),(False,True),(False,True)):
        key=f'{src}-{position}-{int(membrane)}-{int(channels)}'
        hz=8000
        d=base/key
        assert not d.exists()
        (setup if src=='file' else prepare)(d,b,hz)
        tree=read(d/'Model_00.xml')
        comp=tree.find('Model/Components')
        item=comp.find('PGenerator')
        comp.remove(item)
        comp.insert(position,item)
        setp(comp.find('Second'),Amplitude=0.)
        if global_off:setp(comp.find('NMulti'),UseAverageDendritesPotential=False)
        for part in ('Dendrite1_1','Dendrite1_2'):
            m=comp.find('NMulti/Components/'+part)
            setp(m,UseAveragePotential=membrane)
            for sign in ('Exc','Inh'):
                setp(m.find('Components/'+sign+'Channel'),UseAveragePotential=channels)
        midpoint.store_pair(tree,d)
        if missing is not None:
            file=d/'Parameters_00.xml'
            params=read(file)
            g=params.find('Model/Components/PGenerator')
            if g.find('Components') is not None:g.remove(g.find('Components'))
            if not missing:xml.SubElement(g,'Components',Size='0')
            midpoint.save(file,params)
        raw=inertia.capture(exe,d,80,in_memory=True)
        assert not np.any(raw['PGenerator.Output']) and not np.any(raw['Second.Output'])
        ch=raw['NMulti.Dendrite1_2.ExcChannel.Output'][:,0]
        ref=raw['Multi.Channels'][:,0]
        rows.append([src,position,int(membrane),int(channels),ch[0],ch[-1],raw['NMulti.Soma1.ExcChannel.Output'][0,0],ref[0],ref[-1],inertia.checksum(raw)])
        print(key,round(ch[0],6),round(ch[-1],6),flush=True)
    suffix='GlobalOff' if global_off else ''
    if missing is not None:suffix+=('Missing' if missing else 'Present')+('Before' if before else 'After')
    table('Results/NEU12/Startup'+suffix,'source position membrane_average channel_average first_au at_10ms_au soma_first_au ref_first_au ref_at_10ms_au sha256',rows)
if __name__=='__main__':probe(Path(sys.argv[1]).resolve(),'--global-off' in sys.argv,True if '--missing' in sys.argv else False if '--present' in sys.argv else None,'--before' in sys.argv)
