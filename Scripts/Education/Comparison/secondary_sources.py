"""Resolve CMake references on both git trees and inventory edited routines by side."""
import ast
import re
import hashlib
from pathlib import Path
from difflib import SequenceMatcher
from parallel_parents import objects,read,write,lab,zero,blobs,Counter,defaultdict,sp

repo=lab/'Nmsdk.git'
def batch(ids,kind,store):
    ids=sorted(set(ids))
    raw=sp.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(store),'cat-file','--batch'],
                        input=('\n'.join(ids)+'\n').encode())
    offset=0
    for oid in ids:
        pos=raw.index(b'\n',offset)
        obj,t,n=raw[offset:pos].decode().split()
        payload=raw[pos+1:pos+1+int(n)]
        assert t==kind and obj==oid==hashlib.sha1(raw[offset+41:pos]+b'\0'+payload).hexdigest()
        yield oid,payload
        offset=pos+2+int(n)
    assert offset==len(raw)

def indexes(commits,store,pins):
    roots={oid:payload.splitlines()[0].split()[1].decode() for oid,payload in batch(commits,'commit',store)}
    trees={}
    need=set(roots.values())
    while need:
        more=set()
        for oid,raw in batch(need,'tree',store):
            children=[]
            i=0
            while i<len(raw):
                j=raw.index(b'\0',i)
                mode,name=raw[i:j].split(b' ',1)
                name=name.decode('utf-8',errors='replace')
                child=raw[j+1:j+21].hex()
                i=j+21
                if mode==b'40000':
                    more.add(child)
                elif mode!=b'160000' and not name.lower().endswith('.cpp'):continue
                children.append((name,child,mode))
            trees[oid]=children
        need=more-trees.keys()
    def descend(oid,path,commit):
        for name,obj,mode in trees[oid]:
            if mode==b'160000':pins[commit,path+name]=obj
            elif mode==b'40000':yield from descend(obj,path+name+'/',commit)
            else:yield name,path+name,obj
    for commit,tree in roots.items():
        yield commit,descend(tree,'',commit)

def groups(r):
    path=r['path']
    if path.endswith('.py'):return 'training-runner' if path.endswith('/run.py') else 'recording-check'
    if path=='Tests/TestStorage/main.cpp':return 'prototype-test'
    if path.startswith('LLM/'):return 'index-utility'
    if path.startswith('Build/Tools/') or path.startswith('Build/RdkQTcp'):return 'other-utility'
    if path.startswith('Build/Qt/') and path.endswith('main.cpp'):return 'qt-startup'
    if path.startswith('App/') and path.endswith('.cpp'):return 'console-startup'
    if path.lower().startswith('tests/'):return 'test-build'
    if path.startswith(('Docs/','Scripts/')):return 'probe-build'
    if path.startswith('App/'):return 'console-build'
    return 'project-build'

def ranges(lines,path):
    text=b'\n'.join(lines).decode('utf-8',errors='replace')
    if path.endswith('.py'):
        result=defaultdict(set)
        for node in ast.walk(ast.parse(text.lstrip('\ufeff'))):
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
                for i in range(node.lineno-1,node.end_lineno):result[i].add(node.name)
        return result
    result=defaultdict(set)
    if path.endswith('.cpp'):
        # Associate source lines with routine definitions, including multiline declarations.
        text=re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                    lambda m:'\n'*m[0].count('\n'),text,flags=re.S)
        for m in re.finditer(r'\b([a-zA-Z_]\w*)\s*\([^;{}]*?\)\s*(?:const\s*)?\{',text):
            if m[1] in ('basicLib','find_if','for','while','if','catch','switch'):continue
            depth=1
            for j in range(m.end(),len(text)):
                depth+=(text[j]=='{')-(text[j]=='}')
                if depth==0:break
            for i in range(text.count('\n',0,m.start()),text.count('\n',0,j)+1):result[i].add(m[1])
    else:
        cmd=''
        for i,line in enumerate(text.split('\n')):
            start=re.match(r'^\s*([a-zA-Z_]\w*)\s*\(',line)
            if start:cmd=start[1].lower()
            if cmd:result[i].add(cmd)
            if ')' in line.split('#')[0]:cmd=''
    return result

def main():
    rs=[r for r in read('Secondary-Nmsdk') if r['finding']=='no-target-markers']
    assert len(rs)==941
    data=blobs(repo,[r[k] for r in rs for k in ('before','after')])
    functions={}; edits=[];requests=defaultdict(list)
    for r in rs:
        path=r['path']
        a,b=[data[r[k]] for k in ('before','after')]
        ops=SequenceMatcher(None,a,b,autojunk=False).get_opcodes()
        total=0
        for side,key,col in [('before','parent',1),('after','commit',3)]:
            obj=r[side]
            if obj==zero:continue
            lines=data[obj]
            if obj not in functions:functions[obj]=ranges(lines,path)
            positions=[i for op in ops if op[0]!='equal' for i in range(op[col],op[col+1])]
            total+=len(positions)
            if not positions:continue
            routines=sorted({n for i in positions for n in functions[obj][i]})
            content=[lines[i].split(b'#')[0] for i in positions] if r['scope']=='build' else [lines[i] for i in positions]
            names=sorted({s.decode() for line in content for s in re.findall(rb'[\w.-]+\.cpp\b',line,re.I)}) if r['scope']=='build' else []
            for name in names:requests[r[key]].append((r['commit'],side,path,name))
            blocks=[str(op[col]+1)+'-'+str(op[col+1]) for op in ops if op[0]!='equal' and op[col]<op[col+1]]
            edits.append([r['commit'],r['parent'],path,side,obj,groups(r),' '.join(blocks),len(positions),
                          ' '.join(routines),' '.join(names)])
        assert total==int(r['edited_lines'])
    refs=[]
    pins={};pending=defaultdict(list)
    for rev,files in indexes(requests,repo,pins):
        names=defaultdict(list)
        for name,path,oid in files:names[name.lower()].append(('Nmsdk',rev,path,oid))
        for commit,side,cmake,name in requests[rev]:
            pending[rev,commit,side,cmake,name].extend(names[name.lower()])
    mirrors={'Rdk':lab/'Rdk.git','Libraries/Nmsdk-PulseLib':lab/'Nmsdk-PulseLib.git'}
    for lib in ['Rdk-BasicLib','Rdk-CvBasicLib','Rdk-HardwareLib','Nmsdk-MotionControlLib']:
        mirrors['Libraries/'+lib]=Path('Libraries')/lib
    for module,mirror in mirrors.items():
        store=Path(module).name
        if not (mirror/'HEAD').exists() and not (mirror/'.git').exists():continue
        byrev=defaultdict(list)
        for key in pending:
            pin=pins.get((key[0],module))
            if pin and not pending[key]:byrev[pin].append(key)
        if not byrev:continue
        available=[h for h,r in objects(mirror,byrev).items() if r.endswith(' commit')]
        for pin,files in indexes(available,mirror,{}):
            names=defaultdict(list)
            for name,path,oid in files:names[name.lower()].append((store,pin,path,oid))
            for key in byrev[pin]:pending[key].extend(names[key[-1].lower()])
    unresolved=[]
    for (rev,commit,side,cmake,name),options in sorted(pending.items()):
        if not options:
            miss='unresolved'
            if name in ('training_core_probes.cpp','branch_update_probes.cpp','extracted_probes.cpp'):miss='generated-output'
            if name=='llama.cpp':miss='directory'
            unresolved.append([commit,side,cmake,rev,name,miss])
        for opt in options or [('', '', '', '')]:
            refs.append([commit,side,cmake,rev,name,len(options),*opt])
    print(len(edits),len(requests),len(refs),len({r[-1] for r in refs if r[-1]}),Counter(r[5] for r in refs))
    write('Secondary-Unresolved','commit side cmake tree_commit name status',unresolved)
    write('Secondary-Ranges','commit parent path side blob domain lines count routines_or_commands cpp_names',edits)
    write('Secondary-References','commit side cmake tree_commit name candidates repository revision source blob',refs)
if __name__=='__main__':main()
