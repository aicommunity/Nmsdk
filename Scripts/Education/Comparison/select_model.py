"""Look up matched cases and restore a chosen input project without rerunning the laboratory."""
import argparse,csv,hashlib,zipfile
from pathlib import Path
from xml.sax.saxutils import escape

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))

def unpack(base,key,dest,verify_only=False):
    selected={r['path']:r for r in read(base/'Matched-Inputs.csv') if key is None or r['path'].rsplit('/',1)[0]==key}
    if not selected:raise ValueError(key)
    with zipfile.ZipFile(base/'Matched-Inputs.zip') as archive:
        if key is None:assert sorted(archive.namelist())==sorted(selected)
        bundle={}
        for name,r in selected.items():
            raw=archive.read(name)
            if len(raw)!=int(r['bytes']) or hashlib.sha256(raw).hexdigest()!=r['sha256']:
                raise ValueError('File mismatch '+name)
            if not verify_only:bundle[name.rsplit('/',1)[1]]=raw
    if verify_only:return len(selected)
    allowed={'project.ini','Model_00.xml','Parameters_00.xml','Interface.xml'}
    if key.startswith('N05/'):
        allowed.update(('ReturnLevel.ini','ReturnTimes.ini'))
        for name in ('Model_00.xml','Parameters_00.xml'):
            for table in ('ReturnLevel.ini','ReturnTimes.ini'):
                label=('>'+table+'</FileName>').encode()
                if bundle[name].count(label)!=1:raise ValueError(name)
                path=escape((dest.resolve()/table).as_posix())
                bundle[name]=bundle[name].replace(label,('>'+path+'</FileName>').encode('cp1251'))
    if set(bundle)!=allowed:raise ValueError(key)
    dest.mkdir(parents=True,exist_ok=False)
    for name,data in bundle.items():
        with (dest/name).open('xb') as f:f.write(data)
    return dest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,default=Path('Docs/Audit/Neuron-Models-Comparison/Model-History'))
    for field in ('publication','series','group','case','Hz','project'):
        parser.add_argument('--'+field)
    parser.add_argument('--export',type=Path)
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('--events',action='store_true',help='Require matching spike times in all three pairs')
    args=parser.parse_args()
    base=args.base
    rows=read(base/'Matched-Cases.csv')
    if args.verify:
        n=unpack(base,None,None,True)
        projects={r['path'].rsplit('/',1)[0] for r in read(base/'Matched-Inputs.csv')}
        assert projects=={r['project'] for r in rows}
        assert {r['series'] for r in rows}=={r['series'] for r in read(base/'Matched-Simulink.csv')}
        print(n,'files,',len(projects),'projects,',len(rows),'comparisons')
        if args.export is None:return
    for field in ('publication','series','group','case','Hz','project'):
        value=getattr(args,field)
        if value is not None:rows=[r for r in rows if r[field]==value]
    if args.events:rows=[r for r in rows if r['all_three_025ms']=='True']
    if not rows:parser.error('No matching case')
    if args.export:
        keys={r['project'] for r in rows}
        if len(keys)!=1:parser.error('Select a single --project before export')
        print(unpack(base,keys.pop(),args.export))
    for r in rows:
        print(*(r[k] or '-' for k in ('project','case','series','native','reference','criterion','both','all_three_025ms')),sep='\t')

if __name__=='__main__':main()
