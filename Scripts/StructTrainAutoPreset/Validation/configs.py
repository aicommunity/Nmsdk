"""Generate matched, runnable NNeuronLearner projects. Execute at the repository root."""
from pathlib import Path
import json
import shutil
import xml.etree.ElementTree as ET

base = Path('Bin/Configs/StructTrainAutoPreset')
dest = base / 'Comparison'
manifest = json.loads((base.parent / 'StructTrainClassic/Prepared/manifest.json').read_text(encoding='utf-8-sig'))
inputs = {str(r['id']): r['pattern'] for r in manifest['dataset']}
inputs['mean'] = [(a+b)/2 for a, b in zip(inputs['51'], inputs['61'])]
keys = list(map(str, manifest['selected_ids'])) + ['51', '61', 'mean']
assert len(set(keys)) == 13
captions = dict(A='Структурное обучение с единичной структуры',
                B='Начальное приближение как готовая структура',
                C='Начальное приближение и структурное дообучение')
aim = dict(A='Все пять дендритов начинают с одного сегмента и одного синапса. Измерьте время до автоматического сброса флага обучения.',
           B='После сборки структура уже считается окончательной. Число итераций и модельное время обучения равны нулю. Проверьте неизменность длин, синапсов и параметров при предъявлении паттерна.',
           C='Начальные длины, синапсы и параметры мембран должны совпасть с вариантом B. После сборки нейрон корректирует структуру до штатного завершения. Сопоставьте время с A и пики с B.')

def measured(key,mode):
    root=Path('Reports/StructTrainAutoPreset/Validation')
    labels={'I':'исходная интеграция 8743a357','II':'после слияний a4aa7f5f','III':'исправления 68be940'}
    lines=['','## Контрольные значения для повторения','',
           'Ниже приведён первый из трёх совпавших повторов каждой версии. D и S перечислены от первого входа до калибровочного. Ошибка времени — максимум по четырём входам относительно пятой сомы. Ошибка амплитуды — максимальное относительное отклонение от отдельно измеренного единичного эталона.','']
    for label,desc in labels.items():
        path=root/label/'results.json'
        if not path.exists():return ''
        rows=json.loads(path.read_text(encoding='utf8'))
        r=next(r for r in rows if r['key']==key and r['mode']==mode and r['rep']==1)
        lines.append(f'### {label}. {desc}')
        lines.append('')
        lines.append(f"Стартовые D = {r['initial']['D']}, S = {r['initial']['S']}.")
        if r['state']=='limit':
            lines.append(f"К 100 с обучение не завершилось. Закончено {r['iterations']} итераций. Последний снимок D = {r['final']['D']}, S = {r['final']['S']}. Контроль готового нейрона пропущен.")
        else:
            lines.append(f"После {r['iterations']} итераций D = {r['final']['D']}, S = {r['final']['S']}. Модельное время обучения {r['train_s']:.3f} с, вместе с одним контролем {r['total_s']:.4f} с.")
            response=f"первый выходной импульс через {r['working']['spikes'][0]*1000:.1f} мс" if r['spike'] else 'выходного импульса нет'
            sync=f"ошибка времени {r['max_ms']:.1f} мс" if not r['no_peak'] else f"нет положительного пика на входах {r['no_peak']}"
            lines.append(f"При пороге 100 {sync}, ошибка амплитуды {r['unit']['relmax']*100:.2f}%. При пороге 0,0115 {response}.")
        lines.append('')
    return '\n'.join(lines).rstrip()+'\n'

def generate():
    for key in keys:
        src = base / ('learner-' + key)
        for mode in captions:
            p = dest / key / mode
            p.mkdir(exist_ok=True, parents=True)
            for name in ['Interface.xml', 'project.ini']:
                shutil.copyfile(src/name, p/name)
            for name in ['Model_00.xml', 'Parameters_00.xml']:
                tree = ET.parse(src/name)
                t = tree.find('.//Subject/Parameters')
                if name == 'Parameters_00.xml':
                    assert list(map(float,t.findtext('InputPattern').split())) == inputs[key]
                t.find('InputPattern').text = '\n'.join(format(v,'.17g') for v in inputs[key])
                # SetExperimentNum switches to external control even for number zero.
                if t.find('ExperimentNum') is not None:
                    t.remove(t.find('ExperimentNum'))
                t.find('CalculateMode').text = '0'
                t.find('ExperimentMode').text = '0'
                t.find('IsNeedToTrain').text = str(int(mode != 'B'))
                t.find('LTZThreshold').text = t.findtext('FixedLTZThreshold' if mode=='B' else 'TrainingLTZThreshold')
                ET.SubElement(t, 'UseAutoPreset', t.find('IsNeedToTrain').attrib.copy()).text = str(int(mode!='A'))
                ET.indent(tree, space='\t')
                tree.write(p/name, encoding='utf-8', xml_declaration=False)
            label = 'среднее № 51 и № 61' if key=='mean' else '№ '+key
            text = f"""# Iris {label}. {mode}. {captions[mode]}

## Что сравниваем

Один NNeuronLearner получает один и тот же паттерн. Четыре признака Iris задают задержки входных импульсов, пятый импульс задаёт момент калибровки. Задержки в секундах по порядку входов — {', '.join(format(v,'.17g') for v in inputs[key])}.

{aim[mode]}

## Запуск

1. Откройте свежую копию этой папки. У Subject должны быть UseAutoPreset = {int(mode!='A')}, IsNeedToTrain = {int(mode!='B')}, CalculateMode = 0, ExperimentMode = 0. Не меняйте номер эксперимента.
2. Запустите расчёт при 2000 тактах в секунду и частоте 1,5 Гц. Задержка генераторов равна 0,1 с плюс соответствующий элемент паттерна. Учебный порог равен 100, рабочий — 0,0115.
3. {'Проверьте отклик за первое предъявление.' if mode=='B' else 'Остановите расчёт после сброса IsNeedToTrain. Если через 100 модельных секунд флаг ещё поднят, запишите незавершённое обучение.'} Сверьте DendriteLength и NumSynapse с сегментами и возбуждающими синапсами на последних сегментах Subject.Neuron.

## Ожидаемый результат

Проверьте времена максимумов пяти сом, отклонения от пятой сомы и амплитуды относительно односегментного эталона. Запишите факт и время выходного импульса. Сброс флага сам по себе не доказывает синхронизации. Для измерения без обратного влияния спайка стенд отдельно предъявляет тот же паттерн при пороге 100.
"""
            (p/'README.md').write_text(text+measured(key,mode), encoding='utf8')
    validate()

def validate():
    for key in keys:
        for name in ['Model_00.xml','Parameters_00.xml']:
            normalized = []
            for mode in captions:
                p = dest/key/mode
                assert 'README.md' in (p/'project.ini').read_text(encoding='utf-8-sig')
                t = ET.parse(p/name).getroot()
                s = t.find('.//Subject/Parameters')
                assert list(map(float,s.findtext('InputPattern').split())) == inputs[key]
                for k,v in [('UseAutoPreset',mode!='A'),('IsNeedToTrain',mode!='B'),('LTZThreshold',0.0115 if mode=='B' else 100)]:
                    assert float(s.findtext(k)) == v
                    s.remove(s.find(k))
                normalized.append(ET.tostring(t))
            assert len(set(normalized))==1
    print('Matched projects:', len(keys)*3)

if __name__ == '__main__':
    generate()
