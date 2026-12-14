"""Compare only the three simulation projects with sparse parameter overlays."""
import csv, re, shutil, sys
from native import Path, read, save, xml
from coupling import inertia
import numpy as np

root=Path('Bin/Configs/SpikeSamples/NM-Neurons')
report=Path('Docs/Audit/Branch-History')

def run(base,old,new):
    rows=[]
    for key in ['N02Long','N02Six','N02Tree']:
        src=root/'ModelComparison'/key
        hz=int(re.search(rb'<GlobalTimeStep>(\d+)',(src/'project.ini').read_bytes())[1])
        n=hz*3//2
        for label,exe in [('before',old),('after',new)]:
            d=base/key/label
            shutil.copytree(src,d)
            for name in ['Model_00.xml','Parameters_00.xml']:
                t=read(d/name)
                comp=t.find('Model/Components')
                assert not any(e.text for e in t.iter('FileName'))
                comp.append(read(root/'Article2022/Fig5'/name).find('Model/Components/Recorder'))
                comp.set('Size',str(len(comp)))
                if name=='Model_00.xml':
                    links=t.find('Model/Links')
                    for c in comp:
                        kind=c.get('Class')
                        if kind not in ['NPGenerator','NSPNeuronBio','NArticleNeuron']:continue
                        native=kind=='NSPNeuronBio'
                        srcname=c.tag+('.LTZone' if native else '')
                        prop='OutputPotential' if native else 'Output'
                        item=next((e for e in links if e.findtext('Item')==srcname and e.find('Item').get('Name')==prop),None)
                        if item is None:
                            item=xml.SubElement(links,'elem',Type='ULink')
                            xml.SubElement(item,'Item',Type='ULinkSide',Name=prop,Index='-1').text=srcname
                        xml.SubElement(item,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
                    links.set('Size',str(len(links)))
                save(d/name,t)
            data=inertia.capture(exe,d,n,in_memory=True)
            assert not (d/'console.log').read_bytes().strip()
            print(key,label,len(data),flush=True)
            if label=='before':
                first=data
                continue
            assert first.keys()==data.keys()
            for signal,a in data.items():
                b=first[signal]
                assert b.shape==a.shape
                delta=np.abs(a-b)
                rows.append([key,hz,n,signal,a.shape[1],inertia.checksum({signal:b}),inertia.checksum({signal:a}),delta.max(),np.ptp(a[:,0])])
    with (report/'Bin-Overlay.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator="\n").writerows([['project','Hz','ticks','signal','width','before_sha256','after_sha256','max_abs_diff','range_first_column'],*rows])



def probe(base,old,new):
    from native import execute
    import os,hashlib
    rows=[]
    for key in ['N02Long','N02Six','N02Tree']:
        src=root/'ModelComparison'/key
        hz=int(re.search(rb'<GlobalTimeStep>(\d+)',(src/'project.ini').read_bytes())[1])
        for label,exe in [('before',old),('after',new)]:
            d=base/key/('probe-'+label)
            shutil.copytree(src,d)
            dest=d/'probe.tsv'
            execute(exe,d,[],d/'console.log',dict(os.environ,NMSDK_EDUCATION_PROBE=str(dest),NMSDK_EDUCATION_HZ=str(hz)))
            lines=dest.read_bytes().splitlines()
            for stage in ['loaded','reset','tick0']:
                values=sorted(x for x in lines if x.startswith(stage.encode()+b'\tModel.'))
                assert values,lines[:1]
                rows.append([key,label,stage,len(values),hashlib.sha256(b'\n'.join(values)).hexdigest()])
    with (report/'Bin-Overlay-Properties.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator="\n").writerows([['project','version','stage','rows','sha256'],*rows])

if __name__=='__main__':
    args=[Path(x).resolve() for x in sys.argv[1:]]
    run(*args)
    probe(*args)
