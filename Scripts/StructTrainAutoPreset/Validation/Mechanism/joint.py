"""Materialize the joint D,S recommendation; verify on untouched III executables."""
from analyze import root,keys,unit,rows,graphs,prior,work,metrics,shape,dst,table
from metrics import identical
from run_matrix import run,dest,ThreadPoolExecutor,sha,build
from pathlib import Path
import xml.etree.ElementTree as ET
import sys,shutil,json
def project(key):
    source=root/f'{key}-C-DS'
    rec=rows(source/'recommend.csv')
    d=[int(x[7]) for x in rec]
    n=[int(x[9]) for x in rec]
    assert len(d)==5 and min(n)>=1 and d[-1]==n[-1]==1
    dst=dest/key/'DS'
    dst.mkdir(exist_ok=True)
    for name in ['Interface.xml','project.ini']:shutil.copyfile(dest/key/'A'/name,dst/name)
    for name in ['Model_00.xml','Parameters_00.xml']:
        t=ET.parse(dest/key/'A'/name)
        par=t.find('.//Subject/Parameters')
        for field,v in [('DendriteLength',d),('NumSynapse',n),('InitialSomaPotential',[unit]*4+[0])]:
            par.find(field).text=' '.join(map(str,v))
        t.write(dst/name,encoding='utf-8')
    expected=metrics(source,unit)
    a=prior[key,'A']
    assert expected['initial']==dict(D=d,S=n)
    text=f"""# Iris {key if key!='mean' else 'среднее № 51 и № 61'}. Совместная инициализация длины и числа синапсов

Сравните с соседним проектом A на том же входе. В DS заранее записаны выходы AutoPreset и Normalization до отбраковки по допуску на амплитуду. Используются только целые длины D = {d} и числа синапсов S = {n}. Сопротивления и ёмкости сегментов базовые, первый синапс 86 МОм, каждый следующий 1 ГОм. Эталон {unit} измерен на отдельной единичной структуре до обучения. UseAutoPreset выключен, чтобы встроенный полный расчёт не заменил эту структуру.

Откройте свежую копию проекта и проверьте DendriteLength, NumSynapse и InitialSomaPotential перед запуском. Обучение идёт при пороге 100 с шагом 0,5 мс и частотой 1,5 Гц. Дождитесь выключения IsNeedToTrain, затем проверьте импульс при пороге 0,0115. Время остановки измеряется по внутренним часам, предел наблюдения 100 с.

## Контрольные значения

В A получено {a['iterations']} итераций за {a['train_s']:.3f} с. В DS ожидается {expected['iterations']} итераций за {expected['train_s']:.3f} с. Итоговые D = {expected['final']['D']}, S = {expected['final']['S']}. На отдельном предъявлении без пороговой обратной связи максимум рассогласования {expected['max_ms']:.1f} мс, ошибка амплитуды относительно общего эталона {expected['unit']['relmax']*100:.2f}%. При рабочем пороге число импульсов за контрольное окно — {len(expected['working']['spikes'])}.
"""
    (dst/'README.md').write_text(text,'utf8')
    return dst,expected
def process(k):
    src,r=project(k)
    for rep in [2,3]:
        result=run('Joint',k,'A',rep,source=src)
        p=work/'Joint'/f'{k}-A-{rep}'
        for f in ['graph.csv','iterations.csv','wave.csv','channels.csv']:
            assert (p/f).read_bytes()==(root/f'{k}-C-DS'/f).read_bytes(),(k,f)
    saved=run('Joint',k,'A',1,True,round(r['train_s']+.668,5),source=src)
    assert saved['need']=='0' and identical(saved['graph'],graphs(root/f'{k}-C-DS')[1])
if __name__=='__main__':
    runtime=work/'Joint/runtime'
    if not runtime.exists():shutil.copytree(work/'III/runtime',runtime)
    with ThreadPoolExecutor(4) as pool:list(pool.map(process,['22'] if sys.argv[1]=='pilot' else keys))
