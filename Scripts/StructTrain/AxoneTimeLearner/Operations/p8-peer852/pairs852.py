from pathlib import Path
import os,subprocess,csv,sys,traceback,hashlib,json
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer852-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs852' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'report_only')
ctx=support.PeerControl(852,Path(__file__),P,source_files=4)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=D/'Reviews/p8-pairs852-scientific-01'


def worker():
    v=dict(complete=False,models_executed=False,full_goal_complete=False)
    try:
        own,_=ctx.declaration()
        refs=[];proof={}
        def pinned(path,sha):
            ref=support.ref(path)
            need(ref['sha256']==sha,'digest')
            refs.append(ref)
            return support.read(path,4*1024**2)
        def load(ref):return pinned(ref['path'],ref['sha256'])
        for tag,(o,h) in P['sha256_owner_verification'].items():
            base=support.C/f'p8-peer{tag}-aqua3060-01'
            need(support.natural(pinned(base/'owner.json',o)),'owner')
            proof[tag]=pinned(base/'verification.json',h)
            need(proof[tag]['complete'],'reading')
        b=load(proof['770']['results'])
        source=load(proof['850']['manifest'])
        path=Path(proof['850']['manifest']['path']).parent/'Tables/teacher.csv'
        ref=support.ref(path);need(ref['sha256']==source['files']['Tables/teacher.csv']['sha256'],'ledger')
        refs.append(ref)
        with path.open(encoding='utf-8-sig',newline='') as fp:
            prior={int(r['ms']):r for r in csv.DictReader(fp)}
        inputs=[['span_ms','family','receiver','label','tick1','tick2','tick3','tick4','isi1','isi2','isi3','signature_sha256']]
        for x in b['managed']:
            q,=x['source_targets']
            inputs.append([x['span_ms'],'single',q['receiver_id'],q['target_sample_id'],*q['expected_source_ticks'],
                *q['three_ISI_ticks'],q['signature_sha256']])
        u,z=[x['source_targets'] for x in b['registry'] if x['family']=='rewired_R2']
        need(u==z,'same_pair')
        for q in u:
            inputs.append([25,'two',q['receiver_id'],q['target_sample_id'],*q['expected_source_ticks'],
                *q['three_ISI_ticks'],q['signature_sha256']])
        need(len(inputs)==8,'targets')
        summary=[['span_ms','feedback','ordinal','frozen','plastic','d1','d2','d3','d4','spread_frozen_ticks','spread_plastic_ticks','outputs_frozen','outputs_plastic']]
        detail=[['span_ms','feedback','ordinal','condition','attempt','purpose','path','delay_ticks','count','t1','t2','t3','t4','t5','selected_tick','receiver_events','tree_sha256']]
        static=[['span_ms','path','delay_ticks','signal_ticks','zero_lead_ticks']]
        for row in proof['833']['rows']:
            for n,q in enumerate(row['exact'],1):
                need(q['signal']<0,'negative')
                static.append([row['span'],n,q['delay'],q['signal'],q['zero_lead']])
        need(len(static)==13,'twelve')
        data=[load(x['full_diagnostic']) for x in proof['829']['pairs']]+[proof['826'],load(proof['841']['full_diagnostic'])]
        for pair in data:
            dec=pair['declaration'];span=dec['span_ms'];mode=dec['feedback']
            target,=[q for q in inputs[1:] if q[:2]==[span,'single']]
            need(target[4:8]==dec['source_ticks'] and target[3]=='matrix_7','source')
            a,c=pair['observations']
            need([x['index'] for x in a]==[0,4,34,64,94,124],'grid')
            for x,y,t in zip(a,c,pair['contrasts'],strict=True):
                i=x['index'];need(i==y['index']==t['index'],'paired')
                row=[span,mode,i,x['state'],y['state']]
                if not t['matched']:
                    need(x['state']==y['state']=='absent','missing')
                    summary.append(row+[None]*8)
                    continue
                need(x['state']==y['state']=='read','read')
                delta=[j-k for j,k in zip(y['delay_grid_ticks'],x['delay_grid_ticks'],strict=True)]
                need(delta==t['delay_delta_ticks'],'delta')
                spreads=[];out=[]
                for j,point in enumerate((x,y)):
                    obs=point['observed'];fronts=obs['terminal_ticks']
                    need(obs['source_ticks']==target[4:8] and obs['sample_id']==target[3] and
                         obs['dense_scalars']==450015 and obs['feedback_scalars']==210007 and
                         list(map(len,fronts))==[5 if span==50 else 4]*4,'observed')
                    diagonal=None if span==50 else [f[n] for n,f in enumerate(fronts)]
                    need(diagonal==point['diagonal'],'diagonal')
                    spreads.append(None if diagonal is None else max(diagonal)-min(diagonal))
                    out.append(obs['output_events'])
                    for n,f in enumerate(fronts):
                        detail.append([span,mode,i,('frozen','plastic')[j],dec['attempts'][j],point['purpose'],
                            n+1,point['delay_grid_ticks'][n],len(f),*f,*([None]*(5-len(f))),
                            None if diagonal is None else diagonal[n],obs['output_events'],point['tree_sha256']])
                need(spreads==t['spread_ticks'] and out==t['output_counts'],'contrast')
                summary.append(row+delta+spreads+out)
                last=summary[-1]
            if mode=='teacher':
                r=prior[span]
                need([str(n) if n is not None else '' for n in [last[2],*last[5:11]]]==
                     [r[k] for k in ('ordinal','delta1','delta2','delta3','delta4','frozen_ticks','plastic_ticks')],'ledger_crosscheck')
        need(len(summary)==37 and len(detail)==233,'all_six_points')
        tables=dict(inputs=inputs,comparisons=summary,paths=detail,static=static)
        OUT.mkdir(exist_ok=False)
        (OUT/'Tables').mkdir()
        for name,table in tables.items():
            header,*rows=table
            need(all(len(x)==len(header) for x in rows),'width')
            with (OUT/f'Tables/{name}.csv').open('x',encoding='utf-8-sig',newline='') as stream:
                writer=csv.writer(stream)
                writer.writerow(header)
                writer.writerows(rows)
        support.save(OUT/'Sources.json',dict(records=refs,root=own['root_commit'],bin=own['bin_commit']))
        done=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-B',str(ctx.entry),'--plot'],
             capture_output=True,timeout=180,creationflags=0x08000000)
        need(done.returncode==0,done.stderr[:1600].decode(errors='replace'))
        (OUT/'Report.ru.md').write_text("""# Какие импульсы сближаются при локальном обучении

## Время прихода четырёх событий

На рисунке 1 показаны измеренные моменты появления импульсов на окончаниях
четырёх аксонных ветвей при длительности входного паттерна 25 мс. Сравниваются
два опыта с внешним учителем в окне 124. Начальные задержки одинаковы
в обоих опытах и равны 5, 7, 11 и 2 мс. На каждом пути сохраняется вся пачка.
На первом пути нужно совместить с остальными первый фронт, на втором второй,
на третьем третий, на четвёртом четвёртый. Эти фронты отмечены кружками.

![Фронты при 25 мс](fronts.png)

Рисунок 1 — Приход импульсов без изменения задержек и при локальной пластичности

Размах выбранных фронтов уменьшился с 30,40 до 26,75 мс. Изменения задержек
первых трёх путей относительно контроля составили −2, −4 и −8 мс.
Поздние события на разных ветвях сблизились, но нужный первый фронт по-прежнему
приходит намного раньше остальных. В этом окне получатель молчит в обоих опытах.

## Влияние длительности

На рисунке 2 показано, на сколько миллисекунд размах выбранных фронтов
в опыте с пластичностью меньше размаха в контроле для того же номера окна.
Номера указывают порядок окон, включая служебные предъявления. Между
проверенными точками ход обучения не восстанавливался.

![Изменение размаха в парных окнах](gain.png)

Рисунок 2 — Уменьшение размаха относительно контроля с неизменными задержками

На 100 и 480 мс окно 124 не сохранилось. На 50 мс уже в первом окне
обоих опытов каждый путь передал пять импульсов. Какой из них считать
дополнительным, по одному порядковому номеру установить нельзя.
Поэтому в этой паре не вычисляли размах. В опытах на 25 мс с обратной
связью от получателя исходные задержки равны 2 мс на каждом пути.
Размах составил 27,75 мс в обоих условиях во всех шести выбранных окнах.
При разных исходных задержках сравнение с внешним учителем не позволяет
выделить чистый эффект источника обратной связи.

## Что означают расчётные поправки

На рисунке 3 показан расчёт по локальному правилу с учителем при условии,
что нужные фронты уже совмещены. Для каждой длительности использовано
соответствующее время доставки сигнала обратной связи. По вертикали
отложена непрерывная поправка до округления и применения ограничений.

![Расчётные сигналы для трёх регулируемых путей](static.png)

Рисунок 3 — Поправки при точном совмещении выбранных фронтов

Все двенадцать величин отрицательны. При данных условиях даже совмещение
нужных фронтов оставляет направленный сигнал изменения задержек.
По расчётной поправке нельзя судить, произойдёт ли фактическое изменение
параметра. Четвёртая ветвь служит опорной.

## Данные

В [таблице входов](Tables/inputs.csv) приведены целевые последовательности
для одного и двух получателей. Частота 20 кГц, один такт равен 0,05 мс.
[Парные сравнения](Tables/comparisons.csv) содержат разности задержек
между опытом с пластичностью и контролем. Пустые поля не означают нулей.
В [таблице путей](Tables/paths.csv) приведены номера тактов всех фронтов.
Число ответов получателя относится ко всему окну и повторено для каждой
ветви. Его нельзя складывать по четырём строкам.
[Расчётные поправки](Tables/static.csv) отделены от измерений.
Данные о прохождении четырёх или пяти событий характеризуют указанные
окна. По ним не оценивалось качество классификации.
""",encoding='utf-8')
        members={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        need(len(members)==9 and sum(x['bytes'] for x in members.values())<=P['maximum_output_bytes'] and
             all(support.ref(r['path'])==r for r in refs),'complete_release')
        ctx.declaration()
        v.update(complete=True,rows={k:len(table)-1 for k,table in tables.items()},
            manifest=support.save(OUT/'manifest.json',dict(files=members,post_hoc=True,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-13-P8-pairs852')))
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1



def plot():
    os.environ['MPLCONFIGDIR']=str(ctx.out/'mpl852')
    import matplotlib
    need(matplotlib.__version__=='3.10.7','renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    def rows(name):
        with (OUT/f'Tables/{name}.csv').open(encoding='utf-8-sig',newline='') as stream:
            return list(csv.DictReader(stream))
    a=rows('paths');b=rows('comparisons');c=rows('static')
    navy='#173452';teal='#007770';red='#b94721'
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
        'axes.edgecolor':'#718196','axes.labelcolor':navy,'text.color':navy,'xtick.color':navy,'ytick.color':navy})
    def save(fig,name):
        fig.savefig(OUT/(name+'.png'),dpi=200,bbox_inches='tight',pad_inches=.14)
        plt.close(fig)
    fig,axes=plt.subplots(2,1,figsize=(8,4.7),sharex=True,layout='constrained')
    for ax,condition,title in zip(axes,['frozen','plastic'],['Без пластичности','С пластичностью']):
        for r in a:
            if [r[k] for k in ('span_ms','feedback','ordinal','condition')]!=['25','teacher','124',condition]:continue
            y=int(r['path'])
            ax.scatter([int(r['t'+str(i)])/20 for i in range(1,5)],[y]*4,marker='|',s=270,lw=2.3,color=navy)
            ax.scatter([int(r['selected_tick'])/20],[y],s=185,facecolor='none',edgecolor=red,lw=1.8)
        ax.set(yticks=[1,2,3,4],ylabel='Путь',ylim=(4.6,.4),xlim=(0,45))
        ax.set_title(title,loc='left',size=11,weight='bold')
        ax.grid(axis='x',alpha=.2)
    axes[-1].set_xlabel('Время от начала окна, мс')
    save(fig,'fronts')
    fig,axes=plt.subplots(2,2,figsize=(8,4.9),sharex=True,sharey=True,layout='constrained')
    for ax,span in zip(axes.flat,[25,100,200,480]):
        points=[r for r in b if r['span_ms']==str(span) and r['feedback']=='teacher']
        for j,r in enumerate(points):
            if r['plastic']=='read':
                y=(int(r['spread_frozen_ticks'])-int(r['spread_plastic_ticks']))/20
                ax.scatter(j,y,s=44,color=teal)
            else:ax.text(j,4,'нет\nокна',ha='center',va='center',size=9,color='#626e80')
        ax.set_xticks(range(6),[q['ordinal'] for q in points])
        ax.set(xlim=(-.5,5.5),ylim=(-.8,10.5),yticks=[0,2,4,6,8,10])
        ax.set_title(str(span)+' мс',loc='left',weight='bold',size=11)
        ax.grid(axis='y',alpha=.2)
        ax.tick_params(labelbottom=True)
    fig.supxlabel('Номер окна',fontsize=11)
    fig.supylabel('Уменьшение размаха, мс',fontsize=11)
    save(fig,'gain')
    fig,ax=plt.subplots(figsize=(8,3.8),layout='constrained')
    for j,color in enumerate([navy,teal,red]):
        vals=[float(r['signal_ticks']) for r in c if int(r['path'])==j+1]
        ax.bar([i+(j-1)*.24 for i in range(4)],vals,width=.22,color=color,label='Путь '+str(j+1))
    ax.set_xticks(range(4),['25','100','200','480'])
    ax.set(xlabel='Длительность паттерна, мс',ylabel='Расчётная поправка, такты',ylim=(-150,0))
    ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
    ax.legend(ncol=3,loc='lower right',frameon=False)
    save(fig,'static')


if __name__=='__main__':
    if sys.argv[1:]==['--plot']:plot()
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
