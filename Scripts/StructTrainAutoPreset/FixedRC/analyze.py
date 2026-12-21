from study import *
import hashlib
def restore():
 with zipfile.ZipFile(prior/'observations.zip') as z:
  index=json.loads(z.read('index.json'))
  for k in keys:
   for m,source in [('A','A'),('1','C')]:
    p=root/f'{k}-{m}-1'
    p.mkdir(exist_ok=True)
    for name in ['result.json','graph.csv','iterations.csv','wave.csv']:
     f=f'SynEqual/{k}-{source}-1/{name}'
     b=z.read(index['duplicates'].get(f,f))
     assert hashlib.sha256(b).hexdigest()==index['sha256'][f]
     (p/name).write_bytes(b)
def analyze(k,m,rep):
 p=root/f'{k}-{m}-{rep}'
 g=graphs(p)
 X=trace(p)
 j=json.loads((p/'result.json').read_text())
 assert g[1]==g[2] and shape(g[1])=={f:X[-1][f] for f in ['D','S']}
 assert shape(g[0])=={f:X[0][f] for f in ['D','S']}
 for state in g.values():
  for x in state:
   assert x[5:7]==[1e7,1e-9] and all(v==86e6 for v in x[9::2]) and all(v==1 for v in x[10::2])
 if m in '2345':
  src=projects/k/m
  assert all(sha(src/f)==v for f,v in j['inputs'].items())
  assert shape(g[0])==propose(T,k,m)
  if rep==1:
   j2=json.loads((root/f'{k}-{m}-1-stock/result.json').read_text())
   assert identical(j2['graph'],g[1]) and j2['need']=='0'
  else:
   for f in ('wave.csv','iterations.csv','graph.csv'):
    assert sha(p/f)==sha(root/f'{k}-{m}-1'/f)
 # Count only terminal out-and-back moves on an individual coordinate.
 useful=set();last=0;returns=0;worse=0;net=0
 for field in ('D','S'):
  for i in range(5):
   series=[x[field][i] for x in X]
   net=max(net,abs(series[0]-series[-1]))
   changes=[j for j in range(1,len(X)) if series[j]!=series[j-1]]
   assert all(abs(series[j]-series[j-1])==1 for j in changes)
   if len(changes)>=2 and changes[-1]==changes[-2]+1 and series[changes[-1]-2]==series[-1]:
    def err(z):
     return abs(z['amp'][i]-z['target'][i]) if field=='S' else abs(z['peakTimes'][i]-z['peakTimes'][-1])
    q=changes[-1]
    if err(X[q-1])+1e-12>=err(X[q-2]):
     worse+=1
     changes=changes[:-2]
    returns+=1
   useful.update(changes)
   last=max(last,max(changes,default=0))
 assert len(useful)==last
 hit=next(i for i,x in enumerate(X) if all(x[f]==X[-1][f] for f in ('D','S')))
 w=peaks(p)
 return dict(key=k,mode=m,rep=rep,D0=X[0]['D'],S0=X[0]['S'],D=X[-1]['D'],S=X[-1]['S'],
  total=len(X),model_s=float(j['events'][1].split(',')[1]),effective=last,tail=len(X)-last,first_graph=hit+1,
  lower=net,returns=returns,no_better=worse,
  max_ms=round(1000*max(abs(t-w[1]['t'][-1]) for t in w[1]['t'][:4]),5),
  error_pct=100*max(abs(u/unit-1) for u in w[1]['a'][:4]),spikes=len(w[2]['spikes']))
def describe(a):
 k,m=a['key'],a['mode']
 title={'2':'Длина +1, исходное число синапсов','3':'Исходная длина, расчёт числа синапсов при фиксированных R и C','4':'Длина +1 и расчёт числа синапсов при фиксированных R и C','5':'Длина и число синапсов по дискретной модели'}[m]
 text=f"""# Iris {k}. Опыт {m}. {title}

Цель — определить влияние начальной структуры на время одновременной синхронизации и нормализации. Сравните с Equal/C и Equal/A в SynapseComparison для того же паттерна. Для mean используется среднее № 51 и 61. Поправка длины касается только информационных входов.

Стартовые длины D = {a['D0']}, числа синапсов S = {a['S0']}. Начальные параметры заданы в проекте, встроенный пересчёт выключен. Все возбуждающие синапсы 86 МОм, вес 1. Мембрана 10 МОм и 1 нФ. Калибровочный вход пятый.

Запустите свежую копию при шаге 0,5 мс, частоте 1,5 Гц и пороге обучения 100. Дождитесь сброса IsNeedToTrain. Ожидается {a['total']} предъявлений за {a['model_s']:.3f} модельной секунды. Число шагов изменения структуры без конечных неудачных проб и подтверждения равно {a['effective']}.

Проверьте D = {a['D']}, S = {a['S']}. На отдельном предъявлении без коррекций при пороге 100 максимальный сдвиг относительно пятой сомы {a['max_ms']:.1f} мс, максимальная ошибка амплитуды относительно U = 0,01578144 равна {a['error_pct']:.2f}%. При рабочем пороге 0,0115 ожидаемое число импульсов за 0,6665 с равно {a['spikes']}.
"""
 (projects/k/m/'README.md').write_text(text,encoding='utf8')
if __name__=='__main__':
 T=predict()
 restore()
 data=[]
 for m in 'A12345':
  for k in keys:
   for i in ([1] if m in 'A1' else [1,2,3]):
    a=analyze(k,m,i)
    data.append(a)
    if i==1 and m in '2345':describe(a)
 save('runs.csv',data)
 first=[a for a in data if a['rep']==1]
 save('pairs.csv',first)
 for m in 'A12345':
  group=[a for a in first if a['mode']==m]
  print(m,[(f,sum(v),statistics.median(v)) for f in ['total','effective','lower','first_graph','max_ms','error_pct','spikes'] if (v:=[x[f] for x in group])])
 with zipfile.ZipFile(report/'traces.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in root.glob('*-*/result.json'):
   if p.parent.name.split('-')[1] in 'A1':continue
   for f in p.parent.iterdir():
    if f.suffix in ['.csv','.json']:z.write(f,f.relative_to(root))
