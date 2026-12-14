"""Factor all three differing IaF fields discovered by project_controls.py."""
from project_controls import (np,Path,plan,root,sys,prepare,table,flatten,load,
                              read,save,execute,hashlib,deepcopy,xml,dest)
import csv
from itertools import product

family=plan['families'][0]
assert family['name']=='IaF'
fields=['Soma1.ExcChannel.'+k for k in ('Cm','TauM','VReset')]
grid=[''.join(x) for x in product('01',repeat=3)]
rates=[*plan['frequency_hz'],16000,32000]


def levels():
    values={'C0':{},'C1':{}}
    with (root/dest/'Parameters.csv').open(encoding='utf-8-sig') as file:
        for r in csv.DictReader(file):
            if r['family']=='IaF' and r['profile'] in values:
                values[r['profile']][r['path']]=r['value']
    assert values['C0'].keys()==values['C1'].keys()
    assert {k for k,v in values['C0'].items() if v!=values['C1'][k]}==set(fields)
    return values


def config(d,hz,values):
    prepare(d,family,hz)
    ini=d/'project.ini'
    tag=b'<MaxCalculationModelTime>'
    data=ini.read_bytes()
    assert data.count(tag)==1 and b'FractionalModelTime' not in data
    ini.write_bytes(data.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))
    for file in ('Model_00.xml','Parameters_00.xml'):
        doc=read(d/file)
        comp=doc.find('Model/Components')
        src=comp.find('C1')
        for child in list(comp):
            if child.tag not in ('Recorder','PGenerator'):comp.remove(child)
        for pos,bits in enumerate(grid):
            n=deepcopy(src)
            n.tag='Cell'+bits
            n.find('Parameters/Coord').text=f'18 {4+8*pos} 1'
            channel=n.find('Components/Soma1/Components/ExcChannel/Parameters')
            for path,bit in zip(fields,bits):
                channel.find(path.split('.')[-1]).text=values['C'+bit][path]
            comp.insert(len(comp)-1,n)
        comp.set('Size',str(len(comp)))
        if file=='Model_00.xml':
            links=doc.find('Model/Links')
            patterns=[]
            for e in links:
                if e.findtext('Item').startswith('C1.'):
                    patterns.append(e)
            links.clear()
            gen=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(gen,'Item',Type='ULinkSide',Name='Output',Index='-1').text='PGenerator'
            xml.SubElement(gen,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
            for bits in grid:
                tag='Cell'+bits
                xml.SubElement(gen,'Connector',Type='ULinkSide',Name='Input',Index='-1').text=tag+'.Soma1.ExcSynapse1'
                for edge in patterns:
                    e=deepcopy(edge)
                    for x in e:
                        if x.text.startswith('C1.'):x.text=tag+x.text[2:]
                    links.append(e)
            links.attrib.update(dict(Type='ULinksList',Size=str(len(links))))
        save(d/file,doc)


def observe(d,hz,values):
    x=load(d,'PGenerator.Output')
    assert len(x)==round(hz*plan['duration_s'])
    assert np.max(abs(x[:,1]-np.arange(len(x))/hz))<1e-10
    edges=np.flatnonzero(np.diff(x[:,2])>0)+1
    assert len(edges)==2 and np.array_equal(edges,np.array([hz//10,3*hz//10])),edges
    assert np.count_nonzero(x[:,2])==2*hz//1000
    for edge in edges:assert np.all(x[edge:edge+hz//1000,2]==1.)
    data={'pulse':x}
    for bits in grid:
        name='Cell'+bits
        expected=values['C1'].copy()
        expected.pop('Driven')
        for field,bit in zip(fields,bits):expected[field]=values['C'+bit][field]
        for file in ('Model_00.xml','Parameters_00.xml'):
            node=read(d/file).find('Model/Components/'+name)
            actual=flatten(node)
            assert actual==expected,(name,set(actual.items())^set(expected.items()))
        v,level=[load(d,name+'.LTZone.'+key) for key in ('OutputPotential','Output')]
        for a in v,level:
            assert np.array_equal(a[:,:2],x[:,:2]) and np.isfinite(a).all()
        data[bits]=np.column_stack([v[:,2],level[:,2]])
    return data


def main(exe,base):
    values=levels()
    records=[]
    for hz in rates:
        for trial in (1,2):
            d=base/str(hz)/str(trial)
            binary=hashlib.sha256(exe.read_bytes()).hexdigest()
            if not (d/'verified').exists():
                config(d,hz,values)
                execute(exe,d,['-s','-t',str(plan['duration_s']),'-S','-x'],d/'run.log')
                data=observe(d,hz,values)
                (d/'verified').write_text(binary)
            else:
                assert (d/'verified').read_text()==binary
                data=observe(d,hz,values)
            if trial==1:first=data
            else:
                for k,v in data.items():assert v.tobytes()==first[k].tobytes()
            print(hz,trial,flush=True)
        if hz in plan['frequency_hz']:
            with np.load(root/dest/f'IaF-{hz}.npz') as prev:
                for a,b in [('000','C0'),('111','C1'),('pulse','pulse')]:
                    assert np.array_equal(prev[b],data[a]),(hz,a)
        np.savez_compressed(root/dest/f'Factorial-{hz}.npz',**data)
        for bits in grid:
            v,level=data[bits].T
            high=level>0
            edges=np.flatnonzero(high & ~np.r_[False,high[:-1]])
            t=(edges+1-hz//10)*1000/hz
            assert np.all(t>0)
            records.append([hz,bits,*[values['C'+b][k] for k,b in zip(fields,bits)],
                            len(t),sum(t<=200),sum(t>200),t[0] if len(t) else None,
                            ';'.join(map(str,t)),hashlib.sha256(data[bits].tobytes()).hexdigest(),binary])
    table(dest+'IaF-Factorial','Hz bits Cm_F TauM_s VReset_au count first_count second_count first_ms times_ms both_sha256 console_sha256',records)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
