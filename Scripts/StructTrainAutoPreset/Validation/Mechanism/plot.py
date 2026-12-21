from analyze import dst,root,rows,csv,keys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'text.color':'#122e45','axes.labelcolor':'#122e45','xtick.color':'#29445a','ytick.color':'#29445a','font.size':10})
colors=['#195274','#cf701c','#008269']
def read(file):
    with (dst/file).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
r=read('runs.csv')
p=read('path22.csv')
def setup(title):
    fig,ax=plt.subplots(2,1,figsize=(10,6))
    fig.subplots_adjust(hspace=.48,top=.81,bottom=.09,left=.08,right=.975)
    fig.text(.08,.929,title,fontsize=15,fontweight='bold')
    for a in ax:
        a.spines[:].set_visible(False)
        a.tick_params(length=0,pad=5)
        a.grid(axis='y',color='#d9e3eb',linewidth=.7)
        a.set_axisbelow(True)
    return fig,ax
def legend(f,a):
    h,t=a.get_legend_handles_labels()
    f.legend(h,t,loc='upper left',bbox_to_anchor=(.067,.909),ncol=3,frameon=False)
f,ax=setup('№ 22   /   Третий вход определяет время обучения вместе с четвёртым')
for a,col,title in zip(ax,['D','S'],['Длина дендрита, сегменты','Число синапсов']):
    for i,(m,label) in enumerate(zip(['A','D','DS'],['С нуля','Только длины','Длины и число синапсов'])):
        data=[v for v in p if v['variant']==m]
        x=[int(v['iteration']) for v in data]
        y=[float(v[col]) for v in data]
        a.step(x,y,where='post',color=colors[i],lw=2,ls=['-','--',':'][i],label=label)
        a.scatter(x[-1],y[-1],s=20,color=colors[i])
    a.set_title(title,loc='left',fontweight='bold',fontsize=11)
    a.set_xticks([1,4,8,12,16,20,22,26,30,34])
    a.set_xlim(.7,34.4)
    a.set_ylim(0,23 if col=='D' else 34)
ax[1].set_xlabel('Итерация')
legend(f,ax[0]);f.savefig(dst/'trajectory.png',dpi=150)
f,ax=setup('Один сегмент   /   Влияние формы синаптической проводимости')
for i,(mode,label) in enumerate([('square','Прямоугольная проводимость'),('unit','Проводимость NPSynapseBio')]):
    d=root/('22-B-'+mode)
    ch=rows(d/'channel.csv')[:1333]
    s=rows(d/'segment.csv')
    x=[(v[0]-289)*.5 for v in s]
    ax[0].step(x,[v[2]*86e6 for v in ch],where='post',color=colors[i],label=label,lw=2)
    ax[1].plot(x,[v[2]*1000 for v in s],color=colors[i],lw=2)
    ax[1].plot(x,[v[3]*1000 for v in s],color=colors[i],lw=2,ls='--')
for a,title in zip(ax,['Проводимость в долях 1 / 86 МОм','Потенциал × 1000     Сплошная линия — сегмент, пунктир — сома']):
    a.set_title(title,loc='left',fontweight='bold',fontsize=11)
    a.set_xlim(-2,55)
ax[1].set_xlabel('Время от первого отсчёта импульса, мс')
legend(f,ax[0]);f.savefig(dst/'channel.png',dpi=150)
f,ax=setup('Совместная начальная настройка на 13 паттернах Iris')
for i,(mode,label) in enumerate([('A','С нуля'),('DS','Первый 86 МОм, далее 1 ГОм'),('DSstrong','Все начальные по 86 МОм')]):
    data=[v for v in r if v['variant']==mode]
    for a,field,scale in zip(ax,['train_s','rel_error'],[1,100]):
        a.bar([j+.25*(i-1) for j in range(len(data))],[float(v[field])*scale for v in data],.23,color=colors[i],label=label)
for a,title in zip(ax,['Модельное время обучения, с','Максимальная ошибка амплитуды относительно общего эталона, %']):
    a.set_title(title,loc='left',fontweight='bold',fontsize=11)
    a.set_xticks(range(len(keys)),['Сред.' if k=='mean' else k for k in keys])
    a.set_xlim(-.55,len(keys)-.45)
legend(f,ax[0]);f.savefig(dst/'joint.png',dpi=150)
