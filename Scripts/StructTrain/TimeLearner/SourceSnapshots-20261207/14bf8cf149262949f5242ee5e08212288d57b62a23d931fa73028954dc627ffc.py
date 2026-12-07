from pathlib import Path
import json,subprocess,hashlib,sys
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7'
sys.path.insert(0,str(R));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
d=json.loads((V/'BibliographicSources-20261205.json').read_bytes())
repos={'root':R,'PulseLib':Path('E:/Science-Repo/pulselib-capacitance-acceptance'),'Bin':Path('E:/Science-Repo/nmsdk-bin-integrate-20261205'),'Rdk':Path('E:/Science-Repo/rdk-class-image-portability')}
def git(repo,*args):return subprocess.check_output(['git','-C',str(repos[repo]),*args])
def locator(repo,commit,path):
    raw=git(repo,'show',commit+':'+path)
    return dict(repository=repo,commit=commit,origin=git(repo,'remote','get-url','origin').decode().strip(),path=path,git_blob=git(repo,'rev-parse',commit+':'+path).decode().strip(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
current='70198e9f477c8ca178d2d496da3ba71e240f6556';accepted='a803fea469b576667fb2138c50c9c8281f942800'
for path in ['Core/TimeLearner/MeasuredLengthSearch.cpp','Core/TimeLearner/MeasuredSynapseCountSearch.cpp','Core/TimeLearner/MeasuredResistanceSearch.cpp','Core/TimeLearner/BoundedTraining.cpp','Core/NNeuronTimeLearnerResistanceBounds.h']:
    g=d['source_groups'][0]
    if not any(z['path']==path and z['commit']==current for z in g['locators']):g['locators'].append(locator('PulseLib',current,path))
for name in ['HistoricalPhaseAAlgorithmIdentity-20261205.json','HistoricalAugustColdStart.ru.md']:
    d['source_groups'][7]['locators'].append(locator('root',accepted,'Docs/StructTrain/TimeLearner/'+name))
d['source_groups'][7]['current_scope_clarification']='Original effective Phase A configuration and original PulseLib identify Classic with parametric/Rs normalization. Saved-state replay and the separately documented cold Train remain different evidence levels; no V2 guarantees are retroactively assigned.'
d['source_snapshot_root']=accepted;d['previous_catalogue']='BibliographicSources-20261205.json';d['unchanged_source_ids']=list(range(1,10));d['new_experiment_performed']=False
seen=set()
for group in d['source_groups']:
    for z in group['locators']:
        q=(group['source_id'],z['repository'],z['commit'],z['path']);assert q not in seen;seen.add(q)
        if 'git_tree' in z:
            assert git(z['repository'],'rev-parse',z['commit']+':'+z['path']).decode().strip()==z['git_tree'],q
            assert git(z['repository'],'cat-file','-t',z['git_tree']).strip()==b'tree',q
        else:
            fresh=locator(z['repository'],z['commit'],z['path']);assert fresh==z,q
write_json_record(V/'BibliographicSources-Final-20261205.json',d,output_root=R)
old=(V/'BibliographicSources-20261205.ru.md').read_text('utf8').replace('\r\n','\n')
old=old.replace('# Каталог источников научных описаний TimeLearner','# Каталог источников научных описаний TimeLearner: итоговая сверка')
for ident in [1,8]:
    group=d['source_groups'][ident-1];addition=[]
    earlier=json.loads((V/'BibliographicSources-20261205.json').read_bytes())['source_groups'][ident-1]['locators']
    oldpaths={(z['repository'],z['commit'],z['path'])for z in earlier}
    for z in group['locators']:
        if (z['repository'],z['commit'],z['path'])in oldpaths:continue
        addition.append('- ['+z['path']+']('+z['origin'].removesuffix('.git')+'/blob/'+z['commit']+'/'+z['path']+'), '+z['repository']+', commit `'+z['commit']+'`.')
    marker='<a id="source-'+str(ident+1)+'"></a>'
    assert old.count(marker)==1
    note=('Уточнение исходного алгоритма: конфигурация Phase A использует настройку сопротивлений обычной топологии. Холодное обучение на исходном коде и последующие реальные Test при трёх порогах документированы отдельно; это не три независимых Train. Современные гарантии V2 историческому состоянию не приписываются.' if ident==8 else 'Дополнительно закреплены исходные функции измеренного поиска длины, числа синапсов, сопротивлений, ранжирования и численных границ; их определения используются при итоговой сверке формул.')
    old=old.replace(marker,'\n'.join(addition)+'\n\n'+note+'\n\n'+marker)
p=V/'BibliographicSources-Final-20261205.ru.md'
with p.open('x',encoding='utf8',newline='\n')as f:f.write(old)
print(json.dumps(dict(source_groups=len(d['source_groups']),exact_verified_locators=len(seen)),ensure_ascii=False))
