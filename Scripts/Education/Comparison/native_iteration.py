"""Close the native N05 loop by fixed-point iteration of measured return events.
No changes to the UNet scheduler. Every pass is a normal console simulation.
"""
from native_edges import (Path,sys,exe,digest,prepare_case,xml,setp,late,capture,read,checksum,
    table,np,json,assess,cases,cells,stats,write_spikes,folder,directory)

def drive(d,b,hz,wave,*,forward=None,mean_return=False,mean_forward=False,monitor=False,configure=None,steps=None):
    if steps is None:steps=hz
    assert len(wave)==steps and (forward is None or len(forward)==steps)
    prepare_case(d,b,hz,'both')
    doc=read(d/'Model_00.xml')
    comp=doc.find('Model/Components');links=doc.find('Model/Links')
    schedules=[('Return','NRenshaw.LTZone','NMotor','Dendrite1_3','InhSynapse1',wave,mean_return)]
    if forward is not None:
        schedules.append(('Forward','NMotor.LTZone','NRenshaw','Soma1','ExcSynapse1',forward,mean_forward))
    elif mean_forward:
        setp(comp.find('NRenshaw/Components/Soma1/Components/ExcSynapse1'),UseMeanConductance=True)
    signals=[]
    for prefix,upstream,target,branch,synapse,values,mean in schedules:
        if mean:
            setp(comp.find(f'{target}/Components/{branch}/Components/{synapse}'),UseMeanConductance=True)
        dst_name='.'.join([target,branch,synapse])
        signals.extend([(prefix+'Level','Output',values[:,:1],upstream,dst_name),
                        (prefix+'Times','SwitchOffset',values[:,1:],upstream,dst_name)])
    for j,(key,source,values,upstream,dst_name) in enumerate(signals):
        ini=d/(key+'.ini')
        # The file source advances its clock before reading. Use the middle
        # of each tick as the trigger, with a sentinel outside the experiment.
        lines=[]
        for i,v in enumerate(values):
            if i and np.array_equal(v,values[i-1]):continue
            val=','.join(format(s,'.17g') for s in v)
            lines.append(f'[{(i+.5)/hz:.17g}]\nValue={{{val}}}\n')
        lines.append(f'[{steps//hz+1}]\nValue={{'+','.join('0' for _ in v)+'}\n')
        ini.write_text(''.join(lines),encoding='ascii')
        item=xml.Element(key,Class='NFileGenerator')
        params=xml.SubElement(item,'Parameters')
        setp(item,FileName=ini.resolve().as_posix(),Activity=True)
        params.find('FileName').set('Type','s')
        comp.insert(j,item)
        old,=[e for e in links if e.find('Item').text==upstream and e.find('Item').get('Name')==source]
        dst,=[e for e in old.findall('Connector') if e.text==dst_name]
        old.remove(dst)
        link=xml.SubElement(links,'elem',Type=old.get('Type','ULink'))
        xml.SubElement(link,'Item',Type='ULinkSide',Name='Output',Index='-1').text=key
        link.append(dst)
        xml.SubElement(link,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    if monitor:
        port,=[e for e in links if e.find('Item').text=='NRenshaw.Soma1.ExcSynapse1'
               and e.find('Item').get('Name')=='Output']
        xml.SubElement(port,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
    if configure is not None:configure(comp)
    comp.set('Size',str(len(comp)))
    links.set('Size',str(len(links)))
    late.midpoint.store_pair(doc,d)
    data=capture(exe,d,steps,in_memory=True)
    for key,_,v,_,_ in signals:
        k=key+'.Output'
        assert np.array_equal(data[k],v),(k,data[k][:3],np.max(abs(data[k]-v)))
    return data

def feedback(run):
    return np.column_stack([run['NRenshaw.LTZone.Output'],run['NRenshaw.LTZone.SwitchOffset']])

def iteration(base,previous,quick):
    programs=[];results=[];events=[]
    version=digest(exe)
    for b,name,hz,key,matlab in cases():
        if name not in ['Y2021T200K2','Y2015T200K1'] or (quick and (hz!=8000 or name!='Y2021T200K2')):continue
        parent=base/name/str(hz)
        with np.load(previous/name/f'{hz}-both-1/signals.npz') as data:prior=dict(data)
        def run(tag,wave):
            folder=parent/tag
            sig=checksum({'return':wave})
            marker=folder/'checked.json'
            if marker.exists():
                with np.load(folder/'states.npz') as series:data=dict(series)
                assert [version,sig,checksum(data),digest(folder/'trace.tsv')]==json.loads(marker.read_text())
            else:
                if folder.exists():raise FileExistsError(folder)
                data=drive(folder,b,hz,wave)
                np.savez_compressed(folder/'states.npz',**data)
                marker.write_text(json.dumps([version,sig,checksum(data),digest(folder/'trace.tsv')]))
            for k,v in prior.items():
                if not k.startswith(('NMotor.','NRenshaw.')):assert np.array_equal(data[k],v),k
            other=feedback(data)
            diff=np.flatnonzero(np.any(wave!=other,axis=1))
            programs.append([name,hz,tag,len(diff),diff[0]/hz if len(diff) else '',
                sig,checksum({'return':other}),checksum(data),digest(folder/'trace.tsv'),version])
            print(name,hz,tag,len(diff),diff[0]/hz if len(diff) else None,flush=True)
            return data,other,diff
        wave=feedback(prior)
        check,_,_=run('delay',np.vstack([[0.,-1.,-1.],wave[:-1]]))
        assert not (changed:=[k for k,v in prior.items() if not np.array_equal(v,check[k])]),changed
        print(name,hz,'delay reproduced',flush=True)
        for i in range(1,4 if quick else 81):
            data,other,diff=run(str(i),wave)
            if not len(diff):break
            wave=other
        if quick:continue
        if len(diff):raise ValueError((name,hz,'no fixed point',diff[0]))
        rep,_,again=run('repeat',other)
        assert not len(again) and checksum(data)==checksum(rep) and programs[-1][-2]==programs[-2][-2]
        for tag,test in [('delay',check),('fixed',data)]:
            for uid,port in zip(cells,['Size3 Cell','Simple Cell']):
                prefix='N'+uid+'.LTZone.'
                a,z=test[prefix+'SwitchOffset'].T
                assert np.array_equal(np.diff(test[prefix+'Output'][:,0],prepend=0.),(a>=0).astype(int)-(z>=0).astype(int))
                def timing(s):return np.flatnonzero(s>=0)/hz+s[s>=0]
                on,off=timing(a),timing(z)
                assert len(off)<=len(on)<=len(off)+1
                for j,t in enumerate(on):events.append([name,hz,uid,tag,j+1,t,off[j] if j<len(off) else ''])
                sim=matlab[port+('1' if b['return_ksi']==1 else '')][0]
                results.append([name,hz,key,tag,uid,*assess(sim,on,.15,1.)])
    if quick:return
    assert len(results)==16
    table(directory+'/Iterations','group Hz step changed first_s input_sha256 output_sha256 arrays_sha256 trace_sha256 exe_sha256',programs)
    table(directory+'/NoDelay','group Hz matlab_series mode cell '+stats,results)
    write_spikes(events,folder/'NoDelay-Spikes.csv.gz')

def relocate(src,dest):
    """Update the two absolute source paths in a fresh copy of an archived pass."""
    from native import save
    import shutil
    dest.mkdir(parents=True,exist_ok=False)
    sources=['ReturnLevel','ReturnTimes']
    if (src/'ForwardLevel.ini').is_file():sources+=['ForwardLevel','ForwardTimes']
    for name in [k+'.ini' for k in sources]+['Interface.xml','project.ini']:
        shutil.copyfile(src/name,dest/name)
    for name in ['Model_00.xml','Parameters_00.xml']:
        doc=read(src/name)
        for uid in sources:
            field=doc.find('Model/Components/'+uid+'/Parameters/FileName')
            assert Path(field.text).name==uid+'.ini'
            field.text=(dest/(uid+'.ini')).resolve().as_posix()
        save(dest/name,doc)

if __name__=='__main__':
    if sys.argv[1]=='--relocate':relocate(Path(sys.argv[2]),Path(sys.argv[3]))
    else:iteration(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),'--quick' in sys.argv)
