"""Trace selected inputs and all builds through both layers of seven cable projects."""
from cable_audit import selected,Path,read,sys,re,write,csv,hashlib
import nested_arrays as ar
from collections import defaultdict,Counter

def data(root,idx):
    d=root/str(idx)
    with (d/'grid.tsv').open() as f:
        grid=[r for r in csv.reader(f,delimiter='\t') if r[0].startswith('Model.')]
    with (d/'grid.tsv.properties').open() as f:
        setters=[r for r in csv.reader(f,delimiter='\t') if r[0].startswith('Model.')]
    log=(d/'run.log').read_text(encoding='utf-8',errors='replace')
    errors=Counter(re.findall(r"^.*ABuild - ([^ ]+) - .*invalid or unrepresentable cable grid$",log,re.MULTILINE))
    return grid,setters,errors,(d/'verified').read_text()

def report(before,after,old_order,new_order,parallel):
    indices=[];calls=[];prop=[];files=[];order=[]
    mapped={r['project']:r['source']for r in ar.rows('../Numeric-Parameters-Integrity')}
    for i,project,channels in selected():
        p=(project/'Model_00.xml').as_posix()
        now=read(Path('Bin')/p)
        source=ar.parse(ar.raw(ar.rev+'^:'+mapped[p])).getroot()
        old=data(before,i);new=data(after,i)
        assert set(old[2])==set(channels)
        for tag,(grid,setters,errors,exe) in [('prior',old),('final',new)]:
            for j,r in enumerate(grid):calls.append([p,tag,j+1,*r,exe])
            for j,r in enumerate(setters):prop.append([p,tag,j+1,*r])
        for file in ('Model_00.xml','Parameters_00.xml'):
            a,b=[(folder/str(i)/file).read_bytes() for folder in (before,after)]
            assert a==b
            files.append([project.as_posix(),file,len(a),hashlib.sha256(a).hexdigest()])
        for name in sorted({r[0] for r in old[0]}):
            location='/Components/'.join(name.split('.'))+'/Parameters'
            a,b=source.find(location),now.find(location)
            mode=b.findtext('CalcMode')
            field='D' if mode=='1' else 'CableMembraneResistance'
            inputs=[field,'Rm','Ri','Cm','dx','ModelMaxLength']
            v=[float(b.findtext(k)) for k in inputs]
            original=[float(a.findtext(k)) for k in inputs]
            assert a.findtext('CalcMode')==mode and v==original,(p,name,v,original)
            key=4 if mode=='1' else 5
            first=[float(t[key]) for t in old[0] if t[0]==name]
            last=[float(t[key]) for t in new[0] if t[0]==name]
            result='zero resistance' if not v[0] else 'length below spacing' if v[-1]<v[-2] else 'valid'
            if result=='valid':assert not new[2][name] and last
            else:assert new[2][name]>0
            assert all(x==v[0] for x in last)
            indices.append([p,name,mode,*v,field,first[0],first[-1],last[0] if last else None,
                            len(first),len(last),old[2][name],new[2][name],result])
    assert len(indices)==40 and len(files)==14
    for tag,d in [('prior',old_order),('parallel',parallel),('final',new_order)]:
        with (d/'order.tsv').open() as f:
            observed=list(csv.DictReader(f,delimiter='\t'))
        assert len(observed)==48
        if tag=='final':assert all(r['match']=='1' for r in observed)
        for r in observed:order.append([tag,*r.values(),(d/'verified').read_text()])
    assert [r[1:-1] for r in order if r[0]=='prior']==[r[1:-1] for r in order if r[0]=='parallel']
    write('Cable-Inputs','project node mode independent Rm Ri Cm dx length field first_prior last_prior first_final grids_prior grids_final errors_prior errors_final status',indices)
    write('Cable-Grid','project version sequence node valid Hz mode diameter resistance Ri Rm Cm length dx dt space_ratio time_ratio exe_sha256',calls)
    write('Cable-Setters','project version sequence node setter argument previous_mode previous_diameter previous_resistance previous_Rm',prop)
    write('Cable-Saves','project file identical_bytes sha256',files)
    write('Cable-Order','version mode order diameter resistance tau_s dt_s match exe_sha256',order)
    print(Counter(r[-1] for r in indices),sum(r[3]!=r[10] for r in indices),Counter((r[0],r[1],r[-2])for r in order))
    print(len(prop),len(calls),len(files))

if __name__=='__main__':
    ar.start()
    try:report(*map(Path,sys.argv[1:]))
    finally:ar.close()
