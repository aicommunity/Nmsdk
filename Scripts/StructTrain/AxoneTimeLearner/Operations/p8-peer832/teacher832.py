"""Scientific supplement from the two fixed closed diagnostics."""
from pathlib import Path
import csv,sys,os,subprocess,traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer832-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_teacher832' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'report_only')
ctx=support.PeerControl(832,Path(__file__),P,source_files=4)
OUT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-teacher832-scientific-01')
REPORT="""# Почему сближение задержек не обеспечивает синхронизацию

**Локальная пластичность с физическим учителем · M = 4 · 20 кГц · Train**

На паттерне 25 мс три регулируемые задержки стали равны 60 тактам.
При этом первый фронт первого пути и четвёртый фронт четвёртого пути
разделяло 26,75 мс. Разбор записанной обратной связи показал механизм
этого расхождения. Поправки от четырёх событий почти погасили друг друга
на каждом регулируемом пути, хотя нужные события приходили в разное время.

![Поправки к первой задержке и времена прихода](Figures/teacher.png)

*Рисунок 1. Окно 94, 25 мс. Вверху показан полный поток на каждом пути.
Цветом выделен фронт с номером, совпадающим с номером пути. Внизу показаны
четыре слагаемых для первого пути. Сигнал учителя на входе правила
задержан относительно источника обратной связи на 40 тактов.*

## Наблюдаемый эффект пластичности

В каждой паре сравнивались одинаковые исторические входы matrix_7, банк
получателя и начальные задержки (100, 140, 220, 40 тактов). В одном опыте
изменение задержек отключено, в другом разрешено на путях 1–3. Путь 4
служит опорой. Каждый путь получает всю пачку от обычного генератора.
Порядковые номера выделены при анализе и не задают маршрутизацию.

Размах — разность между самым поздним и самым ранним из четырёх выбранных
фронтов. На пути i выбран i-й фронт. Это диагностический показатель.
Он не доказывает соответствия каждого отдельного фронта импульсу источника.
Один такт составляет 0,05 мс.

| Паттерн, мс | Окно | Задержки путей 1–3, такты | Размах без изменений, мс | Размах с пластичностью, мс | Сокращение, мс |
|---:|---:|:---|---:|---:|---:|
ROWS

По каждой длительности показано последнее доступное из заранее назначенных
окон с номерами 0, 4, 34, 64, 94, 124. Окно 94 предшествует завершению
обучения. Окно 124 открывает итоговую проверку. Для 100 и 480 мс оно
недоступно. На 22 парных точках (44 записи) каждый путь передал четыре
события. Ответов получателя в этих записях не было. Это измерение до
завершения калибровки. Из него нельзя вывести число пропущенных целей Test.

## Что определяет величину поправки

Обозначим через B такт прихода обратной связи, через Aₖ такт k-го фронта
на рассматриваемом пути. Постоянная времени следа равна 20 мс (400 тактов),
коэффициент обучения — 5 мс (100 тактов). Желаемое опережение 1 мс
и объявленная задержка обратной связи 2 мс дают 60 тактов.

При одном импульсе учителя вклад каждого фронта в поправку, в тактах,
равен 100 · (xₖ − 0,15) · exp(−|xₖ|), где xₖ = (B − Aₖ)/400.
Для фронта до прихода обратной связи берётся затухающий след прихода,
для более позднего — след обратной связи. В случае совпадения вклад
равен −15 тактам. Линейное накопление следов даёт сумму четырёх слагаемых.
Затем алгоритм учитывает накопленную дробную часть, ограничения и округление.
Сумма за одно предъявление не равна фактическому изменению целой задержки.

Для 25 мс в окне 94 на первом пути Aₖ равны 139, 556, 627 и 694,
а B = 640. Слагаемые +31,5083, +4,8635, −11,3743 и −24,9009 дают
+0,0966 такта по неокруглённым данным. На пути с задержкой 61 такт
в окне 34 получено −0,5139 такта. В этих наблюдениях соседние значения
задержки дают поправки разных знаков. У 480 мс в окне 94 все три
поправки пока положительны. Стационарность на этом входе не установлена.

На всех 32 выбранных окнах пластической фазы (4, 34, 64, 94 в обеих
сериях каждой длительности) проверено по 30 001 отсчёту двух потоков.
Измеренный одиночный импульс учителя приходил на все четыре маршрута
через 40 тактов. Для каждой длительности вычитание первой задержки давало
одинаковые времена всех четырёх фронтов на всех путях во всех этих окнах.
При одинаковой задержке и общем сигнале учителя локальные входы правила
совпадают. Правило не различает, какой из четырёх фронтов следовало бы
совместить с опорным. Для 128 сочетаний пути и окна расхождение суммы
вкладов и рекуррентного расчёта по записанным потокам меньше 1,1 × 10⁻¹³
такта. Полного журнала правок это совпадение не восстанавливает.

## Границы данных и следующий вопрос

Все восемь опытов остановились по лимиту 30 часов. В сериях 25 и 200 мс
проверены байты 128 окон Train, одного Joint и 15–16 Cal на опыт.
На 100 и 480 мс проверены соответственно 112 и 113 окон Train на опыт.
Во всех восьми архивах следующая запись неполна. Пара 50 мс разобрана
отдельно в проверках 818 и 826. В ней на каждом пути было пять событий
уже при исходном предъявлении и не было измерений пластической фазы.

Наблюдения относятся к исходному режиму сегментов и одному целевому
паттерну на длительность. Разбор вкладов выполнен после просмотра задержек.
Его нельзя переносить на все входы, на управляемый алгоритм или на новый
режим восстановления. Оценка распознавания здесь не проводилась.

Перед новой серией стоит выяснить, какой доступный на конкретном окончании
физиологический сигнал мог бы выделять разные части общей пачки.
Простого увеличения числа предъявлений для проверки этой гипотезы
недостаточно. Следует сохранить полный поток, общий источник и локальность,
исключить выбор импульса по его номеру в коде и доступ к метке Test.

Исходные проверки сохранены в Git в протоколах 829–831. В приложениях
[измерения](Tables/windows.csv), [вклады](Tables/contributions.csv)
и [привязка к архивам](Sources.json) указаны исходные номера окон.
Пустые поля означают отсутствие измерения. В таблице вкладов знак
поправки для замороженного режима и опорного пути описывает значение
правила до запрета применения.
"""


def worker():
    v=dict(complete=False,models_executed=False,classification_assessed=False)
    try:
        own,_=ctx.declaration()
        sources={}
        for tag in ('pairs829','signal831'):
            prefix=f'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-{tag}-closed/'
            origin=support.C/f'p8-peer{tag[-3:]}-aqua3060-01'
            for name in ('verification.json','owner.json','source/protocol.json'):
                path=(support.C/f'p8-peer{tag[-3:]}-source-01/protocol.json' if '/' in name else origin/name)
                need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'pinned_receipt')
            proof=support.read(origin/'verification.json')
            need(proof['complete'] and support.natural(support.read(origin/'owner.json')),'valid_reading')
            sources[tag]=proof
        OUT.mkdir(exist_ok=False)
        (OUT/'Tables').mkdir()
        (OUT/'Figures').mkdir()
        windows=[];terms=[];rows=[];records=[]
        for span,pair,signal in zip(P['spans'],sources['pairs829']['pairs'],sources['signal831']['summaries'],strict=True):
            need(span==pair['span']==signal['span'] and signal['distinct_shift_corrected_packets']==1 and
                 signal['max_error_ticks']<1.1e-13,'report_scope')
            for ref in (pair['full_diagnostic'],signal['detail']):
                need(support.ref(ref['path'])==ref,'source')
                records.append(ref)
            data=support.read(pair['full_diagnostic']['path'])
            detail=support.read(signal['detail']['path'])
            for role,series in zip(('frozen','plastic'),data['observations'],strict=True):
                for pt in series:
                    obs=pt.get('observed',{})
                    windows.append([span,role,pt['index'],pt['state'],pt.get('spread_ticks'),obs.get('output_events'),
                                    *pt.get('delay_grid_ticks',[None]*4),*pt.get('diagonal',[None]*4)])
                    if pt['state']=='read':
                        need(obs['output_events']==0 and obs['terminal_counts']==[4]*4,'prefrozen_observations')
                    if pt['index'] not in (4,34,64,94):continue
                    r,=[q for q in detail if q['index']==pt['index'] and q['role']==role]
                    for j,p in enumerate(r['paths']):
                        need(p['arrivals']==obs['terminal_ticks'][j] and p['delay']==pt['delay_grid_ticks'][j],'matched')
                        terms.append([span,role,pt['index'],j+1,p['delay'],p['adjustable'],r['origin'],r['delivered'],
                                     *p['arrivals'],*p['contributions'],p['total'],p['error_ticks']])
            q=[x for x in pair['contrasts'] if x['matched']][-1]
            point,=[x for x in data['observations'][1] if x['index']==q['index']]
            f,p=q['spread_ticks']
            ms=lambda t:f'{t/20:.2f}'.replace('.',',')
            delays=', '.join(map(str,point['delay_grid_ticks'][:3]))
            rows.append(f"| {span} | {q['index']} | {delays} | {ms(f)} | {ms(p)} | {ms(f-p)} |")
        need(len(terms)==128 and sum(x[3]=='read' for x in windows)==44 and len(windows)==48,'counts')
        support.save(OUT/'Sources.json',dict(proofs=sources,root=own['root_commit'],bin=own['bin_commit']))
        for file,header,body in [('windows','span_ms role ordinal state spread_ticks output_count d1 d2 d3 d4 a1 a2 a3 a4',windows),
            ('contributions','span_ms role ordinal path delay_ticks adjustable origin delivered a1 a2 a3 a4 term1 term2 term3 term4 total_ticks error_ticks',terms)]:
            with (OUT/f'Tables/{file}.csv').open('x',encoding='utf-8-sig',newline='') as stream:
                writer=csv.writer(stream)
                writer.writerow(header.split())
                writer.writerows(body)
        (OUT/'Report.ru.md').write_text(REPORT.replace('ROWS','\n'.join(rows)),encoding='utf-8')
        done=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-B',str(ctx.entry),'--plot'],
                            capture_output=True,timeout=150,creationflags=0x08000000)
        need(done.returncode==0,done.stderr[:1024].decode(errors='replace'))
        members={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        need(len(members)==7 and sum(x['bytes'] for x in members.values())<=P['maximum_output_bytes'] and
             all(support.ref(r['path'])==r for r in records),'complete_release')
        ctx.declaration()
        v.update(complete=True,manifest=support.save(OUT/'manifest.json',dict(files=members,post_hoc=True,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-teacher832')))
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


def plot():
    os.environ['MPLCONFIGDIR']=str(ctx.out/'mpl832')
    import matplotlib
    need(matplotlib.__version__=='3.10.7','renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    with (OUT/'Tables/contributions.csv').open(encoding='utf-8-sig') as f:
        rows=[r for r in csv.DictReader(f) if (r['span_ms'],r['ordinal'],r['role'])==('25','94','plastic')]
    need(len(rows)==4 and [int(r['delay_ticks']) for r in rows]==[60,60,60,40],'panel')
    fig,(ax,bx)=plt.subplots(2,1,figsize=(8.6,6.1),layout='constrained')
    navy='#17324b';teal='#00776f';rust='#aa4522'
    for i,r in enumerate(rows,1):
        for j in range(1,5):
            x=int(r['a'+str(j)])
            ax.vlines(x,i-.23,i+.23,color=teal if j==i else '#9cabb8',lw=4 if j==i else 2)
            if j==i:ax.text(x,i-.32,str(x),color=teal,ha='center',weight='bold',fontsize=10)
    ax.axvline(640,ls='--',color=rust,lw=1.2)
    ax.text(632,4.55,'Обратная связь · 640',ha='right',color=rust,fontsize=10)
    ax.set(yticks=[1,2,3,4],yticklabels=['Путь 1','Путь 2','Путь 3','Путь 4'],ylim=(4.8,.26),xlim=(60,752),xlabel='Такт от начала окна')
    ax.set_title('А   Времена прихода четырёх импульсов на каждом пути',loc='left',color=navy,weight='bold',fontsize=12)
    vals=[float(rows[0]['term'+str(i)]) for i in range(1,5)]+[float(rows[0]['total_ticks'])]
    bx.barh(range(5),vals,color=[teal,teal,rust,rust,navy],height=.62)
    bx.axvline(0,color=navy,lw=.9)
    for k,x in enumerate(vals):
        bx.text(x+(1.2 if x>0 else -1.2),k,f'{x:+.3f}'.replace('.',','),ha='left' if x>0 else 'right',va='center',weight='bold',color=navy)
    bx.set(yticks=range(5),yticklabels=['Фронт 1','Фронт 2','Фронт 3','Фронт 4','Сумма'],ylim=(4.65,-.65),xlim=(-40,48),xlabel='Расчётная поправка к задержке, такты')
    bx.set_title('Б   Вклады четырёх фронтов на первом пути',loc='left',color=navy,weight='bold',fontsize=12)
    for a in (ax,bx):
        a.set_axisbelow(True)
        a.grid(axis='x',alpha=.16)
        a.spines[['left','right','top']].set_visible(False)
        a.tick_params(axis='y',length=0)
    for ext in ('png','svg','pdf'):fig.savefig(OUT/'Figures'/('teacher.'+ext),dpi=160)
    plt.close(fig)


if __name__=='__main__':
    if sys.argv[1:]==['--plot']:plot()
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
