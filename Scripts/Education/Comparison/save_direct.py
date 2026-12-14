"""Verify the settings and edges of the new comparison projects after three saves."""
from campaign import read,execute,exe,table,Path,sys
from legacy_gui import selected
import shutil
def layout(folder):
    tree=read(folder/'Model_00.xml')
    def prop(n):
        return [(e.getroottree().getpath(e),e.text.strip()) for e in tree.iter(n)]
    links={(e.find('Item').text,e.find('Item').get('Name'),c.text,c.get('Name'))
           for e in tree.find('Model/Links') for c in e.findall('Connector')}
    classes={e.getroottree().getpath(e):e.get('Class') for e in tree.iter()
             if e.get('Class') in ['NPulseChannelZeroStart','NPulseChannelV01','NArticleNeuronN01']}
    flags={k:v in ['1','true'] for k,v in prop('ZeroInitialChannels')}
    return selected(folder/'Model_00.xml'),links,classes,flags
def run(dest,zero,controls):
    cases=[('N01Branch',Path('Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N01Branch')),
           ('Startup',zero/'Fig8_S2/1'),('Position',controls/'group1-1')]
    rows=[]
    for name,src in cases:
        d=dest/name
        d.mkdir(exist_ok=False,parents=True)
        for f in ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml'):shutil.copyfile(src/f,d/f)
        st,edges,classes,flags=layout(d)
        if name=='Startup':
            assert len(flags)==4 and all(flags.values()) and len(classes)==28
        for cycle in [1,2,3]:
            execute(exe,d,['-s','-t','0.001','-S','-x'],d/f'cycle{cycle}.log')
            s,e,c,f=layout(d)
            assert all(s.get(k)==v for k,v in st.items()),[(k,v,s.get(k)) for k,v in st.items() if s.get(k)!=v]
            assert e==edges,(edges-e,e-edges)
            assert c==classes and all(f.get(k)==v for k,v in flags.items())
            rows.append([name,cycle,len(st),len(edges),len(classes),len(flags),'PASS'])
            print(*rows[-1],flush=True)
    table('Results/ZeroStart/SaveCycles','project cycle parameters edges selected_classes explicit_flags status',rows)
if __name__=='__main__':run(*[Path(a).resolve() for a in sys.argv[1:]])
