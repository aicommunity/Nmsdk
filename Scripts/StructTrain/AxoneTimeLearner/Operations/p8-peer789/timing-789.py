"""Read the pinned first/last Train event lists and managed corrections from 770."""
from pathlib import Path
import csv, hashlib, json, os, subprocess, sys, traceback, zlib
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer789-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_timing789' and P['node']=='AQUA3060' and all(P[k] is False for k in
       ('Native_allowed','models_allowed','threshold_change_allowed','new_claims_allowed','new_tickets_allowed')),'role')
ctx=s.PeerControl(789,Path(__file__),P,source_files=4)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE=D/'Reviews/p8-bounded770-five-span-synthesis-01'
OUT=D/'Reviews/p8-timing789-01'


def extract(case,pins,used):
    span=case['span_ms'];good=span!=50
    root=D/'NativeChecks'/case['attempt_id']/'native-gate/native/P8ScientificTrainCal'
    def read(path):
        s.need(path.stat().st_size<=16*s.MIB and s.record(path)==pins[str(path)],'770_pin_'+path.name)
        used[str(path)]=pins[str(path)]
        return path.read_bytes()
    study=json.loads(read(root/'study.json'))
    def saved(name):
        [rec]=[v for v in study['artifacts'] if v['path']==name+'.json.zlib']
        data=read(root/rec['path']);size=rec['raw_bytes']
        s.need(rec['encoding']=='qt-qcompress-zlib-v1' and 0<size<=16*s.MIB and int.from_bytes(data[:4],'big')==size
               and hashlib.sha256(data).hexdigest()==rec['stored_sha256'],'stored')
        dec=zlib.decompressobj();raw=dec.decompress(data[4:],size+1)
        s.need(dec.eof and not dec.unused_data and not dec.unconsumed_tail and len(raw)==size and
               hashlib.sha256(raw).hexdigest()==rec['raw_sha256'],'raw')
        return json.loads(raw)
    train=saved('training-report')['receivers'][0]['training_at_closed_session']
    edits=[e for e in train['journal'] if e['kind']=='candidate_measurement']
    s.need(train['state']==('Exact' if good else 'InvalidObservation') and
           [e['input_index'] for e in edits]==([0,1,2] if good else []) and
           case['training_windows']==(14 if good else 1),'method')
    source=case['source_targets'][0]['expected_source_ticks']
    def raster(n):
        trial=saved('train'+str(n))
        s.need([e['onset_tick'] for e in trial['source_events']]==source and trial['packet_preserved']==good,'source_and_packet')
        events=trial['terminal_events'];counts=case['terminal_packet_counts'][n]
        s.need(counts==([4]*4 if good else [5]*4) and len(events)==(4 if good else 1) and
               all(len(path)==counts[i] for i,path in enumerate(events)),'native_prefix')
        return [[e['onset_tick'] for e in path] for path in events]
    before=raster(0);after=raster(13) if good else None
    result=dict(span_ms=span,attempt=case['attempt_id'],original_execution_complete=case['original_execution_complete'],
                runtime=case['runtime_fingerprint'],source=source,first=before,last=after,
                first_counts_dense=case['terminal_packet_counts'][0],state=train['state'],paths=[])
    for i,delay in enumerate(case['delays']):
        item=dict(path=i+1,initial=delay['initial_tick'],final=delay['final_tick'],change=delay['change_ticks'],
                  source_gap=source[-1]-source[i],difference=None,candidate_low_s=None,candidate_high_s=None,
                  residual_low_s=None,residual_high_s=None,first_anchor_gap=None,last_anchor_gap=None)
        s.need(item['initial']==40 and item['final']-40==item['change'],'integer_delay')
        if good:
            res=case['final_residuals'][i]
            s.need(res['input_id']==delay['path'] and res['timing_low']==res['timing_high']==0,'certificate')
            item.update(residual_low_s=res['timing_low'],residual_high_s=res['timing_high'],
                        difference=item['change']-item['source_gap'],first_anchor_gap=before[3][3]-before[i][i],
                        last_anchor_gap=after[3][3]-after[i][i])
            if i<3:
                e=edits[i]
                s.need(e['parameter_changed'] and e['delay_ticks']==item['final'],'journal_delay')
                item.update(candidate_low_s=e['timing_residual_low'],candidate_high_s=e['timing_residual_high'])
            else:s.need(item['change']==0,'fixed_anchor')
        else:s.need(item['change']==0 and case['final_residuals'] is None,'no_fit')
        result['paths'].append(item)
    return result


def worker():
    value=dict(complete=False,models_executed=False,threshold_changed=False,primary_traces_reread=False)
    try:
        own,_=ctx.declaration()
        manifest=BASE/'manifest.json'
        s.need(s.record(manifest)==P['manifest770'],'manifest')
        files=s.read(manifest)['files']
        def check():
            s.need(s.record(manifest)==P['manifest770'] and all(s.record(BASE/n)==files[n] for n in ('Results.json','source-manifest.json','Tables/delays-and-residuals.csv')),'sources')
        check()
        pins=s.read(BASE/'source-manifest.json')['selected_server_files'];used={}
        rows=[extract(c,pins,used) for c in s.read(BASE/'Results.json')['managed']]
        s.need([r['span_ms'] for r in rows]==[25,50,100,200,480] and len(used)==19,'all_durations')
        flat=[dict(span_ms=r['span_ms'],**p) for r in rows for p in r['paths']]
        with (BASE/'Tables/delays-and-residuals.csv').open(encoding='utf-8-sig') as f:
            for a,b in zip(flat,csv.DictReader(f),strict=True):
                s.need((a['span_ms'],'axon_p'+str(a['path']),a['initial'],a['final'],a['change'])==
                       (int(b['span_ms']),b['path'],int(b['initial_tick']),int(b['final_tick']),int(b['change_ticks'])),'csv_match')
        OUT.mkdir();(OUT/'Tables').mkdir();(OUT/'Figures').mkdir()
        s.save(OUT/'Results.json',dict(rows=rows,source_files=used,source_manifest=P['manifest770'],producer_root=own['root_commit'],
                                       producer_bin=own['bin_commit'],frequency_hz=20000))
        with (OUT/'Tables/compensation.csv').open('x',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(flat[0]));writer.writeheader();writer.writerows(flat)
        done=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-B',str(ctx.entry),'--plot'],
             capture_output=True,timeout=140,creationflags=0x08000000)
        s.need(done.returncode==0,done.stderr[:1024].decode(errors='replace'))
        report(rows)
        check();s.need(all(s.record(Path(n))==rec for n,rec in used.items()),'unchanged')
        members={p.relative_to(OUT).as_posix():s.record(p) for p in OUT.rglob('*') if p.is_file()}
        s.need(len(members)==9 and sum(v['bytes'] for v in members.values())<8*s.MIB,'output')
        s.save(OUT/'manifest.json',dict(kind=P['kind'],destination=P['destination'],files=members,models_executed=False,threshold_changed=False))
        value.update(complete=True,manifest=s.ref(OUT/'manifest.json'),verified_files=len(used),journal_edits=12)
    except Exception:value['error']=traceback.format_exc()
    s.save(ctx.out/'verification.json',dict(value,finished=True))
    return 0 if value['complete'] else 1


def plot():
    os.environ['MPLCONFIGDIR']=str(ctx.out/'mpl789')
    import matplotlib
    s.need(matplotlib.__version__=='3.10.7','renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rows=s.read(OUT/'Results.json')['rows']
    def save(fig,name):
        fig.tight_layout()
        for ext in ('svg','pdf','png'):fig.savefig(OUT/'Figures'/(name+'.'+ext),dpi=160)
        plt.close(fig)
    r=rows[0]
    fig,axes=plt.subplots(2,1,figsize=(9,5.5),sharex=True)
    for ax,key,title in zip(axes,('first','last'),('Первое предъявление','Конечная проверка')):
        for i,events in enumerate([r['source']]+r[key]):
            for j,t in enumerate(events):
                ax.vlines(t/20,i-.32,i+.32,lw=2.2,color='#157269' if not i else '#b54820' if i==j+1 else '#44617c')
        ax.set(yticks=range(5),yticklabels=['Источник']+['Путь '+str(i) for i in range(1,5)],ylim=(4.6,-.6))
        ax.set_title(title,loc='left',fontsize=11,weight='bold')
        ax.grid(axis='x',alpha=.25);ax.spines[['top','right']].set_visible(False)
    axes[-1].set_xlabel('Время от начала окна, мс')
    save(fig,'train25')
    fig,axes=plt.subplots(1,5,figsize=(10,3.8))
    for ax,r in zip(axes,rows):
        ax.set_title(str(r['span_ms'])+' мс',fontweight='bold')
        if r['last'] is None:
            ax.axis('off');ax.text(.5,.52,'5 событий\nна каждом пути\n\nНет правок',ha='center',va='center',transform=ax.transAxes,color='#923519')
            continue
        for p in r['paths']:
            y=p['path']
            ax.hlines(y,p['initial']/20,p['final']/20,color='#607888',lw=2)
            ax.scatter(p['initial']/20,y,facecolors='white',edgecolors='#607888',s=48,zorder=3)
            ax.scatter(p['final']/20,y,color='#157269',s=16,zorder=4)
            ax.annotate(f"{p['final']/20:g}".replace('.',','),(p['final']/20,y),xytext=(0,8),textcoords='offset points',ha='center',fontsize=9)
        ax.set(xlim=(-.12*r['span_ms'],1.32*r['span_ms']),ylim=(4.55,.25),yticks=range(1,5))
        ax.set_yticklabels(['Путь '+str(i) for i in range(1,5)] if ax is axes[0] else [])
        ax.set_xticks([0,r['span_ms']/2,r['span_ms']]);ax.set_xticklabels([str(v).replace('.',',') for v in (0,r['span_ms']/2,r['span_ms'])])
        ax.grid(axis='x',alpha=.23);ax.spines[['top','right','left']].set_visible(False)
    fig.supxlabel('Регулируемая задержка, мс. Масштаб по горизонтали различается',fontsize=10)
    save(fig,'delays')


def report(rows):
    text="""# Время прихода импульсов при настройке задержек

Один генератор, четыре импульса, один получатель, частота 20 кГц. На каждом пути сохраняется полный поток. Время одного такта составляет 0,05 мс. Для каждой длительности сопоставлены исходная и конечная настройки по сохранённым данным управляемого обучения.

На рисунке 1 показаны все зарегистрированные передние фронты в первом и последнем предъявлениях для 25 мс. Зелёным показан источник, оранжевым выделен первый фронт на первом пути, второй на втором, третий на третьем и четвёртый на четвёртом. Остальные фронты показаны синим. Выделение служит только для сравнения времён.

![Рисунок 1 — Фронты на источнике и четырёх окончаниях](Figures/train25.png)

"""
    r=rows[0]
    for key,label in (('first','В первом окне'),('last','В последнем окне')):
        t=[path[i] for i,path in enumerate(r[key])]
        text+=f"{label} выделенные фронты зарегистрированы на тактах {', '.join(map(str,t))}. Размах составил {max(t)-min(t)} тактов. "
    text+="""

На рисунке 2 полая окружность означает начальную задержку 2 мс, точка и подпись — конечную. Четвёртый путь служит опорой. Длины линий следует сравнивать с учётом индивидуальной шкалы каждой панели.

![Рисунок 2 — Изменение регулируемой задержки](Figures/delays.png)

Для оценки простой модели переноса из такта последнего фронта источника вычтем такт фронта с номером пути. Если остальные составляющие задержки одинаковы, полученная разность даёт ожидаемую прибавку к исходной задержке. В таблице приведены значения по первым трём путям. Поправка равна фактическому изменению за вычетом этой оценки. Все величины даны в тактах.

| Длительность, мс | По входным интервалам | Изменение задержек | Поправка | Конечная ошибка по сертификату |
|---:|---|---|---|---|
"""
    for r in rows:
        def col(key):return ', '.join(str(p[key]) for p in r['paths'][:3]) if r['paths'][0][key] is not None else '—'
        text+=f"| {r['span_ms']} | {col('source_gap')} | {col('change')} | {col('difference')} | {'0' if r['last'] else 'не измерена'} |\n"
    text+="""
При 25 мс для первого пути требовалась наибольшая дополнительная поправка. Для 200 и 480 мс изменения совпали с оценкой по интервалам. Разность между настройкой и оценкой не является остаточной ошибкой синхронизации. Конечный допуск проверяется по измеренным откликам. Даже при нулевой ошибке по сертификату отдельные фронты на окончаниях могут различаться на такт. Точность между отсчётами не проверялась.

При 50 мс на каждом окончании зарегистрировано пять событий вместо четырёх. Правок не было. Оценка по входным интервалам для этого случая приведена лишь как арифметическое свойство входа. Сведения о числе событий на четырёх путях взяты из принятого чтения плотных записей. Сам журнал первого окна содержит лишь начальную часть списка окончаний.

Для 25 мс исходная задача завершилась техническим отказом при очистке. Использованы сохранённые результаты обучения, принятые независимым чтением. Исполняемая версия для 25 мс отличается от остальных. Наблюдаемые различия нельзя целиком приписать длительности.

[Таблица по путям](Tables/compensation.csv) содержит задержки в тактах и границы ошибок в секундах. Промежуточные ошибки относятся к измерению перед правкой конкретного пути. [Данные рисунков](Results.json) содержат номера тактов, ссылки на исходные файлы и контрольные суммы. Повторно прочитаны журналы и списки событий из выпуска 770. Плотные трассы повторно не обрабатывались. Новых предъявлений не выполнялось.
"""
    (OUT/'Report.ru.md').write_text(text,encoding='utf-8')


if __name__=='__main__':
    if sys.argv[1:]==['--plot']:plot()
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

