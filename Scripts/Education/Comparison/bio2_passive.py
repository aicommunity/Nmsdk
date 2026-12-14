"""Remove output switching to isolate the passive peak on the first input."""
from bio2_factory import (configure, protocol, folder, output, table, capture, read, store_pair,
                          setp, np, hashlib, Path, sys, exe, product, rates)
from native import xml

passive=protocol['passive']
assert passive['vary_first_columns']==3
tags=['A'+''.join(bits)+'000' for bits in product('01',repeat=3)]
ports=['LTZone.OutputPotential','LTZone.Output','Soma1.ExcChannel.Output',
       'Soma1.InhChannel.Output','Soma1.ExcSynapse1.Output']


def prepare(d,hz):
    configure(d,hz)
    doc=read(d/'Model_00.xml')
    comp=doc.find('Model/Components')
    for cell in list(comp):
        if cell.tag in tags:
            setp(cell.find('Components/LTZone'),Threshold=float(passive['threshold']))
        elif cell.tag not in ['PGenerator','Recorder']:
            comp.remove(cell)
    comp.set('Size',str(len(comp)))
    links=doc.find('Model/Links')
    for edge in list(links):
        source=edge.findtext('Item')
        if source=='PGenerator':
            for n in edge.findall('Connector'):
                if n.text!='Recorder' and n.text.split('.')[0] not in tags:
                    edge.remove(n)
        elif source.split('.')[0] not in tags:
            links.remove(edge)
        elif source.split('.',1)[1] in ('Soma1.ExcChannel','Soma1.InhChannel','Soma1.ExcSynapse1'):
            assert edge.find('Item').get('Name')=='Output'
            xml.SubElement(edge,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    links.set('Size',str(len(links)))
    store_pair(doc,d)


def main(base):
    records=[]
    for hz in rates:
        for i in [1,2]:
            d=base/str(hz)/str(i)
            prepare(d,hz)
            x=capture(exe,d,round(passive['duration_s']*hz),in_memory=True)
            data={'input':x['PGenerator.Output'].ravel()}
            for tag in tags:
                data[tag]=np.column_stack([x[tag+'.'+p] for p in ports])
                v,level,e,h,g=data[tag].T
                assert not np.any(level) and np.array_equal(v,e+h)
                assert np.array_equal(g,data[tags[0]][:,4])
            if i==1:first=data
            else:
                for k,v in data.items():assert v.tobytes()==first[k].tobytes()
        np.savez_compressed(output/f'Passive-{hz}.npz',**data)
        with np.load(output/f'Factory-{hz}.npz') as prev:
            pulse=data['input']
            assert np.array_equal(pulse,prev['input'][:hz//5])
            start,=np.flatnonzero(np.diff(pulse)>0)+1
            assert start==hz//10
            for tag in tags:
                v=data[tag][:,0]
                peak=start+np.argmax(v[start:])
                cross=np.flatnonzero(v[start:]>=-.055)
                active=sum(np.diff(prev[tag][:,1])>0)
                records.append([hz,tag,v[start-1],v[peak],(peak+1-start)*1000/hz,
                                (cross[0]+1)*1000/hz if len(cross) else None,active,
                                hashlib.sha256(data[tag].tobytes()).hexdigest()])
        print(hz,flush=True)
    table(folder+'/Passive','Hz tag before_au peak_au peak_ms first_cross_ms active_count both_sha256',records)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
