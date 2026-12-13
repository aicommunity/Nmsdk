"""Factorial replay of pre-resave scalars in the two XML layers, on private copies."""
from pathlib import Path
from collections import defaultdict, Counter
import hashlib, re, shutil, sys
from parallel_parents import read, write
from lxml import etree as et
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run import execute

def xml(f):
    return et.parse(str(f),et.XMLParser(encoding='windows-1251',resolve_entities=False))

def num(s):
    return float(s.replace(',','.'))

def property_node(tree,r):
    node,=tree.xpath(r['xpath'])
    assert node.getparent().getparent().get('Class')==r['owner']
    return node

def replay(dest):
    dest=dest.resolve()
    assert dest.is_relative_to(Path('.lab').resolve())
    dest.mkdir(parents=True)
    release=Path('.lab/xml-reload/Bin')
    exe=dest/'Bin/Platform/Win/NeuroModelerConsole.exe'
    for k in ('ClDesc','RTlibs','Styles','Platform/Win'):
        shutil.copytree(release/k,dest/'Bin'/k,ignore=shutil.ignore_patterns('*.projecthist','EventsLog','*.log','*.dmp'))
    assert hashlib.sha256(exe.read_bytes()).hexdigest()==next(r['sha256'] for r in read('XML-Reload-Release') if r['file']==exe.name)
    rows=read('Disputed-Lineage')
    projects=defaultdict(lambda:defaultdict(list))
    for r in rows:
        path=Path(r['project'])
        projects[path.parent][path.name].append(r)
    result=[]
    assert len(projects)==31
    for i,(project,docs) in enumerate(sorted(projects.items())):
        print(i,project.name,flush=True)
        src=Path('Bin')/project
        assert set(docs)=={'Model_00.xml','Parameters_00.xml'}
        for mode in range(4):
            d=dest/'copies'/str(i)/str(mode)
            d.mkdir(parents=True)
            ini=(src/'project.ini').read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
            assert not re.search(rb'([A-Za-z]:[\\/]|[.][.][\\/])',ini)
            (d/'project.ini').write_bytes(ini)
            shutil.copyfile(src/'Interface.xml',d/'Interface.xml')
            for name,records in docs.items():
                tree=xml(src/name)
                for r in records:
                    node=property_node(tree,r)
                    assert num(node.text)==num(r['after_mass'])
                    if mode & (1 if name=='Model_00.xml' else 2):
                        node.text=r['before_mass']
                # Round-trip all four arms identically, including the control.
                tree.write(str(d/name),encoding='windows-1251',xml_declaration=True)
                for r in records:
                    assert property_node(xml(d/name),r).text==property_node(tree,r).text
            execute(exe,d,['-s','-t','0.001','-S','-x'],d/'run.log')
            assert b'name not found:' not in (d/'run.log').read_bytes()
            for name,records in docs.items():
                saved=xml(d/name)
                for r in records:
                    value=num(property_node(saved,r).text)
                    if mode==0:assert value==num(r['saved_full_profile']),(r['id'],value)
                    label='before' if value==num(r['before_mass']) else 'after' if value==num(r['after_mass']) else 'other'
                    result.append([r['id'],mode,value,label])
    assert len(result)==1944
    write('Disputed-Control','id mode saved state',result)
    classify(rows,result)

def classify(rows,result):
    values=defaultdict(dict)
    for i,mode,value,label in result:values[i][mode]=(value,label)
    stats=Counter()
    for r in rows:
        a=values[r['id']]
        assert a==values[r['twin']] and len(a)==4
        stats[r['mechanism'],*(a[k][1] for k in range(4))]+=1
    print(stats)
    write('Disputed-Summary','mechanism current model_only parameters_only both records',[[*k,n] for k,n in sorted(stats.items())])

if __name__=='__main__':
    replay(Path(sys.argv[1]))
