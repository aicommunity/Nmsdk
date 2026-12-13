"""Verify the curated evidence maps. Derive defaults from the checked parameter table."""
from campaign import root,spec,Path,csv,json,table
import re

def rows(path):
    with (root/path).open(encoding='utf-8-sig',newline='') as f:
        data=list(csv.DictReader(f))
    assert data and all(None not in r and None not in r.values() for r in data),path
    return data

def build():
    # The source maps are maintained alongside the results. Regenerating an
    # earlier, static copy here discarded later studies and public properties.
    for path in ['Publications/Publications','Equations/Equation-Mapping','Compatibility']:
        rows(path+'.csv')
    header=Path('Libraries/Nmsdk-PulseLib/Core/NArticleNeuron.h').read_text(encoding='utf8')
    names=set(re.findall(r'\bptPubParameter>\s+(\w+)',header))
    params=rows('Parameters/Parameter-Mapping.csv')
    assert len(params)==len(names) and names=={r['reference'] for r in params}
    baseline={}
    for r in params:
        val=json.loads(r['default'])
        if r['unit']=='флаг':
            assert val in (0,1)
            val=bool(val)
        baseline[r['reference']]=val
    steps=['prototype','TakeObject','Build','Reset']
    actual={stage:{} for stage in steps}
    for r in rows('Parameters/Factory-Lifecycle.csv'):
        if r['component']=='NArticleNeuron' and r['property'] in baseline:
            actual[r['stage']][r['property']]=r['value']
    # Keep the original 67-registration campaign intact. New reference
    # options have a separate, repeated four-prototype lifecycle record.
    for r in rows('Parameters/Conductance-Lifecycle.csv'):
        if r['profile']=='factory' and r['component']=='NArticleNeuron' and r['stage'] in steps:
            stage=actual[r['stage']]
            old=stage.setdefault(r['property'],r['value'])
            assert old==r['value']
    for stage,values in actual.items():
        assert values.keys()==names,(stage,names-values.keys())
        for name,value in values.items():
            parsed=[float(t) for t in value.split()] if isinstance(baseline[name],list) else float(value)
            assert parsed==baseline[name],(stage,name,parsed,baseline[name])
    variants=rows('Native-PulseLib/Model-Variants.csv')
    built={r['registration'] for r in variants if r['evidence']=='Build'}
    trees=rows('Native-PulseLib/Component-Tree.csv')
    assert built=={r['registration'] for r in trees if not r['path']}
    history=rows('../Branch-History/File-History.csv')
    table('Model-History/Changes','date commit branch path subject relation',
          [(r['time'],r['sha'],r['witness_ref'],r['path'],r['subject'],r['relative_to_base'])
           for r in history if r['repository']=='Nmsdk-PulseLib'])
    specification=json.loads(spec.read_text())
    specification['reference_defaults']=baseline
    specification['source_index']='Parameters/Parameter-Mapping.csv'
    specification['criteria']={'repeat':'bitwise series','spike_count':'exact','peak_au':.0005,'delay_ms':.25,'frequency_pct':1}
    spec.write_text(json.dumps(specification,indent=2),encoding='utf8')
    print(len(names),'defaults at',len(steps),'stages,',len(variants),'records,',len(built),'built')

if __name__=='__main__':build()
