"""Illustrate the original teacher protocol with physical Train94 edges and reconstructed traces."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer835-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
import os,csv,subprocess,math,shutil
need(P['kind']=='axone_P8_teacher835' and P['node']=='AQUA3060' and P['ordinal']==94 and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'report_only')
ctx=support.PeerControl(835,Path(__file__),P,source_files=8)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OLD=D/'Reviews/p8-teacher832-scientific-01'
OUT=D/'Reviews/p8-teacher835-scientific-01'
INTRO="""## Как обучаются задержки аксона

**Задача.** Источник выдаёт четыре импульса. Нужно, чтобы у получателя
встретились первый импульс с пути 1, второй с пути 2, третий с пути 3
и четвёртый с пути 4. Для этого ранние импульсы должны пройти более
долгий путь по времени. В этой модели меняется задержка проведения.
Сам источник и времена генерации остаются прежними.

**Что принципиально для опыта.** В каждую ветвь поступают **все четыре**
импульса. Увеличение задержки первой ветви на один такт сдвигает её
пачку целиком. Выбрать и задержать только первый импульс этой ветви
модель не может. Обозначение «первый с пути 1» относится к цели
синхронизации и к разбору результата. Локальное правило такой метки
не получает.

![Блок-схема источника, аксонного дерева, получателя и обратной связи](Figures/circuit.png)

*Схема 1. Сплошные линии показывают прохождение сигналов. Пунктиром
показано, где тренер изменяет задержку после предъявления. Обратная
связь от учителя поступает одинаково на все четыре пути.*

### Что именно изменяет тренер

У обычного генератора импульсов (`NPulseGeneratorTransit`) один выход.
За общим сегментом аксона (`NAxoneChain`) идут четыре ветви
(`NAxoneChainAndDelay`). В каждой три сегмента и две задержки между
ними. Тренер может менять первую задержку на путях 1–3. На пути 4 она
равна 40 тактам и служит опорой. Вторая задержка на всех путях также
равна 40 тактам. Изменяемые величины принадлежат ветвям аксона источника.
Синаптические входы находятся у получателя. Внутри аксона новых синапсов
для этого правила не требуется.

**Учитель** — отдельный генератор. При каждом предъявлении он посылает
один импульс в заранее заданное время, отсчитанное от начала окна.
Для этого паттерна к сумме четырёх заданных межимпульсных интервалов, включая ожидание первого импульса, прибавлено около 4,48 мс. Это время задаётся до обучения. На всех путях обратная
связь задерживается ещё на 40 тактов (2 мс). В данном режиме тренер
не ждёт спайка получателя. Даже когда получатель молчит, локальное правило
получает сигнал учителя. Опыты с обратной связью от самого получателя
составляют другую серию.

### Как проходит обучение

![Блок-схема цикла Train и обновления задержек](Figures/training.png)

*Схема 2. Полное расписание для одного получателя содержит до 128
предъявлений. Номера окон начинаются с нуля. Досрочная остановка
возможна на любой фазе.*

1. **Исходные измерения, окна 0–3.** Четыре раза предъявляется одна
   и та же пачка. Поочерёдно проверяются четыре входа получателя.
   Тренер пытается получить исходные отклики для последующей проверки.
   Задержки ещё не меняются.
2. **Обучение, окна 4–123.** В каждом окне правило на пути i видит два
   ряда событий — фронты своего окончания и доставленный сигнал учителя.
   Оно не сравнивает время своего фронта с временами других путей.
   За окно накапливается одна суммарная поправка для каждого пути.
3. **Применение после окна.** Перед изменением проверяются полнота записи,
   сохранность пачки и доставка сигнала учителя. В обучаемом варианте
   (`plastic`) к накопленным дробным задержкам путей 1–3 прибавляются
   поправки. Значения ограничиваются диапазоном 1–12 000 тактов.
   Для модели их округляют до ближайшего целого и передают одним набором.
   Дробная часть сохраняется. В контроле (`frozen`) поправки вычисляются,
   но обе версии задержек остаются прежними. Измеряемая разность между
   двумя сериями показывает эффект разрешения пластичности.
4. **Итоговые измерения, окна 124–127.** При неизменных задержках снова
   проверяются четыре входа. Для штатного заключения нужны пригодные
   исходные отклики и полная итоговая проверка откликов получателя.
   Размах фронтов окончаний в этом отчёте — отдельная диагностическая мера.
   Калибровка порога (Cal) и проверка распознавания (Test) в этот цикл
   не входят.

Если на каком-либо пути вместо четырёх событий оказалось пять, тренер
не выбирает «правильные» четыре. Такое наблюдение отклоняется до применения
поправки. Именно это произошло при исходном предъявлении на 50 мс.
Остановка по времени на других длительностях учитывается отдельно.

### Как два сигнала превращаются в поправку

Начало импульса оставляет кратковременный след. Его величина уменьшается
со временем, поэтому недавнее событие влияет на правило сильнее давнего
при прочих равных условиях. У окончания есть память о приходах по аксону
и память об обратной связи. Нужны обе, поскольку импульс учителя может
прийти как до, так и после очередного фронта.

В начале предъявления эти следы и сумма поправок обнуляются. Сохраняются
выученные задержки. На каждом такте правило учитывает затухание, вычисляет
поправку по следам предыдущих событий и только затем добавляет в память
новые фронты. Совпавшие фронты учитываются как одна пара. Пока сигнал
просто держится на высоком уровне, новых событий нет.

Для одиночной пары ожидается, что фронт на окончании придёт за 1 мс до
импульса **на выходе учителя**. С учётом времени доставки это 3 мс,
или 60 тактов, до **получения обратной связи**. Если фронт пришёл слишком
рано, положительная поправка увеличивает задержку. Если слишком поздно,
отрицательная её уменьшает. Для пачки суммируются вклады всех фронтов.
Отдельного указания, какой из них важнее для данного пути, нет.

## Одно предъявление по тактам

Рассмотрим обучаемую серию 25 мс, окно 94. Перед этим окном было
90 предъявлений пластической фазы. Это не число фактических изменений.
Один такт равен 0,05 мс. Отсчёт времени начинается с нуля в каждом окне.

![Временная диаграмма измеренных импульсов источника, окончаний и учителя](Figures/timing.png)

*Диаграмма 1. Показаны первые 40 мс окна длительностью 1,5 с. Ширина
каждого импульса соответствует измеренной длительности. За оставшуюся
часть окна новых импульсов на показанных каналах нет. Высокий и низкий
уровни обозначают наличие и отсутствие импульса. Это не шкала потенциала.*

На путях 1–3 первая задержка равна 60 тактам. Поэтому их четыре фронта
совпадают **между собой по одинаковым номерам**. Для задачи же нужно
совпадение **разных номеров**. Выбранные при анализе фронты приходят
на тактах 139, 556, 627 и 674. От первого до последнего проходит
535 тактов, хотя первые три регулируемые задержки равны.

![Временная диаграмма локальных событий, следов и накопления поправки](Figures/increments.png)

*Диаграмма 2. Первый путь, то же окно. События взяты из записи. Величины
следов и сумма поправок восстановлены по алгоритму. Это расчёт внутри
одного предъявления. Физическая задержка во время предъявления не меняется. На среднем графике показаны величины следов x. Их взвешенные возрасты y приведены в таблице в конце отчёта.*

| Такт | Что происходит на первом пути | Что делает правило |
|---:|---|---|
| 139, 556 | Приходят первые два фронта | Накапливает следы приходов. Обратной связи ещё не было, поправка пока нулевая. |
| 600 | Учитель испускает импульс | На окончании этот импульс пока недоступен. |
| 627 | Приходит третий фронт | Добавляется третий след прихода. Поправка всё ещё нулевая. |
| 640 | Доставлена обратная связь | По следам трёх уже прошедших фронтов сумма становится **+24,998 такта**. |
| 694 | Приходит четвёртый фронт | След обратной связи даёт ещё **−24,901 такта**. Остаётся **+0,097 такта**. |

Таким образом, первые три вклада вычисляются вместе на такте 640.
На рисунке ниже они разделены по происхождению. Остаток +0,097 такта
не позволяет узнать, изменилась ли целая задержка в следующем окне,
без знания предыдущей дробной части.

"""


def extract(a,diagnostic):
    from p8_scientific_dense_reading import FramedArtifactReader
    base='native-gate/native/P8ScientificTrainCal/'
    e=diagnostic.expand(a.raw(base+'train94.json.zlib'))
    b=diagnostic.read_json(a.raw('inputs/runtime-case.json'))['training_binding']
    need(b['method']=='teacher_plastic' and b['span_ms']==25 and e['purpose']=='LocalPlasticity'
         and e['packet_preserved'] and e['capture_complete'],'scope')
    r=diagnostic.read_json(a.raw('runtime.json'))
    need(r['source_closure']['Libraries/Nmsdk-PulseLib']['head']=='a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4','runtime')
    signals={}
    for k,suffix,keys in [('dense','','source R01_terminal0 R01_terminal1 R01_terminal2 R01_terminal3 R01_output'),
                          ('feedback','-feedback','feedback_origin feedback0 feedback1 feedback2 feedback3')]:
        ref=e['traces'][k]
        reader=FramedArtifactReader(a.frame(base,ref,'train94'+suffix+'.csv.qcf'),ref)
        rows=csv.reader(reader.lines());header=next(rows)
        ids={n:header.index(n) for n in keys.split()}
        for name in ids:signals[name]=[]
        for tick,row in enumerate(rows):
            need(float(row[0])==tick and abs(float(row[1])-tick/20000)<1e-8,'clock')
            for name,j in ids.items():
                x=float(row[j])
                need(x in (0.,1.),'binary_'+name)
                if x!=len(signals[name])%2:signals[name].append(tick)
        need(tick==30000 and reader.verification(),'full_grid')
    def edge(events):return [v for item in events for v in (item['onset_tick'],item['end_tick'])]
    need(signals['source']==edge(e['source_events'])==[11,31,428,448,469,489,511,531] and
         not signals['R01_output'] and signals['feedback_origin']==[600,620],'example')
    for j in range(4):
        need(signals['R01_terminal'+str(j)]==edge(e['terminal_events'][j]) and
             signals['feedback'+str(j)]==[640,660],'recorded_events')
    arrivals=signals['R01_terminal0'][::2]
    need(arrivals==[139,556,627,694] and signals['R01_terminal3'][::2]==[119,536,607,674] and
         all(signals['R01_terminal'+str(i)]==signals['R01_terminal0'] for i in [1,2]),'shown_packet')
    # Two traces per stream. The increment uses values before adding the current edges.
    x=y=u=v=total=0.
    decay=math.exp(-1/400)
    changes=[]
    with (OUT/'Tables/trace94.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['tick','arrival','delivered','arrival_trace','arrival_age','feedback_trace','feedback_age','delta_ticks','sum_ticks'])
        for t in range(801):
            x,y=x*decay,(y+x/400)*decay
            u,v=u*decay,(v+u/400)*decay
            A=int(t in arrivals);B=int(t==640)
            delta=100*(B*(y-.15*x)-A*(v+.15*u)-.15*A*B)
            total+=delta;x+=A;u+=B
            if delta:changes.append([t,delta,total])
            writer.writerow([t,A,B,x,y,u,v,delta,total])
    need([z[0] for z in changes]==[640,694] and abs(changes[0][1]-24.99752628715361)<1e-8 and
         abs(total-.0966228040446282)<1e-8,'sum')
    need([round(changes[0][1],3),round(changes[1][1],3),round(total,3)]==[24.998,-24.901,.097],'annotations')
    return dict(binary_edges=signals,changes=changes,source=a.root.name,pointer=a.sha,files=a.verify_after(),
                ordinal=94,frequency_hz=20000,measured_samples=30001,shown_samples=801,
                traces_reconstructed=True,actual_delay_edit_known=False)


def worker():
    v=dict(complete=False,models_executed=False,Test_used=False)
    try:
        own,_=ctx.declaration()
        import p8_cohort_independent_reading as context_reader
        import p8_sealed_window_diagnostic as diagnostic
        folder=support.C/'p8-reader607-context-frozen-01'
        need(support.record(folder/'verification.json')['sha256']==P['context_proof'] and
             support.record(folder/'owner.json')['sha256']==P['context_owner'] and
             support.natural(support.read(folder/'owner.json')),'context')
        context_reader.load_reader_context(folder/'modules',support.read(folder/'verification.json')['records'])
        for tag in ('teacher832','signal831'):
            base=f'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-{tag}-closed/'
            def record(n):return diagnostic.read_json(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],base+n))
            proof=record('verification.json')
            need(proof['complete'] and support.natural(record('owner.json')),'receipts')
            if tag=='teacher832':need(proof['manifest']==support.ref(OLD/'manifest.json'),'release')
            else:need(proof['summaries'][0]['span']==25 and proof['summaries'][0]['delivery']==640,'prior')
        need(support.record(OLD/'manifest.json')['sha256']==P['manifest832'],'old_manifest')
        m=support.read(OLD/'manifest.json')
        OUT.mkdir(exist_ok=False)
        for name,h in m['files'].items():
            need(support.record(OLD/name)==h,'original')
            if name=='Report.ru.md':continue
            (OUT/name).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(OLD/name,OUT/name)
            need(support.record(OUT/name)==h,'preserved')
        a=diagnostic.SealedWindows(D,*P['archive'],support)
        evidence=extract(a,diagnostic)
        support.save(OUT/'Timing94.json',evidence)
        body=(OLD/'Report.ru.md').read_text(encoding='utf-8')
        marker='![Поправки к первой задержке'
        need(body.count(marker)==1,'insert')
        body=body.replace(marker,INTRO+marker)
        body+="""
## Как проверить диаграммы

[Фронты и спады из архива](Timing94.json) записаны в тактах, парами
«начало импульса, первый нулевой отсчёт». Проверены все 30 001 отсчёт
окна 94. В [расчёте следов](Tables/trace94.csv) показаны первые 801
отсчёт. Для каждого потока хранятся след x и его взвешенный возраст y.
За один такт до учёта новых событий x умножают на exp(−1/400),
а y заменяют на (y + x/400) · exp(−1/400) с прежним x.
При обратном фронте в поправку входит 100 · (y − 0,15x) по следам
приходов. При прямом фронте вычитается 100 · (y + 0,15x) по следам
обратной связи. Если оба фронта одновременны, дополнительно вычитается
15 тактов. Затем к x каждого сработавшего потока прибавляется единица.
Таблица содержит состояния после этих действий. Номер спайка в формулу
не входит.

Восстановление выполнено по правилам AxoneLocalTraining::Impl::Sample,
Apply и AxoneLocalTimingRule::Observe из Nmsdk-PulseLib, ревизия
`a4ea9b145`. Измерения относятся к исходному режиму сегмента.

[Схема сети](Figures/circuit.pdf) · [Цикл обучения](Figures/training.pdf) ·
[Импульсы](Figures/timing.pdf) · [Накопление поправки](Figures/increments.pdf).
"""
        (OUT/'Report.ru.md').write_text(body,encoding='utf-8')
        done=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-B',str(ctx.entry),'--plot'],
           capture_output=True,timeout=180,creationflags=0x08000000)
        need(done.returncode==0,done.stderr[:1600].decode(errors='replace'))
        files={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        need(len(files)==21 and sum(r['bytes'] for r in files.values())<8*1024**2,'members')
        need(all(support.record(OLD/n)==h for n,h in m['files'].items()),'old_unchanged')
        a.verify_after()
        ctx.declaration()
        v.update(complete=True,manifest=support.save(OUT/'manifest.json',dict(files=files,destination=m['destination'],
            previous_sha256=P['manifest832'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            post_hoc=True)),changes=evidence['changes'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


def plot():
    os.environ['MPLCONFIGDIR']=str(ctx.out/'mpl835')
    import matplotlib
    need(matplotlib.__version__=='3.10.7','renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch,Polygon
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'pdf.fonttype':42,'axes.spines.top':False,
        'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#ccd7de','xtick.color':'#3e566a',
        'ytick.color':'#3e566a','axes.labelcolor':'#294459','svg.hashsalt':'teacher835'})
    ink='#152f47';muted='#465f73';blue='#285a91';teal='#00756b';orange='#ad451b'
    mint='#e0f4ee';sand='#fff0e3';pale='#edf3fa';line='#a9bfce'
    def save(fig,name):
        for ext in ('png','svg','pdf'):
            fig.savefig(OUT/'Figures'/(name+'.'+ext),dpi=155,bbox_inches='tight',pad_inches=.17,facecolor='white')
        plt.close(fig)
    def canvas(h,title):
        fig,ax=plt.subplots(figsize=(12,h/10))
        ax.set(xlim=(0,120),ylim=(h,0))
        ax.axis('off')
        ax.text(1,2,title,weight='bold',size=16,color=ink,va='center')
        return fig,ax
    def box(x,y,w,h,t,fc=pale,ec=blue,size=11,bold=False):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.15,rounding_size=1.1',
                     ec=ec,fc=fc,lw=1.15,zorder=2))
        ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=size,
                color=ink,weight='bold' if bold else 'normal',linespacing=1.32,zorder=3)
    def arrow(x,y,x1,y1,c=muted,dash=False):
        ax.annotate('',xy=(x1,y1),xytext=(x,y),arrowprops=dict(arrowstyle='-|>',mutation_scale=12,
            lw=1.5,color=c,shrinkA=0,shrinkB=1,linestyle='--' if dash else '-'))
    def label(x,y,t,c=muted,size=10,b=False):
        ax.text(x,y,t,ha='center',va='center',fontsize=size,color=c,weight='bold' if b else 'normal')
    def wire(xs,ys,c=muted,dash=False):
        ax.plot(xs,ys,color=c,lw=1.45,ls='--' if dash else '-',zorder=1)
    fig,ax=canvas(72,'Как устроена сеть с учителем')
    label(13,8,'ИСТОЧНИК',blue,10,True)
    label(55,8,'ВЕТВИ АКСОНА',teal,10,True)
    label(101,8,'ПОЛУЧАТЕЛЬ',blue,10,True)
    box(1,13,23,10,'Генератор\n4 импульса',pale,blue,11,True)
    arrow(12.5,23,12.5,29)
    box(1,29,23,9,'Общий сегмент')
    wire([24,28],[33.5,33.5]);wire([28,28],[16,46])
    for i in range(4):
        y=16+10*i
        arrow(28,y,32,y)
        box(32,y-3.5,43,7,f'Путь {i+1}     •   d{str(i+1).translate(str.maketrans("1234","₁₂₃₄"))}   •   40   •' + ('    опора' if i==3 else '    настройка'),
            mint if i<3 else '#f1f3f5',teal if i<3 else muted,11)
        arrow(75,y,88,y,teal)
        label(81.5,y-1.9,'A'+str(i+1),teal,10,True)
    box(88,12.5,30,37,'Четыре входа\nодного нейрона\n\nСуммирование\nи генерация\nответа',pale,blue,12,True)
    label(67,52.8,'•  сегмент      d  первая задержка      40  вторая задержка, такты',muted,9.3)
    box(1,57,23,10,'Учитель\n1 импульс',sand,orange,11,True)
    arrow(24,62,32,62,orange)
    box(32,57,21,10,'4 маршрута\nпо 40 тактов',sand,orange,10.5)
    arrow(53,62,63,62,orange)
    label(58,59.7,'B',orange,11,True)
    box(63,57,55,10,'Тренер получает A каждого пути и B\nПосле окна меняет только d₁, d₂, d₃',mint,teal,10.5,True)
    wire([68,68,30,30],[67,68.5,68.5,18],teal,True)
    for y in (18,28,38):arrow(30,y,32,y,teal,True)
    label(60,70.3,'A — фронты на окончании пути.    B — доставленный импульс учителя.    Пунктир — изменение задержек.',muted,9.6)
    save(fig,'circuit')
    fig,ax=canvas(91,'Что происходит при обучении одного паттерна')
    def decision(x,y,w,h,t):
        ax.add_patch(Polygon([(x-w/2,y),(x,y-h/2),(x+w/2,y),(x,y+h/2)],closed=True,ec=orange,fc=sand,lw=1.3))
        label(x,y,t,ink,10.5,True)
    box(3,6,69,8,'Окна 0–3   ·   Измерить отклик каждого входа',pale,blue,10.8,True)
    arrow(37.5,14,37.5,19)
    box(3,19,69,9,'Начать предъявление. Обнулить следы и сумму поправок.\nСохранить текущие задержки.',mint,teal)
    arrow(37.5,28,37.5,32)
    box(3,32,69,10,'На каждом такте учесть затухание следов.\nРассчитать поправки и добавить новые фронты A и B.',mint,teal)
    arrow(37.5,42,37.5,45)
    decision(37.5,51,60,12,'Запись, пачка и доставка исправны?')
    arrow(67.5,51,82,51,orange)
    label(74,49,'нет',orange,10,True)
    box(82,46,36,10,'Остановить опыт.\nПоправку не применять.',sand,orange,10.5)
    arrow(37.5,57,37.5,60,teal)
    label(41,58.4,'да',teal,10,True)
    box(3,60,69,10,'Вариант plastic — обновить задержки путей 1–3.\nВариант frozen — оставить их прежними.',mint,teal)
    arrow(37.5,70,37.5,72)
    decision(37.5,76.5,59,9,'Прошло 120 предъявлений?')
    wire([67,77,77],[76.5,76.5,52],teal)
    wire([77,77],[50,23.5],teal)
    arrow(77,23.5,72,23.5,teal)
    label(71,74.5,'нет',teal,10,True)
    arrow(37.5,81,37.5,83,teal)
    label(41,82,'да',teal,10,True)
    box(3,83,69,7,'Окна 124–127   ·   Проверить отклики без изменений',pale,blue,10.8,True)
    box(82,19,36,23,'Окна 4–123\n\nВ каждом окне\nодна и та же пачка.\nВсе четыре пути\nполучают её целиком.',pale,blue,10.5)
    box(82,60,36,16,'Для plastic\n\nСохранить дробную часть.\nВ модель передать\nцелые такты.',pale,blue,10.4)
    save(fig,'training')
    ev=support.read(OUT/'Timing94.json')['binary_edges']
    fig,ax=plt.subplots(figsize=(11.8,6.1))
    chans=['source']+['R01_terminal'+str(i) for i in range(4)]+['feedback_origin','feedback0','R01_output']
    titles=['Источник','Путь 1','Путь 2','Путь 3','Путь 4','Учитель','Обратная связь','Выход нейрона']
    for j,key in enumerate(chans):
        edges=ev[key];y=7-j
        col=blue if j==0 else teal if j<5 else orange if j<7 else muted
        ax.hlines(y,0,800,color=line,lw=1)
        for a,b in zip(edges[::2],edges[1::2]):
            ax.fill_between([a,b],y,y+.38,color=col,alpha=.18)
            ax.plot([a,a,b,b],[y,y+.38,y+.38,y],lw=1.7,color=col)
            ax.text((a+b)/2,y+.46,str(a),ha='center',color=col,fontsize=10,weight='bold',bbox=dict(facecolor='white',pad=.3,edgecolor='none'))
    ax.axvline(640,lw=1,ls='--',color=orange,alpha=.75)
    ax.text(22,.17,'За всё окно не зарегистрировано ни одного спайка',color=muted)
    ax.set(xlim=(0,800),ylim=(-.24,8.05),yticks=list(range(7,-1,-1)),yticklabels=titles,xticks=range(0,801,100),
           xlabel='Такт от начала окна (20 тактов = 1 мс)')
    ax.set_title('Когда сигналы достигают окончаний и тренера',loc='left',size=16,color=ink,weight='bold',pad=19)
    ax.tick_params(axis='y',length=0,pad=10)
    ax.set_axisbelow(True);ax.grid(axis='x',alpha=.15)
    ax.text(0,1.005,'25 мс    /    Окно 94    /    Числа над импульсами обозначают такты начала',transform=ax.transAxes,color=muted,fontsize=10.4)
    save(fig,'timing')
    with (OUT/'Tables/trace94.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    def data(k):return [float(r[k]) for r in rows]
    fig,(a,b,c)=plt.subplots(3,1,figsize=(11.7,7.6),sharex=True,gridspec_kw={'height_ratios':[1,1.9,1.75],'hspace':.44})
    for x in (a,b,c):
        x.set_xlim(0,800);x.set_axisbelow(True);x.grid(axis='y',alpha=.15)
        x.tick_params(axis='y',length=0)
        for t in (139,556,627,640,694):x.axvline(t,ls=':',lw=1,color=orange if t==640 else line)
    for k,y,col in [('arrival',1,teal),('delivered',0,orange)]:
        for t,z in enumerate(data(k)):
            if z:
                a.scatter([t],[y],s=56,color=col,zorder=4)
                a.text(t,y+.26,str(t),ha='center',va='bottom',weight='bold',color=col,bbox=dict(facecolor='white',pad=.2,edgecolor='none'))
    a.set(yticks=[0,1],yticklabels=['Обратная связь','Окончание 1'],ylim=(-.45,1.9))
    a.set_title('Первый путь   /   От фронтов к суммарной поправке',loc='left',fontsize=15.5,color=ink,weight='bold',pad=10)
    b.plot(data('arrival_trace'),color=teal,lw=2.2,label='След приходов')
    b.plot(data('feedback_trace'),color=orange,lw=2.2,label='След обратной связи')
    b.set(ylim=(-.06,3.2),yticks=[0,1,2,3],ylabel='Величина следа')
    b.legend(loc='upper left',ncol=2,frameon=False)
    b.set_title('После каждого фронта след увеличивается на единицу и затем затухает',loc='left',color=ink,fontsize=11.5)
    c.step(range(801),data('sum_ticks'),where='post',color=blue,lw=2.6)
    c.set(ylim=(-3,32),yticks=[0,10,20,30],ylabel='Поправка, такты',xlabel='Такт от начала окна (20 тактов = 1 мс)')
    c.set_title('Сумма меняется в два момента',loc='left',color=ink,fontsize=11.5)
    c.annotate('+24,998',xy=(662,25),xytext=(510,22),ha='center',weight='bold',color=teal,
               arrowprops=dict(arrowstyle='->',color=teal))
    c.annotate('Остаток\n+0,097',xy=(722,.1),xytext=(753,11),ha='center',weight='bold',color=ink,
               arrowprops=dict(arrowstyle='->',color=ink))
    c.annotate('−24,901',xy=(694,14),xytext=(554,10),ha='center',color=orange,weight='bold',
               arrowprops=dict(arrowstyle='->',color=orange))
    need(max(data('arrival_trace'))<3.2 and max(data('feedback_trace'))<3.2,'visible_peak')
    c.text(185,4,'До такта 640 поправка равна нулю',color=muted,ha='center')
    save(fig,'increments')


if __name__=='__main__':
    if sys.argv[1:]==['--plot']:plot()
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())

