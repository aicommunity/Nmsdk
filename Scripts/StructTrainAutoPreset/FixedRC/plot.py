from study import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def read(name):
 with (report/name).open(encoding='utf-8-sig') as h:return list(csv.DictReader(h))
data=read('pairs.csv')
fig,axes=plt.subplots(1,3,figsize=(15,5.4))
modes='A12345'
names=['С нуля','Исходный','Только +1','Только S','+1 и S','Модель']
colors=['#256488','#d98329','#168776','#8852a3','#a23e3e']
ax=axes[0]
eff=[sum(int(x['effective']) for x in data if x['mode']==m) for m in modes]
tail=[sum(int(x['tail']) for x in data if x['mode']==m) for m in modes]
ax.barh(names,eff,label='Эффективные',color=colors[0])
ax.barh(names,tail,left=eff,label='Завершение',color='#bfced8')
for i,(a,b) in enumerate(zip(eff,tail)):ax.text(a+b+3,i,f'{a} + {b}',va='center',fontsize=9)
ax.set_xlim(0,320)
ax.invert_yaxis()
ax.set_title('Итерации за 13 опытов')
ax.legend(loc='lower right',frameon=False)
ax=axes[1]
for n in range(1,6):
 g=[x for x in read('grid.csv') if int(x['S'])==n]
 ax.plot([int(x['D']) for x in g],[float(x['V'])*1000 for x in g],label=f'S = {n}',color=colors[n-1])
ax.axhline(unit*1000,ls='--',color='black',lw=1,label='Эталон')
ax.set_xlabel('Длина дендрита')
ax.set_title('Максимум на соме, мВ')
ax.legend(frameon=False)
ax=axes[2]
for j,h in enumerate([.5,.25,.1,.05,.01]):
 g=[x for x in read('causes.csv') if float(x['h'])==h]
 ax.scatter([int(x['D'])+.08*j for x in g],[float(x['bio_original']) for x in g],s=18,alpha=.7,label=f'{h} мс',color=colors[j])
ax.axhline(0,color='black',lw=.8)
ax.set_title('Сдвиг пика относительно калибровки, мс')
ax.set_xlabel('Исходная расчётная длина')
ax.legend(frameon=False,ncol=2,fontsize=8)
for ax in axes:ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
fig.tight_layout()
fig.savefig(report/'results.png',dpi=155)
