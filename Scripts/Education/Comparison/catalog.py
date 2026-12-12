"""Materialize the evidence tables. No estimation of missing MATLAB samples."""
from campaign import *
import re
from collections import Counter

def rows(path):
    return list(csv.DictReader((root/path).open(encoding='utf-8-sig')))
def readtable(key,columns,data):
    r=[l.split('|') for l in data.strip().split('\n')]
    assert all(len(x)==len(columns.split()) for x in r),key
    table(key,columns,r)
readtable('Publications/Publications','id reference experiment evidence limitation source',"""
N01|Романов С. П., Бахшиев А. В. Математическое моделирование процессов преобразования импульсных потоков в естественном нейроне|SimpleNeuronTest, NeuronSizeActivity, PresynapticInhibition|Корневой Readme.Ru.txt|Внутреннее описание N01 приводит иную публикацию 2009 г. Связь неоднозначна|https://neuromodeler.ru/index.php?Itemid=676&catid=67&id=24%3A2012-11-07-16-42-21&lang=ru&option=com_content&view=article
N02|Бахшиев А. В., Романов С. П. Воспроизведение реакций естественных нейронов как результат моделирования структурно-функциональных свойств мембраны и организации синаптического аппарата. Нейрокомпьютеры, 2012, № 7, с. 25–35|MultiSizeCells, FFCharacteristic, FFCharacteristicBySize, LongDendriteCells, LongDendriteCells2|Привязка каталога NeuroMatlab и маски MDL|Электрический синапс и пейсмекер требуют других механизмов|https://ailab.ru/resources/downloads/teoreticheskie-materiali/bionika/doc_download/105-vosproizvedenie-reaktsij-estestvennykh-nejronov
N03|Бахшиев А. В. Применение эффектов временной суммации сигналов в нейросетевых системах управления движением. Нейроинформатика, её приложения и анализ данных. XX Всероссийский семинар, Красноярск, 2012, с. 27–31|PulseNeuronMembraneCapacityTest|Авторский текст 2012-Bakhshiev_CRDI_RTC_Spb.doc и маски библиотеки|Издательская версия отдельно не удостоверена|https://github.com/aicommunity/NeuroMatlab/tree/38938b6858dd26b4492f1f8e1c2b08bcbcd611a0
2015|Бахшиев А. В., Гунделах Ф. В. Mathematical Model of the Impulses Transformation Processes in Natural Neurons for Biologically Inspired Control Systems Development. CEUR Workshop Proceedings, 1452|N01, N02, N05, NP01|Уравнения и рис. 5–10|Сходство механизмов. Однозначной привязки настроек каждого рисунка к MDL нет|https://ceur-ws.org/Vol-1452/paper1.pdf
2022|Бахшиев А. В., Демчева А. А. Сегментная спайковая модель нейрона CSNM. Известия вузов. Прикладная нелинейная динамика, 2022|N08, N2021, Neuroinfo21Msk|Статья, таблица и рис. 5–8, параметры SLX|Оцифровка графиков приближённая|https://andjournal.sgu.ru/ru/node/6012
2024|Аппаратная реализация сегментной спайковой модели нейрона CSNM на операционных усилителях. ИМТ, 2(34), 41–49, DOI 10.25729/ESI.2024.34.2.004|Аппаратная схема|Сравнение временных характеристик|Не приравнивать аппаратную схему к новому программному методу интегрирования|https://imt-journal.ru/archive/public/article?id=368
2025|Дополнительная проверка каталога Neuroinfo25Msk|Experiment_for_article.slx|Совпадение SHA-256 с вариантом 2021|Не доказывает отсутствия других работ|https://github.com/aicommunity/NeuroMatlab/tree/38938b6858dd26b4492f1f8e1c2b08bcbcd611a0
""")
readtable('Equations/Equation-Mapping','mechanism paper matlab native independent status qualification',"""
Секреция и распад|2015 (2), 2022|SecretionTC, DecompositionTC|NPulseSynapse::ACalculate2|dρ/dt=(x/A−ρ)/τ, τ по x>0|5|Эйлер против RK4 в исходном опыте
Торможение|2015 (2), таблица 2022|ksi=1, UseKsi=off в SLX|PresynapticInhibitionConductance|g=max(0,4ξρ(1−ξρ))/Rs либо ρ/Rs|4|Настройка переключает форму. Сверять также ветвление при насыщении
Сегмент|2022 (6)|ACm, ECm, ARm, ERm|NPulseChannel, NPulseChannelGrid|τ=C/(1/R+G), du/dt=(uвх−kY−(1+GR)u)/τ|3|При Rпок=R и одинаковых начальных данных
Суммирование|2022|1/NM, NM=1|NPulseLTZoneCommon::ACalculate|Σ(u⁺+u⁻)/Ns или сумма|2|Для Ns=1 совпадают. Проверять действительное число входов
Генератор|2015, с. 9 PDF|IT, T, FB|NPLTZone без стабилизации|Tg dz/dt=U−z, начальное z=0, гистерезис|6|Пороги исторических схем различны
Генератор|2022|T и switchOff|NPulseLTZoneThresholdBio|Включение U≥Ton, выключение U≤Toff|4|Штатное выключение строгое <. Событие внутри шага в эталоне
Обратная связь|2015, 2022|FB и сопротивления ARFm, ERFm|NPulseMembrane::ACalculate2|Вычитание kY из входа двух механизмов тела|5|Последовательная обработка вносит задержку. Grid читает прошлый выход зоны
Интегратор с утечкой|2022, рис. 5|tau_m, Cm, E_L, V_reset, V_th|NPulseChannelIaF, NPulseChannelIaFGrid|dV/dt=(EL−V)/τ+(I0−EсG)/C|4|Особые правила начального состояния и сброса. Grid применяет сброс в такте пересечения
Ранний вариант|N01|Small NewNeuron v0.1, LTZone v0.1|NPNeuron, NSPNeuron|ModelVariant=1 исследует только фильтр|6|Размерности ранних коэффициентов не восстановлены однозначно
Возбудимость|N02|Simple Cell, Size3 Cell|NSPNeuronGenPreinh, NPNeuron|Ns, Nd, ξ, инерция|6|Возможны дополнительные каналы
Временная суммация|N03|Simple Cell MembraneCap|NPulseChannel.Capacity|C=10⁻⁹ либо 10⁻⁸ Ф в опыте|2|В масках встречается 10⁻⁷ Ф. Изменять отдельно
Кабельное распространение|контроль|Другой класс моделей|NPulseNeuronCable, NPulseNeuronCableMulti|Нет кабельного уравнения|4|Сегмент и кабель не эквивалентны
""")
readtable('Compatibility','publication model component status adjustment conclusion',"""
N01|v0.1|NPNeuron, NSPNeuron|6|Восстановить масштаб ARm, ACm, T по ранней библиотеке|Кандидаты по строению. Контрольные опыты не идентифицируют историческую калибровку
N02|Simple Cell, Size3 Cell|NPNeuron, NSPNeuronGenPreinh|6|Проверить IT=0.005, порог 0.001, FB и ξ по конкретной маске|Пространственная суммация доступна. Нет проверки всех типов разрядов
N03|Simple Cell MembraneCap|NPulseChannel|2|Менять C по сегментам при фиксированном R|Десятикратное изменение в тексте и стократное в части масок проверять раздельно
2015|Фильтр и реле|NPLTZone, NArticleNeuron2015|6|UseSpikeStabilizer=0, UseLTZIntegtation=1, TimeConstant=0.005, индивидуальные пороги|Подтверждена форма фильтра. Параметры рис. 6–10 частично реконструированы
N02|MultiSizeCells|NSPNeuronBio + NPLTZone, NArticleNeuron|6|Nd=3, L=1/2/3/4/6, FB=1.7/1.2/1/0.9/0.7, T=0.001, IT=0.005|Числа импульсов двух вариантов C++ совпали на 32 кГц. Для рис. 7б превышение на один при каждом L. Схема исследована статически
N03|Simple Cell MembraneCap и MembraneCap[2]|NSPNeuronBio + NPulseChannel, NArticleNeuron|6|Nd=1, Cт=1e-7, Cд=1e-9 либо 1e-7, порог 1e-5, период 0.3 с|Видна суммация при большой ёмкости дендрита. Предположение о неподключённом Fcn требует запуска Simulink
2015|Уравнение (2), синапс|NPulseSynapse, NArticleNeuron|5|UsePresynapticInhibition=1, UseClippedInhibition=1 в штатном синапсе|Одинаковая парабола с отсечением. В проверенных режимах разный шаг по медиатору и порядок передачи состояния
2015|N05. Цепь возвратного торможения|Две пары NSPNeuronBio и NArticleNeuron|6|Мотонейрон 3+3, клетка Реншоу 1+0. Адреса 1 и −1. Вход ξ=0.2, возврат ξ=2 либо 1|В MDL обе пары получают 20 Гц. При 50 Гц и ξ=1 на 32 кГц совпали числа событий, различается частота
2022|IaF|NPulseNeuronIaF|4|τ=0.01, C=2.5e−10, I/G=0.07, Rс=2e7|Строгий нижний порог не отпускает реле при равенстве с VReset
2022|CSNM|NSPNeuronBio|5|Rс=2e7, C=1e−9, R=Rfb=1e7, FB=2, вход на первый сегмент, без усреднения синапсов|Ближайшая исследованная основа. Штатный Эйлер последовательно обновляет звенья
2022|CSNM|NSPNeuronBio2|2|Кроме Rс заменить C, R, Rfb, FB и пороги|При заводских параметрах другая калибровка
2022|CSNM|NArticleNeuron|5|Mode 0–3, согласовать UseKsi, NM и состояние старта|Предыдущая сверка с графиками и независимым расчётом. Нужен прямой запуск Simulink
2022|CSNM на общей сетке|NSPNeuronBio + NPulseChannelGrid|3|Одновременный Эйлер, исходные вклады, IntegrationMethod=1 и LocateEvents=0|В проверенных цепочках эквивалентная запись с точностью до округления. Прямой расчёт Simulink ещё не выполнен
2022|IaF на общей сетке|NPulseNeuronIaF + NPulseChannelIaFGrid + NPulseLTZoneIaFGrid|1|Начинать с VReset, ток предыдущего шага, мгновенный сброс|Совпадение с дискретным эталоном в условиях рис. 5. Проверены два разряда
2022|Контроль|NIntegrateAndFireNeuron, NNewSynSPNeuron, NNewSynLPNeuron|6|Исследованы регистрация и состав|Численная эквивалентность не установлена
2022|Контроль|NPulseNeuronCable, NPulseNeuronCableMulti|4|Проверять отдельно геометрию кабеля|Нельзя подменять Nd длиной произвольного кабеля
""")

maps="""Ns|1|1|NM (делитель)|NumSomaMembraneParts|структура опыта
Nd|0|1|связи|NumDendriteMembranePartsVec|структура опыта
Nsyn|1|1|активные связи|NumExcitatorySynapses|структура опыта
Mode|0|код|состояние реле|порог и вид канала|режим опыта
ModelVariant|0|код|начальное состояние фильтра|выбор зоны|историческая гипотеза
Gain|1|1|Gain|1/Rs относительно номинала|0.3 только для рис. 5 CSNM
UseAveragePotential|1|флаг|1/NM|UseAveragePotential|настройка серии
SecretionTC|0.001|s|SecretionTC|SecretionTC|таблица и маска
DissociationTC|0.005|s|DecompositionTC|DissociationTC|таблица и маска
SynapseResistance|2e7|Ω|Rs|Resistance синапса|таблица и маска
SynapseEMF|-0.07|V|U0|−SynapticInputCoeff|только IaF
SynapseWeight|1|1|Weight|множитель 1/Rs|маска
UsePresynapticInhibition|0|флаг|UseKsi|UsePresynapticInhibition|SLX
InhibitionCoeff|1|1|ksi|InhibitionCoeff|таблица и маска
PulseAmplitude|1|1|A|PulseAmplitude|маска
MembraneResistance|1e7|Ω|ARm, ERm|Resistance, RestingResistance|таблица и маска
FeedbackResistance|1e7|Ω|ARFm, ERFm|FBResistance|таблица и маска
MembraneCapacity|1e-9|F|ACm, ECm|Capacity|таблица и маска
PositiveRestPotential|0.93|1|1+U0|PosGenerator.Amplitude|разложение −0.07
NegativeRestPotential|-1|1|sign|NegGenerator.Amplitude|разложение −0.07
InitialPotential|-0.07|1|InitialCondition|InitialContribution|гипотеза при явной настройке
UseInitialPotential|0|флаг|InitialCondition|сброс|управление опытом
ThresholdOn|-0.055|1|T|Threshold|SLX активный генератор
ThresholdOff|-0.1|1|switchOff|ThresholdOff|SLX
GeneratorTimeConstant|0.005|s|IT|TimeConstant|вариант с инерцией
UseGeneratorInertia|0|флаг|тип генератора|UseLTZIntegtation|гипотеза для прежнего опыта
FeedbackCoefficient|2|1|FB|FeedbackGain|SLX
OutputAmplitude|1|1|выход реле|PulseAmplitude|контрольное условие
EnableSpikeGeneration|1|флаг|T=10 при блокировке|Threshold=2 в подпороговом опыте|Mode 1 принудительно блокирует реле
IaFTauM|0.01|s|tau_m|TauM|таблица и маска
IaFCm|250e-12|F|Cm|Cm|таблица и маска
IaFRestPotential|-0.07|V|E_L|EL|таблица и маска
IaFResetPotential|-0.1|V|V_reset|VReset|маска
IaFThreshold|-0.055|V|V_th|Threshold, SpikeThreshold|маска
IaFRestCurrent|0|A|смещение|нулевой вход|контрольное условие
IntegrationMethod|0|код|Solver|Эйлер|управление опытом
LocateEvents|1|флаг|переходы через ноль|проверка в конце такта|управление опытом
Substeps|1|1|FixedStep|один шаг среды|управление опытом
MaskInhibitionCoefficients|[]|1|ksi (LinkData)|InhibitionCoeff каждого синапса|N05. Положительные значения по отдельным входам
DendriteCapacity|0|F|ACm, ECm дендрита|Capacity дендритного участка|N03. Нулевое значение наследует MembraneCapacity
SynapseSites|[]|индексы|топология|связи с сегментами|индексы от 1, минус для торможения"""
readtable('Parameters/Parameter-Mapping','reference default unit matlab pulse source',maps)
folder=Path('Libraries/Nmsdk-PulseLib/Core')
names=set(re.findall(r'\bptPubParameter> (\w+)',(folder/'NArticleNeuron.h').read_text(encoding='utf8')))
assert names==set(x.split('|')[0] for x in maps.splitlines())
catalog=rows('Parameters/Parameter-Lifecycle.csv')
trees=defaultdict(dict)
for r in catalog:
    if r['stage']=='Build' and r['property']=='children':
        n,_,path=r['component'].partition('.')
        trees[n][path]=r['class'].removeprefix('class NMSDK::')
variants=[]
source=(folder/'NPulseLibrary.cpp').read_text(encoding='utf8',errors='replace')
for k in sorted(set(re.findall(r'UploadClass\("([^"]+)',source))|set(trees)):
    if 'Neuron' not in k and k not in trees and 'Grid' not in k:continue
    nodes=trees.get(k,{})
    def count(pattern):return sum(bool(re.fullmatch(pattern,s.split('.')[-1])) for s in nodes) if nodes else None
    variants.append([k,nodes.get('',''),count('Soma[0-9]+'),count('Dendrite[0-9]+_[0-9]+'),count('ExcSynapse[0-9]+'),
                     count('InhSynapse[0-9]+'),nodes.get('LTZone',''),nodes.get('Soma1.ExcChannel',''),nodes.get('Soma1.ExcSynapse1',''),
                     'Build' if nodes else 'registration only',' '.join(k for k in nodes if k and '.' not in k)])
table('Native-PulseLib/Model-Variants','registration class named_soma dendrite_parts exc_synapses inh_synapses generator exc_channel exc_synapse evidence children',variants)
table('Native-PulseLib/Component-Tree','registration path runtime_class',[(n,k,v) for n,items in trees.items() for k,v in items.items()])
history=rows('../Branch-History/File-History.csv')
table('Model-History/Changes','date commit branch path subject relation',[(r['time'],r['sha'],r['witness_ref'],r['path'],r['subject'],r['relative_to_base']) for r in history if r['repository']=='Nmsdk-PulseLib'])
specification=json.loads(spec.read_text())
baseline={r['reference']:json.loads(r['default']) for r in rows('Parameters/Parameter-Mapping.csv')}
for k in ['UseAveragePotential','UsePresynapticInhibition','UseGeneratorInertia','EnableSpikeGeneration','UseInitialPotential','LocateEvents']:
    baseline[k]=bool(baseline[k])
specification['reference_defaults']=baseline
specification['source_index']='Parameters/Parameter-Mapping.csv'
specification['criteria']={'repeat':'bitwise series','spike_count':'exact','peak_au':.0005,'delay_ms':.25,'frequency_pct':1}
spec.write_text(json.dumps(specification,indent=2),encoding='utf8')
print(len(names),len(variants),len(trees))
