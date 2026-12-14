"""Verify the three explicit graphs after XML saves, GUI save and reopening."""
from legacy_gui import capture,read,Path,sys,table
from campaign import root
import shutil

def graph(p):
    m=read(p).find('Model')
    graphs={}
    for x in m.find('Components'):
        if x.findtext('Parameters/StructureBuildMode')!='0':continue
        children=x.find('Components')
        graphs[x.tag]=[(c.tag,c.get('Class')) for c in children]
    assert len(graphs)==1
    return graphs

def verify(base):
    rows=[];graphs=[]
    for key in ['N01Branch','N02Tree','N02Multi']:
        rows.extend(capture(base,key))
        src=base/'Inputs'/key
        d=base/key
        before=graph(src/'Model_00.xml')
        after=graph(d/'Model_00.xml')
        assert before==after,(key,before,after)
        for obj,children in before.items():
            graphs.extend([key,obj,i,*pair] for i,pair in enumerate(children))
        for file in ('scheme1','watch','window'):
            shutil.copyfile(d/(file+'.png'),root/'Screenshots'/('Order-'+key+'-'+file+'.png'))
    table('Results/Order/SaveCycles','project stage settings_checked available status',rows)
    table('Results/Order/GuiOrder','project neuron index component registration',graphs)

if __name__=='__main__':verify(Path(sys.argv[1]).resolve())
