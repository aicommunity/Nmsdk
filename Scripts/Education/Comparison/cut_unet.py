"""Run the optional reference-cell cut mode in real UNet projects."""
from recurrent_frame import prepare,read,late,protocol,table,json,np,Path,exe,capture,digest,checksum,sys,setp
from native import execute,xml
from coupled_cells import directory,cells

def run(base,previous):
    data=[];cycles=[]
    base.mkdir(exist_ok=False)
    for b in json.loads(protocol.read_text(encoding='utf8'))['batches']:
        group=b['group'];hz,=b['hz']
        if group not in ('Y2015T200K1','Y2021T200K0','Y2021T200K2'):continue
        for enabled in (False,True):
            for rep in [1,2]:
                d=base/group/f'{hz}-{int(enabled)}-{rep}'
                prepare(d,b,hz)
                tree=read(d/'Model_00.xml')
                for uid in cells:
                    node=tree.find('Model/Components/'+uid)
                    if enabled:setp(node,LocateConductanceCuts=True)
                    else:assert node.find('Parameters/LocateConductanceCuts') is None
                    link=xml.SubElement(tree.find('Model/Links'),'elem',Type='ULink')
                    xml.SubElement(link,'Item',Type='ULinkSide',Name='SwitchOffset',Index='-1').text=uid
                    xml.SubElement(link,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
                late.midpoint.store_pair(tree,d)
                raw=capture(exe,d,hz,in_memory=True)
                signature=checksum(raw)
                if rep==1:
                    first=signature
                    np.savez_compressed(d/'signals.npz',**raw)
                else:assert first==signature
                with np.load(previous/group/f'{hz}.npz') as old:
                    assert set(raw)==set(old)|{uid+'.SwitchOffset' for uid in cells}
                    total=len(old.files)
                    changed=[k for k in old if not np.array_equal(old[k][:hz],raw[k])]
                    assert not changed if not enabled else changed and all(k.partition('.')[0] in cells for k in changed)
                for uid in cells:
                    x=raw[uid+'.Output']
                    level=raw[uid+'.Signal'][:,0]
                    a,z=raw[uid+'.SwitchOffset'].T
                    assert np.array_equal(x[:,2],a)
                    assert np.array_equal(np.diff(level,prepend=0),(a>=0).astype(int)-(z>=0).astype(int))
                    assert np.all(((a>=0)&(a<=1/hz))|(a==-1)) and np.all(((z>=0)&(z<=1/hz))|(z==-1))
                    assert min(np.sum(a>=0),np.sum(z>=0))>0
                    data.append([group,hz,int(enabled),rep,uid,np.sum(a>=0),np.sum(z>=0),total,len(changed),signature,digest(exe)])
                if rep==2:continue
                for cycle in [1,2,3]:
                    execute(exe,d,['-s','-t','0.01','-S','-x'],d/f'save{cycle}.log')
                    for filename in ['Model_00.xml','Parameters_00.xml']:
                        path=d/filename;tree=read(path)
                        for uid in cells:
                            node=tree.find('Model/Components/'+uid+'/Parameters/LocateConductanceCuts')
                            assert node is not None and int(node.text)==int(enabled)
                            cycles.append([group,hz,int(enabled),cycle,filename,uid,node.text,digest(path)])
            print(group,hz,enabled,flush=True)
    assert len(data)==48 and len(cycles)==144
    table(directory+'/UNet','group Hz cuts repeat cell rises falls prior_arrays changed_arrays data_sha256 console_sha256',data)
    table(directory+'/Reload','group Hz cuts cycle file cell saved xml_sha256',cycles)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
