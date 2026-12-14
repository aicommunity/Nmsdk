"""Clarify the common axonal segment in illustration 835 without modifying measurements."""
from pathlib import Path
import shutil,sys,os,subprocess,traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer837-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_stem837' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'report_only')
ctx=support.PeerControl(837,Path(__file__),P,source_files=4)
OUT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-stem837-scientific-01')
OLD=OUT.parent/'p8-teacher835-scientific-01'
BEFORE="""У обычного генератора импульсов (`NPulseGeneratorTransit`) один выход.
За общим сегментом аксона (`NAxoneChain`) идут четыре ветви
(`NAxoneChainAndDelay`). В каждой три сегмента и две задержки между
ними."""
AFTER="""**Общий сегмент аксона** — это участок аксона источника до разветвления.
Он общий для всех четырёх путей. Генератор (`NPulseGeneratorTransit`)
задаёт моменты входных импульсов. Сначала вся пачка проходит через один
сегмент (`NAxoneSegment` в составе `NAxoneChain`). Затем сигнал с его
выхода одновременно поступает на входы четырёх ветвей.

Зачем нужен этот участок, если сигнал можно подать с генератора сразу
на четыре входа? В опыте моделируется аксон с общим стволом. Сегмент
воспроизводит импульс с собственной динамикой, поэтому форма и время
его выхода могут отличаться от сигнала генератора. Это изменение видят
все четыре ветви. Для простого копирования сигнала сегмент не нужен,
но прямое подключение к генератору изменило бы исследуемую модель.

**Тренер не меняет общий сегмент.** Для синхронизации он настраивает
задержки после разветвления. Каждая ветвь (`NAxoneChainAndDelay`)
содержит три сегмента и две задержки между ними."""


def worker():
    v=dict(complete=False,models_executed=False)
    try:
        own,_=ctx.declaration()
        need(support.record(OLD/'manifest.json')['sha256']==P['manifest835'],'prior')
        m=support.read(OLD/'manifest.json')
        changed={'Report.ru.md','Figures/circuit.png','Figures/circuit.svg','Figures/circuit.pdf'}
        OUT.mkdir(exist_ok=False)
        for name,h in m['files'].items():
            need(support.record(OLD/name)==h,'original')
            (OUT/name).parent.mkdir(exist_ok=True)
            if name not in changed:shutil.copyfile(OLD/name,OUT/name)
        body=(OLD/'Report.ru.md').read_text(encoding='utf-8')
        need(body.count(BEFORE)==1,'unique')
        (OUT/'Report.ru.md').write_text(body.replace(BEFORE,AFTER),encoding='utf-8')
        done=subprocess.run([r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe','-B',str(ctx.entry),'--plot'],
           capture_output=True,timeout=180,creationflags=0x08000000)
        need(done.returncode==0,done.stderr[:1600].decode(errors='replace'))
        files={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        need(files.keys()==m['files'].keys() and sum(r['bytes'] for r in files.values())<P['maximum_output_bytes'],'members')
        need({n for n,h in files.items() if h!=m['files'][n]}==changed,'limited_revision')
        need(all(support.record(OLD/n)==h for n,h in m['files'].items()),'old_unchanged')
        ctx.declaration()
        v.update(complete=True,manifest=support.save(OUT/'manifest.json',dict(files=files,destination=m['destination'],
            previous_sha256=P['manifest835'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],post_hoc=True)))
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


def plot():
    os.environ['MPLCONFIGDIR']=str(ctx.out/'mpl837')
    import matplotlib
    need(matplotlib.__version__=='3.10.7','renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch,Polygon
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'pdf.fonttype':42,'axes.spines.top':False,
        'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':'#ccd7de','xtick.color':'#3e566a',
        'ytick.color':'#3e566a','axes.labelcolor':'#294459','svg.hashsalt':'teacher837'})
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
    box(1,29,23,9,'Общий сегмент\nаксона',size=10.5,bold=True)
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


if __name__=='__main__':
    if sys.argv[1:]==['--plot']:plot()
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
