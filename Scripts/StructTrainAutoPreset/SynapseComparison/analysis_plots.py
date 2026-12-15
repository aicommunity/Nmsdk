"""Training bounds and paired plots, from recorded observations only."""
from verify import restore,tempfile,matrix
from matrix import *
from collect import table,statistics
from metrics import rows
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

colors=['#236595','#d08220','#05836f']
def compute(data):
    first={(a['scheme'],a['key'],a['mode']):a for a in data if a['rep']==1}
    bounds=[]
    for (l,k,m),a in first.items():
        if m=='B':continue
        X=trace(folder(l,k,m,1))
        assert len(X)==a['iterations']
        record=dict(scheme=l,key=k,mode=m,it=len(X))
        for field in ['S','D']:
            path=[x[field] for x in X]+[a['final'][field]]
            assert path[0]==a['initial'][field]
            step=[[y-x for x,y in zip(v,w)] for v,w in zip(path,path[1:])]
            assert max(abs(x) for v in step for x in v)<=1,(l,k,m,field)
            record[field+'_bound']=max(abs(x-y) for x,y in zip(path[0],path[-1]))
            record[field+'_moves']=sum(abs(x) for v in step for x in v)
            record[field+'_last']=max([i+1 for i,v in enumerate(step) if any(v)]+[0])
        record['bound']=max(record['S_bound'],record['D_bound'])
        record['remaining']=len(X)-record['bound']
        bounds.append(record)
    table('bounds.csv',bounds)
    return first

def draw(first):
    names=['С нуля','Только расчёт','С дообучением']
    fig,axs=plt.subplots(3,2,figsize=(14,10),sharex=True)
    for col,l in enumerate(labels):
        axs[0,col].set_title(['Все синапсы по 86 МОм','Первый 86 МОм, последующие 1 ГОм'][col],fontsize=14,pad=14)
        for row,(field,name) in enumerate([('train_s','Обучение, с'),('max_ms','Макс. сдвиг, мс'),('relmax','Макс. ошибка амплитуды, %')]):
            ax=axs[row,col]
            for i,m in enumerate('ABC'):
                if not row and m=='B':continue
                series=[first[l,k,m][field]*(100 if row==2 else 1) for k in keys]
                ax.bar([j+.26*(i-1) for j in range(len(keys))],series,color=colors[i],width=.25,label=names[i])
            if not col:ax.set_ylabel(name)
            ax.grid(axis='y',alpha=.18)
            ax.set_axisbelow(True)
            ax.set_xticks(range(len(keys)),['ср.' if k=='mean' else k for k in keys])
            if row==2:ax.set_yscale('log')
    for ax,bx in axs:
        limits=[a.get_ylim() for a in [ax,bx]]
        for x in (ax,bx):x.set_ylim(min(u[0] for u in limits),max(u[1] for u in limits))
    fig.legend(*axs[1,0].get_legend_handles_labels(),loc='upper center',ncol=3,frameon=False)
    fig.tight_layout(rect=(0,0,1,.95))
    fig.savefig(out/'comparison.png',dpi=145)
    plt.close(fig)
    fig,axs=plt.subplots(2,2,figsize=(13,7))
    for col,l in enumerate(labels):
        top,bot=axs[:,col]
        top.set_title(['№ 22 · одинаковые синапсы','№ 22 · историческое соотношение'][col])
        for i,m in enumerate('ABC'):
            p=folder(l,'22',m,1)
            X=trace(p)
            if X:
                top.step([v['time'] for v in X],[v['S'][0] for v in X],where='post',color=colors[i],label=names[i])
            wave=[v for v in rows(p/'wave.csv') if v[0]==1 and 350<=v[1]<=950]
            bot.plot([v[1]/2 for v in wave],[v[4] for v in wave],color=colors[i],label=names[i],ls='--' if i==2 else '-')
        top.set_xlabel('Модельное время, с')
        bot.set_xlabel('Время в контрольном окне, мс')
        bot.set_ylim(bottom=0)
        for ax in (top,bot):
            ax.grid(alpha=.18)
            ax.legend(frameon=False)
    axs[0,0].set_ylabel('Синапсы первого дендрита')
    axs[1,0].set_ylabel('Суммарный потенциал, В')
    fig.tight_layout()
    fig.savefig(out/'example.png',dpi=145)
    plt.close(fig)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        matrix.work=Path(temp)
        restore(matrix.work,out,False)
        restore(matrix.work/'SynMixed',old,True)
        draw(compute(json.loads((out/'results.json').read_text())))
