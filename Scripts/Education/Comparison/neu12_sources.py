"""Trace relevant library links across the supplied NeuroMatlab history and NEU-12 manuscript."""
from sources import mdl
from n05_history import git,tips,Path,root,io,zipfile,hashlib
from campaign import table
import re,sys

folder='Results/NEU12/'
def history():
    inputs={}
    revs=git('rev-list','--reverse','--topo-order',*tips).decode().splitlines()
    for rev in revs:
        for record in git('ls-tree','-rz',rev).decode().split('\0'):
            if not record:continue
            meta,path=record.split('\t',1)
            if not re.search(r'\.(mdl|slx)(\.r\d{4}[ab])?$',path,re.I):continue
            inputs.setdefault((meta.split()[2],path),[]).append(rev)
    found=[];results=[]
    patterns=[b'Multistate Membrane Cell',b'Multistate Membrane',b'Simple Cell MembraneCap',b'Afferent1',b'Eye Muscle']
    data={}
    for (blob,path),commits in inputs.items():
        if blob not in data:
            b=git('cat-file','blob',blob)
            if b.startswith(b'PK'):
                with zipfile.ZipFile(io.BytesIO(b)) as z:
                    b=b'\n'.join(z.read(n) for n in z.namelist() if n.endswith('.xml'))
            refs=re.findall(rb'(?:SourceBlock\s+"|Name="SourceBlock">)([^"<]+)',b)
            data[blob]=[int(term.lower() in b.lower()) for term in patterns],refs
        flags,refs=data[blob]
        results.append([blob,path,commits[0],len(commits),*flags,len(refs)])
        for ref in sorted(set(refs)):
            if any(term.lower() in ref.lower() for term in patterns):
                found.append([blob,path,ref.decode('utf-8',errors='replace').replace('\n',' '),refs.count(ref)])
    table(folder+'Versions','blob path first_topological_commit commits multistate_cell multistate_membrane membrane_cap afferent eye_muscle source_blocks',results)
    table(folder+'References','blob path reference occurrences',found)
    base=Path('.lab/NeuroMatlab')
    assert git('rev-parse','HEAD').decode().strip()==tips[0] and not git('status','--porcelain')
    edges=[]
    for pattern in ('N03*/*.mdl','N04*/*.mdl','N02*/PotentialDependentChannels.mdl'):
        path,=base.glob(pattern)
        _,_,links=mdl(path)
        for group,line,a,k,b,j in links:
            if not group and a and b:edges.append([path.name,line,a.replace('\\n',' '),k,b,j])
    table(folder+'Connections','scheme line source port target input',edges)
    print(len(revs),'commits',len(data),'objects',len(results),'object paths',len(edges),'connections')
    print(sorted(set(r[1] for r in results if r[4] and 'Library' not in r[1])))

def manuscript(path):
    import olefile
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='0aa766e44cce8f54c1ea8671af316c35bc3d88c05688ac99b3bb485243d072e4'
    rows=[]
    with olefile.OleFileIO(str(path)) as f:
        for fig,object_id,labels in [(3,'_1405624325',['Генератор','Порог']),
                                     (5,'_1405622481',['Мотонейрон','Афферентный','угла','воздействия','управления'])]:
            for part in ('VisioDocument','\x03EPRINT'):
                b=f.openstream(['ObjectPool',object_id,part]).read()
                if part.endswith('EPRINT'):
                    assert b[40:44]==b' EMF' and all(x.encode('utf-16le') in b for x in labels)
                rows.append([fig,object_id,part.lstrip('\x03'),len(b),hashlib.sha256(b).hexdigest()])
    table(folder+'Objects','figure object stream bytes sha256',rows)

if __name__=='__main__':
    history()
    if len(sys.argv)>1:manuscript(Path(sys.argv[1]))
