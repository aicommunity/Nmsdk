"""Capture the two pairs in the saved N02Rate GUI sample on private copies."""
from campaign import read,save,xml,Path,root,sys,json,exe,np,table
from buffered import capture
import n02_frequency as freq
import shutil

def instrument(d,template,keys):
    for name in ['Model_00.xml','Parameters_00.xml']:
        t=read(d/name)
        components=t.find('Model/Components')
        components.append(read(template/name).find('Model/Components/Recorder'))
        components.set('Size',str(len(components)))
        links=t.find('Model/Links')
        if name.startswith('Model'):
            for source,prop in keys:
                row=next((x for x in links if x.find('Item').text==source and x.find('Item').get('Name')==prop),None)
                if row is None:
                    row=xml.SubElement(links,'elem',Type='ULink')
                    xml.SubElement(row,'Item',Type='ULinkSide',Name=prop,Index='-1').text=source
                xml.SubElement(row,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
            links.set('Size',str(len(links)))
        save(d/name,t)

def main():
    src=Path('Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Rate')
    base=Path(sys.argv[1]).resolve()
    template=base/'template'
    batch=next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
    freq.prepare(template,batch,8000)
    out=root/'Results/N02-frequency/Saved'
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for trial in (1,2):
        d=base/str(trial)
        shutil.copytree(src,d)
        pairs=['L1P1','L4P1']
        keys=[('PGenerator','Output')]
        for uid in pairs:
            keys.extend([('N'+uid+'.LTZone','Output'),(uid,'Signal')])
        instrument(d,template,keys)
        raw=capture(exe,d,8000,in_memory=True)
        signals={a+'.'+b:raw[a+'.'+b][:,0] for a,b in keys}
        if trial==1:
            first=signals
            np.savez_compressed(out/'N02Rate.npz',**signals)
        for k,v in signals.items():
            assert np.array_equal(v,first[k]) and np.all(np.isin(v,[0,1]))
            ticks=np.flatnonzero(np.diff(v,prepend=0)>0)
            if k=='PGenerator.Output':assert np.array_equal(ticks,np.arange(0,4000,400)),ticks
            rows.append([trial,k,len(ticks),sum(ticks<4000),sum(ticks>=4000),ticks[0],ticks[-1]])
    table('Results/N02-frequency/Saved/Counts','trial signal total before_half after_half first_tick last_tick',rows)
    print(rows[:5])

if __name__=='__main__':
    main()
