"""One stimulus feeds the unchanged and optional NSPNeuronBio modes and the reference."""
from campaign import read,save,deepcopy,setp,Path,sys,table,root
from midpoint import prepare,batches
import shutil

def make(folder):
    spec=deepcopy(next(b for b in batches if b['group']=='Fig8_S1'))
    c=next(x for x in spec['cases'] if x['id']=='S1D1')
    # The GUI stops at the full-second mark. Put the stimulus near it
    # to show all individual pulses in a single 50 ms watch window.
    c['stimulus']['start']=.96
    spec.update(group='CSNMMethods',cases=[c])
    prior=folder.parent/'Prior'
    prepare(prior,spec,8000,0)
    prepare(folder,spec,8000,4)
    for name in ['Model_00.xml','Parameters_00.xml']:
        old=read(prior/name).find('Model')
        tree=read(folder/name)
        body=tree.find('Model')
        comp=body.find('Components')
        comp.remove(comp.find('Recorder'))
        comp.insert(1,deepcopy(old.find('Components/NS1D1')))
        comp.set('Size',str(len(comp)))
        positions={'PGenerator':(3,14),'Sequential':(26,3),'Midpoint':(26,14),'Reference':(26,25)}
        for part,uid in zip(comp,positions):
            part.tag=uid
            x,y=positions[uid]
            setp(part,Coord=f'{x} {y} {0 if uid=="PGenerator" else 1}')
        links=body.find('Links')
        if links is not None:
            rows=list(links)
            for row in rows:links.remove(row)
            for bank,uid in [(old.find('Links'),'Sequential'),(rows,'Midpoint')]:
                for item in bank:
                    row=deepcopy(item)
                    src=row.find('Item')
                    if src.text=='PGenerator' and uid=='Sequential':continue
                    for prop in list(row):
                        if prop.text=='Recorder':row.remove(prop)
                        else:prop.text=prop.text.replace('NS1D1',uid).replace('S1D1','Reference')
                    if src.text=='PGenerator':
                        target=next(q for q in row.findall('Connector') if q.text.startswith('Midpoint.'))
                        extra=deepcopy(target);extra.text=target.text.replace('Midpoint','Sequential')
                        row.insert(1,extra)
                    if len(row)>1:links.append(row)
            links.set('Size',str(len(links)))
        save(folder/name,tree)
    ui=read(folder/'Interface.xml')
    inp,graph=list(ui.iter('graph_0'))
    tab=graph.getparent()
    tab.find('GridRowCount').text='2'
    tab.find('GraphCount').text='2'
    level=deepcopy(graph)
    level.tag='graph_1'
    tab.insert(tab.index(graph)+1,level)
    for g,title,ylo,yhi,axis in [(inp,'Входной импульс',-.1,1.1,'Уровень'),
            (graph,'Потенциал тела',-.18,-.045,'U, у.е.'),
            (level,'Выход порогового элемента',-.1,1.1,'Уровень')]:
        for k,v in dict(ChartTitle=title,AxisXName='Время, с',AxisYName=axis,AxisXmin=.95,AxisXmax=1.,
                        AxisXrange=.05,AxisYmin=ylo,AxisYmax=yhi).items():g.find(k).text=str(v)
        if g is inp:continue
        g.find('SeriesCount').text='3'
        proto=g.find('serie_0')
        for s in list(g):
            if s.tag.startswith('serie_'):g.remove(s)
        for i,(tag,col) in enumerate([('Sequential.LTZone',-2857687),('Midpoint.LTZone',-14852024),('Reference',-15247413)]):
            prop=('Output' if i==2 else 'OutputPotential') if g is graph else ('Signal' if i==2 else 'Output')
            s=deepcopy(proto);s.tag='serie_'+str(i)
            for k,v in dict(SerieName=f'{tag}: {prop}(0, 0)',SerieNameProperty=prop,SerieNameComponent=tag,
                            SerieWidth=1 if i==2 else 3,SerieColor=col).items():s.find(k).text=str(v)
            g.append(s)
    f=folder/'Interface.xml'
    save(f,ui)
    f.write_bytes(f.read_bytes().decode('cp1251').encode('utf-8'))
    return 1.

def main(dest):
    from legacy_gui import capture
    rows=capture(dest,'CSNMMethods')
    table('Results/Midpoint/SaveCycles','project stage settings_checked available status',rows)
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
