"""Read the pinned NeuroMatlab snapshot. Static values are separate from compiled masks."""
from pathlib import Path
import re,zipfile,hashlib,sys,csv
from collections import Counter
from lxml import etree as xml
root=Path('Docs/Audit/Neuron-Models-Comparison/MATLAB')
root.mkdir(parents=True,exist_ok=True)
def write(stem,cols,rows):
    with (root/(stem+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f);out.writerow(cols.split());out.writerows(rows)
props='A P1 P2 PW ST OOn1 OOff1 OOn2 OOff2 NM FB IT Rc Cc RR ACm ECm ARm ERm ARFm ERFm T ksi gamma Rs U0 sign Weight UseKsi switchOff SecretionTC DecompositionTC tau_m Cm E_L V_reset V_th InitialCondition Threshold Amplitude Gain PhaseDelay Period PulseWidth SampleTime'.split()
solvers='Solver SolverName StartTime StopTime RelTol AbsTol MaxStep FixedStep'.split()
def mdl(p):
    stack=[];info={};blocks=[];edges=[]
    for n,line in enumerate(p.read_text(encoding='cp1251',errors='replace').splitlines(),1):
        m=re.match(r'\s*(\w+)\s+\{\s*$',line)
        if m:
            stack.append((m[1],n,{}));continue
        if not stack:continue
        if line.strip()=='}':
            kind,i,fields=stack.pop()
            path='/'.join(b.get('Name','').replace('\\n',' ') for t,_,b in stack if t=='Block')
            if kind=='Block':
                blocks.append([str(i),path,fields.get('Name','').replace('\\n',' '),fields.get('BlockType',''),fields.get('SourceBlock','').replace('\\n',' '),fields])
            if kind in ('Line','Branch'):
                prev=next((x for t,_,x in reversed(stack) if t=='Line'),{})
                edges.append((path,str(i),fields.get('SrcBlock',prev.get('SrcBlock','')),fields.get('SrcPort',prev.get('SrcPort','')),fields.get('DstBlock',''),fields.get('DstPort','')))
            continue
        m=re.match(r'^\s*(\w+)\s+(.+?)\s*$',line)
        if m:
            k,v=m.groups();v=v.strip('"')
            stack[-1][2][k]=v
            if k in solvers:info[k]=v
    return info,blocks,edges
def slx(p):
    info={};blocks=[];edges=[]
    with zipfile.ZipFile(p) as z:
        for f in z.namelist():
            if not (f.startswith('simulink/systems/system_') or f in ('simulink/blockdiagram.xml','simulink/configSet0.xml')):continue
            t=xml.fromstring(z.read(f),xml.XMLParser(resolve_entities=False))
            if 'configSet' in f:
                info={v.get('Name'):v.text for v in t.iter('P') if v.get('Name') in solvers};continue
            for b in t.iter('Block'):
                fields={k.get('Name'):k.text or '' for k in b.findall('P')+b.findall('InstanceData/P')}
                blocks.append([b.get('SID'),Path(f).stem,b.get('Name','').replace('\n',' '),b.get('BlockType'),fields.get('SourceBlock','').replace('\n',' '),fields])
            for i,l in enumerate(t.iter('Line')):
                src=l.findtext('P[@Name="Src"]','')
                for target in l.iterfind('.//P[@Name="Dst"]'):
                    edges.append((Path(f).stem,i,*src.partition('#')[::2],*target.text.partition('#')[::2]))
    return info,blocks,edges
def scan(base):
    manifest=[];records=[];lines=[];params=[]
    for p in sorted(base.rglob('*')):
        if p.suffix.lower() not in ('.mdl','.slx') or 'MC03' in str(p) or '.git' in p.parts:continue
        name=p.relative_to(base).as_posix()
        info,blocks,edges=(slx if p.suffix=='.slx' else mdl)(p)
        manifest.append([name,hashlib.sha256(p.read_bytes()).hexdigest(),len(blocks),len(edges),*[info.get(k,'') for k in solvers]])
        for i,path,b,kind,ref,values in blocks:
            records.append([name,i,path,b,kind,ref])
            params.extend([name,i,path,b,k,values[k]] for k in props if k in values)
        lines.extend([name,*e] for e in edges)
    write('Sources','model sha256 blocks links '+' '.join(solvers),manifest)
    write('Blocks','model sid_or_line system name kind source',records)
    write('Links','model system line source port target inlet',lines)
    write('Masks','model sid_or_line system name property expression',params)
    print(len(manifest),len(records),len(lines),len(params))
if __name__=='__main__':scan(Path(sys.argv[1]))
