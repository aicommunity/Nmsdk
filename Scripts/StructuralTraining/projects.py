"""Rebuild one-channel demos from the archived Iris encoding, without rounded delays."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
configs = root/'Bin/Configs'
demo = configs/'StructuralTraining'
source = configs/'StructTrainAutoPreset/SynapseComparison/Equal/22/A'
iris = {r['id']: r for r in json.loads((configs/'StructTrainClassic/Prepared/manifest.json').read_text(encoding='utf8'))['dataset']}
iris[0] = {'id':'mean-51-61','class':2,'pattern':[(a+b)/2 for a,b in zip(iris[51]['pattern'],iris[61]['pattern'])]}
ragged = [22,37,45,60,64,84,90,51,61,0,111,129,134]
one = [22,60,111]
old = ET.parse(configs/'!OldConfigs/Test_3classes_4ex/Model_00.xml').find('.//*[@Class="NClassifier"]/Parameters/TrainingPatterns')
historical = list(map(float,old.text.split()))
assert len(historical)==60
for i in range(12):
    iris[-i-1] = dict(id=f'archive-{i+1}', **{'class':1+i//4}, pattern=historical[5*i:5*i+5])

def xmlproject(folder, kind, backend, ids, lateral=True, rectangular=False):
    target = demo/folder
    target.mkdir(exist_ok=True,parents=True)
    multi = kind=='NClassifier'
    classifier = multi or kind=='NSpikeClassifier'
    examples = [iris[i] for i in ids]
    counts = [sum(x['class']==k for x in examples) for k in sorted({r['class'] for r in examples})]
    assert len(set(counts))==1 or multi
    for name in ['Model_00.xml','Parameters_00.xml']:
        tree = ET.parse(source/name)
        subject=tree.find('.//Subject')
        subject.set('Class',kind)
        fields=subject.find('Parameters')
        def prop(key, tp, value, **kw):
            element=fields.find(key)
            if element is None:
                element=ET.SubElement(fields,key,Type=tp,PType='257',IoType='17',**kw)
            element.text=str(value)
        def drop(*keys):
            for key in keys:
                if fields.find(key) is not None: fields.remove(fields.find(key))
        if kind!='NNeuronLearner':
            drop('InitialSomaPotential','ExperimentMode','ExperimentNum','DendriteLength','NumSynapse','UseAutoPreset','AdditionalInputPattern')
            prop('CalculateMode','int',6)
        if classifier:
            drop('EnableDebug')
            prop('NeuronTrainerClassName','std::string',backend)
            prop('UseLateralInhibition','bool',int(lateral))
            prop('DataFromFile','bool',0)
            prop('UseTransitSignal','bool',0)
            prop('StructureBuildMode','int',2 if multi else 1)
            if multi:
                prop('NumClasses','int',len(counts))
                prop('SizeTrainingSet','int',counts[0])
                if not rectangular:
                    prop('TrainingSetSizes','simplevector',' '.join(map(str,counts)),Size=str(len(counts)),elemType='int')
            else:
                drop('CalculateMode')
                prop('NumNeurons','int',len(counts))
            prop('TrainingPatterns','MDMatrix<double>','\n'.join(' '.join(map(str,row['pattern'])) for row in examples),Rows=str(len(ids)),Cols='5')
        prop('InputPattern','MDMatrix<double>','\n'.join(map(str,examples[0]['pattern'])))
        ET.indent(tree,space='\t')
        tree.write(target/name,encoding='utf-8')
    (target/'project.ini').write_text((source/'project.ini').read_text().replace('Autocreated configuration','Structural training • '+folder),encoding='utf8')
    (target/'Interface.xml').write_bytes((source/'Interface.xml').read_bytes())
    # No evaluation object is used twice, even if its encoded pattern has another Iris ID.
    used={tuple(x['pattern']) for x in examples}
    rows=[dict(id=str(x['id']),pattern=x['pattern'],role=0,split=0,**{'class':str(x['class'])}) for x in examples]
    for k in range(1,4):
        n=0
        for i in range(50*k-49,50*k+1):
            x=iris[i]
            key=tuple(x['pattern'])
            if key in used: continue
            used.add(key)
            rows.append(dict(id=str(i),pattern=x['pattern'],role=int(not classifier and k!=1),split=1 if n<5 else 2,**{'class':str(k)}))
            n+=1
    (target/'patterns.json').write_text(json.dumps(dict(schema='pulse.patterns/1',units='s',dataset=rows),ensure_ascii=False,indent=2),encoding='utf8')
    summary = ' / '.join(map(str,counts))
    expected = ('Проверь дерево из трёх классов, число прототипов по классам '+summary+
        '. Наблюдай выход каждого нейрона и '+
        ('три нейрона ИЛИ. ' if multi else 'конкуренцию на сомах. ')+
        'Латеральное торможение '+('включено.' if lateral else 'выключено.')+
        ' Отдельно учти тишину и ответы нескольких классов. Высокая точность на этих данных не гарантируется.' if classifier else
        'Сравни времена максимумов относительно пятого входа и амплитуды относительно собственной цели. '
        'После обучения сравни срабатывание на основном и отвлекающем паттернах. Порог подбирай только по калибровке.')
    (target/'README.md').write_text(f"""# Структурное обучение • {folder}

Модель {kind}, обучение {backend}. Входы 1–4 задают задержки Iris, пятый вход задаёт калибровочный импульс 200 мс. Прототипы {', '.join(str(x['id']) for x in examples)}. Источник задержек — {'архив Test_3classes_4ex' if rectangular else 'StructTrainClassic/Prepared/manifest.json'}. Время модели идёт с шагом 0,5 мс. Частота 1,5 Гц, задержка начала 100 мс, пороги 100 и 0,0115 В.

## Проведение опыта

Открой специальную форму Subject. Выбери обучение, дождись окончания и проверь результаты на независимых строках из patterns.json. Для повтора открой исходный проект заново. Данные и конфигурацию опыта сохраняй в отдельном каталоге результатов.

## Что проверить

{expected} При проверке длины дендритов, число синапсов и физические параметры должны остаться неизменными. Ограничение времени не означает сходимости. Серия предназначена для проверки работы модели и интерфейса. Выборка Iris ранее использовалась для исследования этого алгоритма.
""",encoding='utf8')

if __name__=='__main__':
    xmlproject('Learner','NNeuronLearner','NNeuronLearner',[22])
    xmlproject('Trainer','NNeuronTrainer','NNeuronTrainer',[22])
    for name in ('Learner','Trainer'):
        backend='NNeuron'+name
        xmlproject('Spike'+name,'NSpikeClassifier',backend,one)
        for key,ids in [('MC01',one),('MC02',list(range(-1,-13,-1))),('MC03',ragged),
                        ('MC04',[i+j for i in (0,50,100) for j in range(1,11)]),('MC05',ragged),('MC06',ragged)]:
            xmlproject(key+name,'NClassifier',backend,ids,key!='MC05',key=='MC02')
