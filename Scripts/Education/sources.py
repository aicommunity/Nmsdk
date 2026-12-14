"""Inventory model parameters without executing MATLAB or SLX code."""
from pathlib import Path
import sys, csv, hashlib, zipfile, collections
from lxml import etree as xml
root=Path(sys.argv[1])
with open(sys.argv[2],'w',newline='',encoding='utf-8-sig') as f:
    out=csv.writer(f)
    out.writerow(['model','sha256','blocks','property','value','instances'])
    for directory in ('Experiments/Neuroinfo21Msk','N08 IaF tests','N2021 UniNeuron'):
        for file in sorted((root/directory).glob('*.slx')):
            digest=hashlib.sha256(file.read_bytes()).hexdigest()
            counter=collections.Counter()
            with zipfile.ZipFile(file) as z:
                for key in z.namelist():
                    if not (key.startswith('simulink/systems/') or key=='simulink/blockdiagram.xml'):continue
                    tree=xml.fromstring(z.read(key),parser=xml.XMLParser(resolve_entities=False))
                    for block in tree.iter('Block'):
                        src=block.findtext('P[@Name="SourceBlock"]','').replace('\n',' ')
                        if src:counter[src,'reference','']+=1
                        for param in block.findall('InstanceData/P'):
                            name=param.get('Name')
                            if name in 'tau_m Cm E_L V_reset V_th NM FB T switchOff ACm ARm ECm ERm ARFm ERFm SecretionTC DecompositionTC UseKsi Rs ksi U0 Weight sign A P1 P2 PW ST OOn1 OOff1'.split():
                                counter[src,name,param.text or '']+=1
                        if block.get('BlockType')=='Gain' and block.findtext('P[@Name="Gain"]')=='0.3':
                            counter['Gain','Gain','0.3']+=1
            for (src,prop,val),count in sorted(counter.items()):
                out.writerow([file.relative_to(root).as_posix(),digest,src,prop,val,count])
