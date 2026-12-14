"""Reconstruct distinct N05 pairs as stored, including the R2008a backup as a control."""
from snapshot2015 import git, root, csv, hashlib, Path, io, zipfile

out = root/'Results/2015/Evolution'
base = Path('.lab/n05-blobs')
mdl = 'N05 Reflexive inhibition/MN_Renshow_system.mdl'
lib = 'NeuroModelerLibrary.mdl'
tips = ['38938b6858dd26b4492f1f8e1c2b08bcbcd611a0', 'd843ecf666a5e8c9f705882ba6be49c73772bb35']

def table(name, header, rows):
    out.mkdir(exist_ok=True, parents=True)
    with (out/name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def prepare():
    assert git('rev-parse','--is-shallow-repository').strip()==b'false'
    pairs, history, sources = {}, [], []
    revisions = git('log','--format=%H,%cs','--reverse','--topo-order',*tips).decode().splitlines()
    for line in revisions:
        rev,date = line.split(',')
        tree = {path: meta.split()[2] for meta,path in
                (row.split('\t',1) for row in git('ls-tree','-r',rev).decode().splitlines())}
        if mdl not in tree:
            history.append([rev,date,'absent','','',tree.get(lib,'')])
            continue
        for path in (mdl,mdl+'.r2008a'):
            if path not in tree:
                continue
            key = tree[path],tree[lib]
            label = pairs.setdefault(key,'v%02d'%(len(pairs)+1))
            history.append([rev,date,path,label,*key])
            if any(row[0]==label for row in sources):
                continue
            folder = (base/label).resolve()
            with zipfile.ZipFile(io.BytesIO(git('-c','core.autocrlf=false','archive','--format=zip',rev))) as z:
                for name in z.namelist():
                    if name.endswith('/'):
                        continue
                    target = (folder/name).resolve()
                    assert target.is_relative_to(folder)
                    data = z.read(path if name==mdl else name)
                    if target.exists():
                        assert target.read_bytes()==data
                    else:
                        target.parent.mkdir(exist_ok=True,parents=True)
                        target.write_bytes(data)
            model = (folder/mdl).read_bytes()
            library = (folder/lib).read_bytes()
            assert model==git('cat-file','blob',key[0]) and library==git('cat-file','blob',key[1])
            sha = lambda b: hashlib.sha256(b).hexdigest()
            sources.append([label,rev,date,path,mdl,sha(model),sha(library),sha(model.replace(b'\r\n',b'\n'))])
    table('History.csv','revision date path pair model_blob library_blob',history)
    table('Sources.csv','pair revision date stored_as model sha256 library_sha256 lf_sha256',sources)
    print(len(revisions),'commits',len(pairs),'pairs')

if __name__=='__main__':
    prepare()
