"""Compare historical scalar fields by XML path. Run at SDK root with Python + lxml."""
import csv, subprocess, re, sys, math
from pathlib import Path
from lxml import etree as ET
from collections import defaultdict, Counter

def git(*args):
    return subprocess.check_output(['git','-C','Bin',*args])

rev='bfb7f2ca1'
files=git('diff','--name-only','-z',rev+'^',rev).decode().split('\0')
current=defaultdict(list)
for name in git('ls-files','-z','Configs').decode().split('\0'):
    current['/'.join(name.split('/')[-2:]).lower()].append(name)
batch=subprocess.Popen(['git','-C','Bin','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
def blob(key):
    batch.stdin.write(key.encode()+b'\n')
    batch.stdin.flush()
    info=batch.stdout.readline().split()
    if info[-1]==b'missing': return b''
    return batch.stdout.read(int(info[-1])+1)[:-1]

def fields(data):
    data=re.sub(rb'[\x00-\x08\x0b\x0c\x0e-\x1f]',b' ',data)
    tree=ET.fromstring(data,ET.XMLParser(encoding='windows-1251',huge_tree=True,resolve_entities=False)).getroottree()
    out={}
    for e in tree.iter():
        if e.get('Type') not in ('double','float','d','f','long double') or not e.text: continue
        try: value=float(e.text.replace(',','.'))
        except ValueError: continue
        out[tree.getpath(e)]=(value,e.sourceline,e.tag,e.text)
    return out

rows=[]
for name in files:
    if not name.lower().endswith('.xml'): continue
    a,b=[blob(r+':'+name) for r in (rev+'^',rev)]
    if not a or not b: continue
    try: before,after=fields(a),fields(b)
    except ET.XMLSyntaxError as exc:
        print(name,exc); continue
    candidates=current['/'.join(name.split('/')[-2:]).lower()]
    dest=name if name in candidates else candidates[0] if len(candidates)==1 else ''
    moved=re.sub(r'/a.demcheva/(\d)_',r'/a.demcheva/0\1_',name.replace('Configs/','Configs/Users/',1))
    if moved in current['/'.join(moved.split('/')[-2:]).lower()]: dest=moved
    if name.startswith('Configs/a.demcheva/MotionControl_Test/'):
        dest='Configs/SpikeSamples/MC1-PCN/MotionControl_Test/'+name.split('/')[-1]
    targets=[dest]
    if name.startswith('Configs/Boiko/'):
        targets.extend(x for x in candidates if x.startswith('Configs/SpikeSamples/NeuralElements/'))
    for dest in targets:
        data=blob('b2b398787:'+dest) if dest else b''
        now=fields(data) if data else {}
        lines=data.splitlines(True)
        edits=0
        for key,(old,_,tag,raw) in before.items():
            if key not in after: continue
            bad=after[key][0]
            if math.isclose(old,bad,rel_tol=1e-13): continue
            prefix=re.match(r'^[+-]?\d+',raw.strip())
            trunc=prefix and float(prefix[0])==bad and '.' in raw
            status='review'
            val=None
            if key in now:
                val,line,_,txt=now[key]
                if val!=bad: status='preserved'
                elif trunc and '[' not in key:
                    status='restore'
                    if '--apply' in sys.argv:
                        find=('>'+txt+'</'+tag+'>').encode()
                        assert lines[line-1].count(find)==1,(dest,key)
                        lines[line-1]=lines[line-1].replace(find,('>'+repr(old)+'</'+tag+'>').encode())
                        edits+=1
            rows.append((name,key,old,bad,dest,val,status))
        if edits:
            result=b''.join(lines)
            assert len(fields(result))==len(now)
            target=Path('Bin',dest)
            existing=target.read_bytes()
            assert existing.replace(b'\r\n',b'\n') in (data.replace(b'\r\n',b'\n'),result.replace(b'\r\n',b'\n')), dest
            if b'\r\n' in existing and b'\r\n' not in result:
                result=result.replace(b'\n',b'\r\n')
            target.write_bytes(result)
batch.stdin.close()
batch.wait()
with open('Docs/Audit/Numeric-Parameters-Integrity.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['source','xpath','before','after','project','current','action'])
    w.writerows(rows)
print(Counter(r[-1] for r in rows))
