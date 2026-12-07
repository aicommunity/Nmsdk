from pathlib import Path
import csv,html,json,sys
sys.dont_write_bytecode=True
root=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import _checked_heading
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-frequency-boundary-et20');restored=restore_native_bundle(out/'packed/bundle.json',out/'restored');assert restored['archive_members_verified']==292;(out/'restoration.json').write_text(json.dumps(restored,indent=2)+'\n');native=out/'restored/attempts/frequency-boundary-actual8-et10/validation/native';figures=out/'temporal-figures';figures.mkdir();records=[];sections=[]
for p in sorted(native.glob('*_result.json')):
 result=json.loads(p.read_bytes());name=p.name.removesuffix('_result.json');comparison=native/(name+'_comparison.csv')
 with comparison.open(newline='')as stream:rows=[{k:float(v)for k,v in row.items()}for row in csv.DictReader(stream)]
 keys=[v['signal']for v in result['signals']if v['signal'].startswith('$.Soma')and v['signal'].endswith('.SumPotential')];lt=[v['signal']for v in result['signals']if v['signal'].endswith('LTZone.Potential')];assert keys and len(lt)==1;keys+=lt
 fig,axes=plt.subplots(len(keys),1,figsize=(12,3.1*len(keys)),squeeze=False,sharex=True);title=('Branch'if result['branch']else'Classic')+': '+str(result['previous_frequency_hz'])+' → '+str(result['target_frequency_hz'])+' Гц';profile='С отдельной LT-мембраной'if result['lt_membrane']else'Прямое подключение LT-зоны';_checked_heading(fig,[title,profile+'; физический Reset после прогрева'],3.1*len(keys));times=[r['time_s']*1000 for r in rows];events=[tick*1000/result['target_frequency_hz']for tick in result['actual_stimulus_onset_ticks']]
 for ax,key in zip(axes[:,0],keys):
  ax.plot(times,[r['warm:'+key]for r in rows],color='#1a60a0',lw=2,label='После смены частоты и Reset');ax.plot(times,[r['fresh:'+key]for r in rows],color='#c56a13',lw=1.2,ls='--',label='Свежая модель на конечной частоте')
  for i,t in enumerate(events):ax.axvline(t,color='#508635',alpha=.65,lw=.7,label='Фактический вход'if i==0 else None)
  ax.set_ylabel('Потенциал, усл. ед.');ax.set_title('Потенциал входа LT-зоны'if key.endswith('LTZone.Potential')else'Сома '+key.split('.')[1].replace('Soma',''));ax.grid(alpha=.2);ax.yaxis.set_major_formatter(FuncFormatter(lambda x,pos:format(x,'.4g').replace('.',',')));ax.set_xlim(0,200)
 axes[0,0].legend(loc='upper left',fontsize=9);axes[-1,0].set_xlabel('Время после физического Reset, мс');fig.tight_layout(rect=(0,0,1,.90 if len(keys)==2 else .92));files=[]
 for ext in ['png','svg']:
  path=figures/(name+'.'+ext);fig.savefig(path,dpi=150);files.append(file_record(path))
 plt.close(fig);record=dict(case=name,source_result=file_record(p),source_csv=file_record(comparison),files=files,source_values_not_rescaled=True,new_native_calculation=False);records.append(record);number=len(records);description='На рисунке '+str(number)+' сопоставлены записанные потенциалы сомы и входа LT-зоны после перехода '+str(result['previous_frequency_hz'])+' → '+str(result['target_frequency_hz'])+' Гц со свежим графом на конечной частоте. Синяя сплошная и оранжевая пунктирная кривые совпадают; зелёные линии отмечают девять фактических входных фронтов повторяемой пачки M=2. Показано полное окно 200 мс после штатного физического сброса. Частота расчёта одинакова для всех узлов каждого графа.';caption='Рисунок '+str(number)+' — '+title+'; '+('с LT-мембраной'if result['lt_membrane']else'без LT-мембраны');sections.append('<section><p>'+html.escape(description)+'</p><figure><img src="'+name+'.png"><figcaption>'+html.escape(caption)+'</figcaption></figure></section>')
assert len(records)==8;(figures/'manifest.json').write_text(json.dumps(dict(kind='timelearner_frequency_boundary_temporal_figures',schema_version=1,figures=records,whole_native_response_not_recomputed=True),indent=2)+'\n');(figures/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Смена частоты: реальные реакции</title><style>body{max-width:1100px;margin:24px auto;font:17px/1.5 system-ui;padding:0 16px}img{width:100%;height:auto}figure{margin:16px 0}section{border-top:1px solid #ccc;padding:20px 0}figcaption{font-size:.9em}</style><h1>Смена частоты физической модели</h1>'+''.join(sections),encoding='utf8');print(json.dumps(dict(figures=8,PNG=8,output=str(figures),visual_review_pending=True)))
