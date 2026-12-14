"""Change only calculation order or initial class selection on the 50 Hz copies."""
from channel_projects import base,Path,prepare,table,write,save,read,np,capture,sha
import csv

def run():
    program=Path('.lab/diagnostics/Bin/Platform/Win/ChannelFinalNeuroModelerConsole.exe').resolve()
    rows=[]
    for p in sorted(set(Path(x['file']) for x in table('Channels-Links'))):
        for case in ('archived','first','initial'):
            for rep in [1,2]:
                d=base/'order'/p.parent.name/case/str(rep)
                if case=='archived':
                    d=base/'stimulus'/p.parent.name/'Separate'/str(rep)
                else:
                    prepare(p,d,'Separate',True)
                    for name in ('Model_00.xml','Parameters_00.xml'):
                        doc=read(d/name)
                        node=doc.find('Model/Components/NMultiPositionControl')
                        components=node.find('Components')
                        if case=='first':components.insert(0,components.find('PGenerator1'))
                        if case=='initial':
                            solo=node.findtext('Parameters/BuildSolo')=='1'
                            node.find('Parameters/ControlNeuronType').text='NSPNeuronGen' if solo else 'NNewSPNeuron'
                        save(d/name,doc)
                    capture(program,d,400,in_memory=True)
                assert not any(line.startswith(b'E') for line in (d/'console.log').read_bytes().splitlines())
                h=sha((d/'trace.tsv').read_bytes())
                if rep==2:assert h==expected;continue
                expected=h
                with (d/'trace.tsv').open() as f:data=list(csv.DictReader(f,delimiter='\t'))
                def col(k):return np.array([float(r['NMultiPositionControl.'+k]) for r in data])
                u=col('PGenerator1.Output')
                g=col('PreControlNeuron1.Soma1.ExcChannel.SumSynapticInput')
                first=np.flatnonzero(g>0)
                row=[p.parent.name,case,int(sum(u)),int(first[0])+1 if len(first) else '-',*g[:4],h]
                print(row[:-1],flush=True)
                rows.append(row)
    write('Channels-Order','project variant high_ticks first_tick g1_S g2_S g3_S g4_S both_tsv_sha256',rows)
if __name__=='__main__':run()
