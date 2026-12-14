"""Verify every public field in projects made from the current registered neurons."""
from element_lifecycle import *

def connected(base,sha):
    from lxml import etree
    result=[]
    for name in keys():
        if not name.startswith('NArticleNeuron'):continue
        d=base/name/'connected'
        marker=d/'complete'
        if not marker.is_file():
            prepare(d,name,base/name/'factory.xml')
            for file in ('Model_00.xml','Parameters_00.xml'):
                t=read(d/file)
                src=read(base/'NPulseRestSource/factory.xml')[0]
                src.remove(src.find('Links'))
                src.find('Parameters/Amplitude').text='0'
                comp=t.find('Model/Components')
                comp.insert(0,src)
                comp.set('Size','2')
                if file=='Model_00.xml':
                    links=t.find('Model/Links')
                    edge=etree.SubElement(links,'elem',Type='ULink')
                    etree.SubElement(edge,'Item',Type='ULinkSide',Name='Output',Index='-1').text=src.tag
                    etree.SubElement(edge,'Connector',Type='ULinkSide',Name='Input',Index='-1').text='Cell'
                    links.set('Size',str(len(links)))
                save(d/file,t)
            observe(d,name,NMSDK_EDUCATION_LIFECYCLE=str(d))
            marker.write_text(sha)
        assert marker.read_text()==sha
        old=base/name/'project'
        message=b'expected a row of input amplitudes'
        assert message in (old/'console.log').read_bytes() and message not in (d/'console.log').read_bytes()
        before=checked(old,name)
        for stage,items in checked(d,name).items():
            changes=list(diff(before[stage],items))
            step=stage.endswith('FirstStep')
            assert len(changes)==int(step) and items[name,'ready'][1]=='1',(name,stage,changes)
            if step:assert before[stage][name,'ready'][1]=='0'
            result.append([name,stage,before[stage][name,'ready'][1],items[name,'ready'][1],len(changes),sha])
    assert len(result)==84
    table(target+'/Connected','registration stage unconnected_ready zero_input_ready differences console_sha256',result)

def replay(base):
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    stats=[];deltas=[]
    output=io.StringIO()
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow(['stage','component','class','property','value'])
    for name in keys():
        src=base/name
        assert (src/'complete').read_text()==sha
        project_dir=src/'project'
        marker=project_dir/'complete'
        if not marker.is_file():
            prepare(project_dir,name,src/'factory.xml')
            observe(project_dir,name,NMSDK_EDUCATION_LIFECYCLE=str(project_dir))
            marker.write_text(sha)
        assert marker.read_text()==sha
        data=checked(project_dir,name)
        previous=trace(src/'trace.tsv')['Reset']
        assert data['opened']==data['Reset']
        for stage,fields in data.items():
            writer.writerows([stage,p,kind,k,v] for (p,k),(kind,v) in sorted(fields.items()))
        order=[s for s in data if s!='opened']
        before='factoryReset'
        for stage in order:
            fields=data[stage]
            deltas.extend([name,before,stage,*r] for r in diff(previous,fields))
            previous=fields
            before=stage
        start=data['FirstStep']
        stable=sum(start==data[f'cycle{i}_FirstStep'] for i in [1,2,3])
        stats.append([name,len(start),sum(k=='children' for _,k in start),stable,
                      sum(k=='ready' and v!='1' for (_,k),(_,v) in start.items()),sha])
        print(name,stable,flush=True)
    connected(base,sha)
    table(target+'/Projects','registration fields nodes stable_cycles not_ready console_sha256',stats)
    table(target+'/Project-Changes','registration before after path field old_class old_value new_class new_value',deltas)
    (root/target/'Projects.csv.gz').write_bytes(gzip.compress(output.getvalue().encode('utf-8'),mtime=0))
    print(len(stats),len(deltas),output.getvalue().count('\n')-1)

if __name__=='__main__':replay(Path(sys.argv[1]).resolve())
