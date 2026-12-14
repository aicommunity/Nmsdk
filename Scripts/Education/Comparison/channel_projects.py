"""Observe archived multi-position networks on working copies via a manual recorder."""
from channel_timing import base,xml,Path,sha,sys
from native import samples,read,save,setp
from parallel_parents import read as table,write
from buffered import capture,np
import shutil

def prepare(p,d,mode,stimulus):
    d.mkdir(parents=True)
    links=[x for x in table('Channels-Links') if x['file']==p.as_posix()]
    channels=sorted(set(x['channel'] for x in links))
    assert len(channels)==52
    targets=[(name,port) for name in channels for port in ['Output','SumSynapticInput']]
    targets+=sorted(set((x['source'],x['output']) for x in links if x['mode2_role']=='level'))
    for file in ('Model_00.xml','Parameters_00.xml','project.ini','Interface.xml'):
        shutil.copyfile(p.parent/file,d/file)
    ini=d/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0').replace(b'<CalculationMode>1',b'<CalculationMode>3'))
    for name in ('Model_00.xml','Parameters_00.xml'):
        doc=read(d/name)
        comp=doc.find('Model/Components')
        comp.append(read(samples/'Article2022'/'Fig5'/name).find('Model/Components/Recorder'))
        comp.set('Size',str(len(comp)))
        if stimulus:setp(comp.find('NMultiPositionControl/Components/PGenerator1'),Frequency=50.)
        if mode=='Separate':
            for key in channels:
                setp(comp.find(key.replace('.','/Components/')),SynapticInputMode=2)
        edges=doc.find('Model/Links')
        if edges is not None:
            for src,port in targets:
                link=next((x for x in edges if x.findtext('Item')==src and x.find('Item').get('Name')==port),None)
                if link is None:
                    link=xml.SubElement(edges,'elem',Type='ULink')
                    xml.SubElement(link,'Item',Type='ULinkSide',Name=port,Index='-1').text=src
                xml.SubElement(link,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
            edges.set('Size',str(len(edges)))
        save(d/name,doc)
    return channels

def run(dest,steps,stimulus):
    rows=[]
    for p in sorted(set(Path(x['file']) for x in table('Channels-Links'))):
        previous={}
        for mode in ('Current','Final','Separate'):
            v='Current' if mode=='Current' else 'Final'
            program=Path('.lab/diagnostics/Bin/Platform/Win/Channel'+v+'NeuroModelerConsole.exe').resolve()
            for rep in [1,2]:
                d=dest/p.parent.name/mode/str(rep)
                channels=prepare(p,d,mode,stimulus)
                rec=capture(program,d,steps,in_memory=True)
                assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines())
                h=sha((d/'trace.tsv').read_bytes())
                if rep==2:
                    assert previous[mode]==h
                    continue
                previous[mode]=h
                def collect(prop):
                    return np.column_stack([rec[n+'.'+prop] for n in channels])
                v=collect('Output')
                if mode=='Current':orig=v
                changed=np.flatnonzero(np.any(v!=orig,axis=1))
                row=[p.parent.name,mode,steps,len(channels),int((collect('SumSynapticInput')>0).any(axis=0).sum()),
                     collect('SumSynapticInput').max(),np.max(np.abs(v-orig)),
                     int(changed[0])+1 if len(changed) else '-',sha(program.read_bytes()),h]
                print(row[:-2],flush=True)
                rows.append(row)
                if mode=='Final':assert not len(changed)
    write('Channels-Stimulus' if stimulus else 'Channels-Projects','project mode ticks channels positive_g_channels max_g_S max_change_au first_tick exe_sha256 both_tsv_sha256',rows)
if __name__=='__main__':run(Path(sys.argv[1]),int(sys.argv[2]),'--stimulus' in sys.argv[3:])
