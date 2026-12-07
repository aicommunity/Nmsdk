from pathlib import Path
import json,hashlib
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7'
def save(p,value):
    raw=p.read_bytes();nl='\r\n' if b'\r\n' in raw else '\n'
    p.write_bytes((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').replace('\n',nl).encode('utf8'))
p=V/'BoundedLearning.ru.md';raw=p.read_bytes();s=raw.decode('utf8').replace('\r\n','\n')
old='''Особый случай образуют соседние числа n и n+1, между которыми'''
new='''Локальное измеренное предложение допускается при наличии не менее
двух различных чисел синапсов, допустимом времени отклика и монотонных
амплитудных ошибках. Среди повторов при одном n используется ошибка
с наибольшим модулем; разброс должен укладываться в амплитудный допуск.
Для двух подходящих измеренных точек сначала определяется доля:

:::equation synapse_fraction

Если ошибки противоположны по знаку, α ограничивается значениями
от 1/4 до 3/4. Это линейная координата числа синапсов; при настройке
сопротивлений аналогичная доля применяется в логарифмической координате.
При ошибках одного знака возможен односторонний прогноз по точке
с ближайшей к нулю ошибкой и её соседу. Нулевой либо недостаточно
различимый знаменатель не даёт нового предложения.

:::equation synapse_candidate

Здесь round означает округление до ближайшего целого после ограничения
вещественного предложения допустимым интервалом. Для ошибок разных
знаков этот интервал расположен строго между проверенными nₐ и nᵦ;
для одностороннего прогноза используются объявленные общие границы.
Уже проверенное целое значение не предлагается заново. При нескольких
измеренных промежутках выбираются ближайшая к цели ошибка, меньшая
ширина, затем меньшее левое n. Масштабирование обеих ошибок их общим
максимальным модулем защищает вычисление доли от переполнения,
не меняя её математического значения {source:1}.

Особый случай образуют соседние числа n и n+1, между которыми'''
assert s.count(old)==1;s=s.replace(old,new);p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
p=V/'equations.json';e=json.loads(p.read_bytes());out={}
for k,v in e['equations'].items():
    if k=='resistance_coordinates':
        out['synapse_fraction']=['α = −', ['fraction',['sub','e','a'],['row',['sub','e','b'],' − ',['sub','e','a']]]]
        out['synapse_candidate']=[['sub','n','пред'],' = round',['delimited','(',')',['sub','n','a'],' + α',['delimited','(',')',['sub','n','b'],' − ',['sub','n','a']]]]
    out[k]=v
e['equations']=out;save(p,e)
for t in ['Classic','Branch']:
    p=V/f'recipe-{t}.json';d=json.loads(p.read_bytes())
    for r in [d['formulas'],*[c['file']for c in d['chapters']]]:
        b=(R/r['path']).read_bytes().replace(b'\r\n',b'\n');r.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    save(p,d)
print('Completed Ns measured proposal description from production source; 15 numbered equations per report.')
