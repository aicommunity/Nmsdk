"""Classify every disputed scalar with historical sources and the second load pass."""
from pathlib import Path
import csv, subprocess, re, math, sys
from collections import Counter
from functools import lru_cache
import lxml.etree as et

audit=Path('Docs/Audit')
dest=audit/'Branch-History'
def rows(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def show(repo,obj):
    return subprocess.check_output(['git','-C','.lab/history/'+repo+'.git','--no-lazy-fetch','show',obj])
@lru_cache(None)
def historical(name,rev):
    return et.fromstring(show('Nmsdk-Bin',rev+':'+name),et.XMLParser(encoding='windows-1251',resolve_entities=False))
@lru_cache(None)
def present(name):
    return et.parse('Bin/'+name,et.XMLParser(encoding='windows-1251',resolve_entities=False))
def value(x):return float(x.replace(',','.'))

def investigate(replay):
    pinned=show('Nmsdk','c043dcb81ef:.gitmodules')
    assert b'Nmsdk-PulseLib' in pinned
    for repo,sha in [('Libraries/Nmsdk-PulseLib','6943c32a'),('Bin','5adb73da'),('Rdk','fff68da3')]:
        link=subprocess.check_output(['git','-C','.lab/history/Nmsdk.git','--no-lazy-fetch','rev-parse','c043dcb81ef:'+repo])
        assert link.decode().startswith(sha)
    assert subprocess.check_output(['git','-C','.lab/history/Nmsdk-Bin.git','--no-lazy-fetch','rev-parse','5adb73da^']).startswith(b'bfb7f2ca1')
    def code(stem):return show('Nmsdk-PulseLib','6943c32a:Core/'+stem+'.cpp').decode('utf8',errors='replace')
    lib=code('NPulseLibrary')
    syn=code('NPulseSynapse');gen=code('NPulseGenerator')
    assert 'atof(GetNodeText())' in show('Rdk','fff68da3:Core/Serialize/USerStorageXML.cpp').decode(errors='replace')
    prop=show('Rdk','fff68da3:Core/Engine/UProperty.h').decode(errors='replace')
    assert re.search(r'this->SetterR &&[^;]+throw UIProperty::EPropertySetterFail[^;]+;\s*}\s*v=value;',prop)
    assert 'Delay = Delay + InputPattern[i]' in code('NNeuronTrainer')
    assert 'TimeConstant.SetDataDirect(0.00144)' in code('NPulseLTZone')
    assert 'PatternDuration = (1/(NeuronTrainer->SpikesFrequency)) - pulse_length' in code('NLogicalNot')
    assert 'Frequency = PatternFrequency;' in gen and 'if (UsePatternOutput)\n  Frequency = 0;' in gen
    src={(x['project'],x['xpath']):x['source'] for x in rows(audit/'Numeric-Parameters-Integrity.csv')}
    data=rows(dest/'Disputed-Values.csv')
    assert len(data)==486
    records=[]
    for r in data:
        file,path=r['project'],r['xpath']
        name=path.rsplit('/',1)[1]
        f=src[file,path]
        pre,=historical(f,'bfb7f2ca1^').xpath(path)
        post,=historical(f,'bfb7f2ca1').xpath(path)
        now,=present(file).xpath(path)
        before,after,observed=map(float,(r['pre_bfb7'],r['post_bfb7'],r['full_profile']))
        assert value(pre.text)==before and value(post.text)==after and value(now.text)==after
        owner=now.getparent().getparent()
        assert owner.get('Class')==r['owner']
        parent=owner.getparent().getparent()
        def get(obj,key):return value(obj.findtext('Parameters/'+key))
        def own(key):return get(owner,key)
        details=''
        if name=='Delay':
            assert parent.get('Class')=='NNeuronTrainer'
            idx=int(re.fullmatch('Source([0-9]+)',owner.tag)[1])-1
            pattern=[value(v) for v in parent.findtext('Parameters/InputPattern').split()]
            offset=get(parent,'Delay')
            assert idx>=0 and pattern[idx]==after
            expected=offset+pattern[idx]
            details=f'Delay={offset}, InputPattern[{idx}]={after}'
            kind='derived-delay'
            assert math.isclose(expected,before,rel_tol=1.e-14),(details,expected,before)
        elif name=='PatternDuration':
            rate=get(parent,'SpikesFrequency')
            width=own('PulseLength')
            expected=1/rate-width
            assert expected==before and after==1-width
            details=f'1/{rate} - {width}'
            kind='derived-window'
        elif name=='Frequency':
            assert own('UsePatternOutput')==1 and own('UseTransitSignal')==0 and own('PatternFrequency')==before
            expected=0. if r['parent']=='NLogicalNot' else before
            details=f'Frequency=0 on Reset, PatternFrequency={before} while active'
            kind='burst-idle' if expected==0 else 'burst-active'
        elif name=='TimeConstant':
            expected=.00144
            assert own('UseSpikeStabilizer')==1 and own('UseLTZIntegtation')==1
            details='UseSpikeStabilizer=1, setter writes 0.00144'
            kind='stabilizer'
        else:
            assert re.match(r'^0\.',pre.text) and name in ('SecretionTC','DissociationTC','TypicalPulseDuration','PulseLength')
            source=gen if name=='PulseLength' else syn
            assert re.search('::Set'+name+r'\([^{}]+\{\s*if\s*\(value\s*<=\s*0\)\s*return false;',source)
            expected=.005 if name=='DissociationTC' else .001
            if name in ('SecretionTC','DissociationTC'):
                section=lib.split('UploadClass("'+r['owner']+'",')[0].rsplit('UploadClass(',1)[1]
                assert 'DissociationTC=0.005;' in section
                assert 'SecretionTC=0.001;' in (syn if r['owner']=='NPSynapseBio' else section)
            else:assert name+'=0.001;' in source
            details='If decimal separator is comma, atof returns zero. Setter rejects zero. Registered initial value matches.'
            kind='rejection-consistent'
        assert math.isclose(expected,observed,rel_tol=1.e-14),(path,details,expected,observed)
        records.append([file,path,r['owner'],f,pre.text,post.text,kind,details,expected,observed,
                        pre.getparent().getparent().get('Class',''),post.getparent().getparent().get('Class',''),
                        'unknown','retain'])
    tokens=[r[4] for r in records]
    results=subprocess.check_output([replay],input='\n'.join(tokens)+'\n',text=True).splitlines()
    assert len(results)==len(records)
    for row,line in zip(records,results):
        dot,comma=map(float,line.split())
        assert dot==value(row[4])
        if row[6]=='rejection-consistent':
            # Verified above for each corresponding setter and registered class.
            assert comma==0. and dot>0. and row[8]==value(row[5])
        if row[6]=='derived-delay':
            assert comma==0. and math.isclose(dot-.1,value(row[5]),abs_tol=1.e-14)
        row.extend([dot,comma])
    with (dest/'Dependent-Values.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow('project xpath owner original_file before_text after_text mechanism evidence expected_current observed_current class_before class_after historical_intent decision atof_dot atof_comma'.split())
        w.writerows(records)
    print(Counter(r[6] for r in records))
    print(Counter((r[10],r[11]) for r in records if r[10]!=r[11]))
if __name__=='__main__':investigate(Path(sys.argv[1]).resolve())
