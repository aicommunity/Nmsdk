"""Link every selected experiment to its protocol, measured evidence and scope."""
import json
from pathlib import Path
from functools import lru_cache
from model_selection import read,root,base,unique,check,generate
import table2022

def protocol(r):
    path=r['protocol']
    spec=json.loads((root/path).read_text(encoding='utf-8-sig'))
    g=r['group'];uid=r['case'];hz=int(r['Hz'])
    if r['publication']=='2022':
        check(hz in spec['rates_Hz'] and r['series']=='C2',r)
        b=unique([b for b in table2022.batches if b['group']==g])
        c=unique([c for c in table2022.settings(b) if c['id']=='C2_'+uid])
    else:
        if 'batches' not in spec:
            check(hz in spec['rates_Hz'] and g==spec['group'],r)
            spec=json.loads((root/spec['parent']).read_text())
        b=unique([b for b in spec['batches'] if b['group']==g and hz in b['hz']])
        c=unique([c for c in b['cases'] if c['id']==uid])
    return b,c

@lru_cache(None)
def source(path):
    check(path.endswith('.csv'),path)
    return read(path[:-4])

def compare_profiles(r):
    prefix='Results/Table2022/Common64/'
    group,uid=r['group'],r['case']
    profiles=[x for x in source(prefix+'Summary.csv') if x['group']==group and x['case']==uid]
    keys=['C2','C2Swap','C3Swap','C3'] if uid=='CSNM' else ['C2','C3']
    check(len(profiles)==len(keys),r)
    b=unique([b for b in table2022.batches if b['group']==group])
    output=[]
    for key in keys:
        row=unique([x for x in profiles if x['profile']==key])
        c=unique([c for c in table2022.settings(b) if c['id']==key+'_'+uid])
        check(row['Hz']=='64000' and float(row['Gain'])==c['Gain'] and
              row['UseKsi']==str(c['properties']['UsePresynapticInhibition']),row)
        measures=[x for x in source(prefix+'Measurements.csv') if x['selected']=='True' and
                  (x['profile'],x['group'],x['case'])==(key,group,uid)]
        check(len(measures)==(3 if uid=='IaF' else 4),row)
        check(all(x['digitized']==row['digitized'] for x in measures),row)
        synapses=[x for x in source(prefix+'Inputs.csv') if
                  (x['profile'],x['group'],x['case'])==(key,group,uid)]
        check(len(synapses)==4*c['Nsyn'],row)
        resistance=2e7/c['Gain']
        check(all(float(x['Resistance'])==resistance and
                  float(x['inhibition'])==int(c['properties']['UsePresynapticInhibition']) for x in synapses),row)
        width=None
        if uid!='IaF':
            def same(x):
                return (x['profile'],x['group'],x['case'],x['Hz'])==(key,group,uid,'64000')
            width=unique([x for x in source('Results/Table2022/Widths/Summary.csv')
                          if same(x) and x['window']=='response'])
            check(width['min_count']==width['max_count']==row['matlab_count'],width)
            pulses=[float(x['width_ms']) for x in source('Results/Table2022/Widths/Signals.csv')
                    if same(x) and x['window']=='response' and x['model']=='MATLAB']
            check(len(pulses)==int(row['matlab_count']),width)
            width=dict(width,durations=pulses)
        output.append(dict(row,measurements=measures,resistance=resistance,width=width))
    return output

def project_settings(r):
    group=r['group']
    project='Article2022/'+group
    helpfile=Path('Bin/Configs/SpikeSamples/NM-Neurons')/project/'README.md'
    description=helpfile.read_text(encoding='utf-8')
    doc=unique([x for x in source('Project-Descriptions.csv') if x['project']==project])
    import hashlib
    check(hashlib.sha256(description.encode()).hexdigest()==doc['sha256_lf'],project)
    records=[x for x in source('Results/Table2022/Projects/Replay.csv')
             if x['group']==group and x['case']==r['case']]
    check(len(records)==8 and all(x['project_sha256']==x['experiment_sha256'] for x in records),r)
    for hz in ['8000','64000']:
        for profile in ['C2','C3']:
            pair=[x for x in records if x['Hz']==hz and x['profile']==profile]
            check([x['trial'] for x in pair]==['1','2'] and len({x['project_sha256'] for x in pair})==1,r)
    text=description.split('## Дополнительный опыт. ')[1].split('## Источник')[0].strip()
    return dict(name=project,title=doc['title'],instructions=text)

def build():
    publications={r['id']:r for r in read('Publications/Publications')}
    anchors=read(base)
    selected=read('Model-History/Selection')
    check([[str(v) if v is not None else '' for v in x] for x in generate()]==
          [list(r.values())[:-1] for r in selected],'stale selection')
    rates=read('Model-History/Frequency')
    detail=read('Model-History/Frequency-Detail')
    intervals=read('Model-History/Intervals')
    check(len(intervals)==78,'interval coverage')
    results=[]
    for r,f in zip(selected,rates,strict=True):
        check(all(r[k]==f[k] for k in ('publication','group','case','series','count','max_event_ms','max_curve_au'))
              and r['Hz']==f['cpp_Hz'],f)
        rates_by_model={v['implementation']:v['frequency_Hz'] for v in detail
                        if (v['group'],v['case'])==(r['group'],r['case']) and v['frequency_Hz']}
        if int(r['count'] or 0)>1:
            check(set(rates_by_model)==({'MATLAB','Article',*r['native'].split()} if r['publication']=='2022'
                  else {'MATLAB','PulseLib','Article'}),r)
            item=unique([x for x in intervals if (x['group'],x['case'])==(r['group'],r['case'])])
            check(item['cpp_Hz']==r['Hz'] and item['series']==r['series'] and
                  int(item['intervals'])==int(r['count'])-1 and
                  {item['left'],item['right']}<=set(rates_by_model),item)
            r['interval']=item
            values=list(map(float,rates_by_model.values()))
            check(100*(max(values)/min(values)-1)==float(f['spread_pct']),f)
        else:
            check(not rates_by_model and not f['spread_pct'],r)
        r.update(frequencies=rates_by_model,spread_pct=f['spread_pct'])
        a=anchors[int(r['anchor'])-2]
        check(all(a[k]==r[k] for k in ('publication','group','case')),r)
        for path,nums in [('evidence','rows'),('curve_table','curve_rows')]:
            if r[path]:
                data=source(r[path])
                check(r[nums] and all(2<=int(i)<=len(data)+1 for i in r[nums].split()),r)
        b,c=protocol(r)
        for k in ['Ns','Nd','Mode']:
            check(str(c[k])==a[k],(r,k))
        variant=c['properties'].get('ModelVariant')
        check(('' if variant is None else str(variant))==a['ModelVariant'],r)
        sites=c.get('sites',[])
        if r['publication']=='2015' and r['case']=='Motor':sites=[1,-1]
        if a['Nsyn']!=str(c['Nsyn']):check(len(sites)==int(a['Nsyn']),r)
        native={'BioMidpoint Bio2Midpoint':'NSPNeuronBio и NSPNeuronBio2 · Midpoint',
                'IaFMidpoint':'NPulseNeuronIaF · IaFMidpoint'}.get(r['native'],r['native'])
        if r['native']=='IaFMidpoint':
            native+=' + NPulseChannelIaFGrid, NPulseLTZoneIaFGrid, NPulseSynapseMidpoint'
        elif r['group'] in ('ModGen','ModGenSyn'):
            native+=' + NPulseChannelZeroStart, NPLTZone, NPSynapseBio'
        elif r['group']=='Pairs':
            native+=' + NPulseChannelMidpoint, NPulseSynapseMidpoint'
        elif r['publication'] in ('N02','N03','2022'):
            native+=' + NPulseChannelMidpoint, NPulseLTZoneMidpoint, NPulseSynapseMidpoint'
        if r['group']=='Y2021T200K2':native+=' · NPulseSynapseProfile, NPulseLTZoneProfile'
        if r['publication']=='N01':native+=' · NPulseChannelV01Midpoint, NPulseLTZoneMidpoint'
        limits={'N01':'Времена импульсов согласованы. Потенциал тела выходит за допуск. Сохранена шкала модели v0.1.',
                'N02':'Проверены условия схемы NeuroMatlab. Сверка рисунков авторской редакции 2012 года вынесена в отдельное исследование.',
                'N03':'Сопоставление по авторской рукописи. Проверяется потенциал дендрита.',
                '2015':'Поздняя схема N05 2021 года. Параметры рисунка 10 статьи 2015 года однозначно не установлены.',
                '2022':'Серия C2 основана на схеме SLX. Это отдельная проверка от расчёта C3 по тексту статьи.'}
        note=limits[r['publication']]
        if r['group']=='Y2021T200K2':
            note+=' В опыте длительностью 14,5 с при 32 кГц согласованы оба фронта возвратного сигнала. В эталоне связаны два ядра Article2022 вне UNet. Отдельный опыт с прямой связью в UNet приведён ниже.'
        if r['group']=='Pairs':
            note+=' При 128 кГц учитываются моменты переключения внутри шага. Обратная связь рассчитывается заранее, эталонные ядра связаны вне UNet. Ниже приведён отдельный опыт с прямыми связями.'
        if r['group'] in ('ModGen','ModGenSyn'):note+=' Подпороговый режим. Фронты и ширина входа проверены на сетке 64 кГц.'
        if variant==4:note+=' Активность многосостоянийного сегмента может сохраняться до тормозного импульса.'
        extra={'profiles':compare_profiles(r),'project':project_settings(r)} if r['publication']=='2022' else {}
        if r['group']=='Pairs':
            folder='Results/LinkedCurves/Grid/Direct/'
            candidates=[x for x in source(folder+'Comparison.csv') if x['cell']==r['case']
                        and x['e']=='7' and x['pass_time']==x['pass_curve']=='True']
            x=min(candidates,key=lambda v:int(v['Hz']))
            spec=folder+r['case'][:-1]+'-'+x['Hz']+'/Protocol.json'
            direct=json.loads((root/spec).read_text())['batches'][0]
            check(direct['hz']==[int(x['Hz'])] and r['count']==x['count'],x)
            check(unique([z for z in direct['cases'] if z['id']==r['case']])==c,r)
            extra['direct']=dict(x,protocol=spec,evidence=folder+'Comparison.csv')
        if r['group']=='Y2021T200K2':
            path='Results/N05-Saved/Grid/Return/Comparison.csv'
            cells=[x for x in source(path) if x['cell']==r['case'] and x['Hz']=='256000']
            one,two=([x for x in cells if x['coefficient']==k] for k in ('1','2'))
            check(len(one)==len(two)==3 and all(x['pass_edges']=='True' for x in one),cells)
            counts={x[side]:x['starts_'+side] for x in two for side in ('left','right')}
            check(len(counts)==3 and all(x[('starts_'+side)]==counts[x[side]]
                  for x in two for side in ('left','right')),two)
            number,={x['starts_'+side] for x in one for side in ('left','right')}
            extra['feedback']=dict(evidence=path,count=number,counts=counts,
                worst=max(float(x[k]) for x in one for k in ('max_start_ms','max_end_ms')))
        results.append(dict(r,**extra,component=native,inputs=a['Nsyn'],sites=sites,case_spec=c,
                     conditions={k:v for k,v in b.items() if k not in ('cases','hz','frequency_hz','native')},
                     note=note))
    return dict(papers={k:v for k,v in publications.items() if k in {r['publication'] for r in selected}},cases=results)

def page():
    template=Path(__file__).with_name('model_guide.html').read_text(encoding='utf-8')
    return template.replace('__DATA__',json.dumps(build(),ensure_ascii=False,allow_nan=False).replace('<',r'\u003c'))

if __name__=='__main__':
    (root/'Model-History/Guide-RU.html').write_bytes(page().encode())
