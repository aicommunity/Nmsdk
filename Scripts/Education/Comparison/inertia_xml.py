"""Production console round trips of three transient experimental projects."""
from inertia import protocol,prepare,json,read,Path,sys,exe,digest,table
from native import execute

def verify(base):
    records=[]
    for b in json.loads(protocol.read_text())['batches']:
        group=b['group']
        if group not in ('FF50','SizeD2','N03T300'):continue
        d=base/group
        assert not d.exists()
        prepare(d,b,8000)
        def signature():
            t=read(d/'Model_00.xml').find('Model')
            edges=sorted((e.find('Item').text,e.find('Item').get('Name'),v.text,v.get('Name'))
                         for e in t.find('Links') for v in e.findall('Connector'))
            types=sorted((a.tag,a.get('Class')) for a in t.iter() if a.get('Class'))
            return edges,types
        old=signature()
        for i in [1,2,3]:
            execute(exe,d,['-s','-t','0.01','-S','-x'],d/f'cycle{i}.log')
            assert signature()==old,(group,i)
            count=0
            for name in ['Model_00.xml','Parameters_00.xml']:
                tree=read(d/name).find('Model/Components')
                for c in b['cases']:
                    uid=c['id']
                    t=tree.find('N'+uid+'/Components/LTZone')
                    assert t.get('Class')=='NPulseLTZoneMidpoint'
                    def number(obj,key):return float(obj.findtext('Parameters/'+key).replace(',','.'))
                    assert number(t,'TimeConstant')==number(tree.find(uid),'GeneratorTimeConstant')==.005
                    count+=2
            records.append([group,i,len(old[0]),len(old[1]),count,.005,digest(exe)])
            print(*records[-1][:-1],flush=True)
    assert len(records)==9
    table('Results/Inertia/SaveCycles','group cycle links objects time_constants value_s console_sha256',records)

if __name__=='__main__':verify(Path(sys.argv[1]).resolve())
