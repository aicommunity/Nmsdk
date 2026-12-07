from pathlib import Path
import json, xml.etree.ElementTree as ET
root=Path('C:/Projects/TimeLearnerWorker/jobs/windows-elder-recognition-images-diff-a2')
left=json.loads((root/'source-class-definitions.json').read_bytes())
right=json.loads((root/'recognition-class-definitions.json').read_bytes())
differences=[]; aliases={}; equal_non_xml=True
for a,b in zip(left,right):
    assert a['name']==b['name']
    x,y=dict(a),dict(b);xs,ys=dict(x.pop('snapshot')),dict(y.pop('snapshot'))
    one=xs.pop('native_xml');two=ys.pop('native_xml');xs.pop('native_xml_sha256');ys.pop('native_xml_sha256')
    equal_non_xml &= x==y and xs==ys
    def walk(u,v,path):
        if u.tag!=v.tag or u.text!=v.text or u.tail!=v.tail or len(u)!=len(v):
            differences.append({'class':a['name'],'path':path,'kind':'tag_text_tail_or_children','source':ET.tostring(u,encoding='unicode')[:1000],'recognition':ET.tostring(v,encoding='unicode')[:1000]})
        if u.attrib!=v.attrib:
            changed={k:[u.get(k),v.get(k)] for k in set(u.attrib)|set(v.attrib) if u.get(k)!=v.get(k)}
            if set(changed)=={'Type'}:
                key=tuple(changed['Type']);aliases[key]=aliases.get(key,0)+1
            else:differences.append({'class':a['name'],'path':path,'kind':'attributes','changed':changed})
        assert len(differences)<=150
        for i,(c,d) in enumerate(zip(u,v)):walk(c,d,path+'/'+str(i)+':'+str(c.tag))
    walk(ET.fromstring(one),ET.fromstring(two),'/'+a['name'])
print(json.dumps({'classes':len(left),'all_non_xml_fields_equal':equal_non_xml,'type_alias_counts':[{'source':a,'recognition':b,'count':n} for (a,b),n in sorted(aliases.items())],'other_xml_differences':differences,'files':[{'name':p.name,'bytes':p.stat().st_size} for p in root.glob('*definitions.json')],'scientific_verdict':None}))
