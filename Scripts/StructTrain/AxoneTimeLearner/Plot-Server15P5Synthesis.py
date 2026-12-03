"""Render the complete retained P5 matrix; no model, tuning or classification."""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
import p5_synthesis as p

LABELS=['Управляемый подбор','Учитель: пластичность включена','Учитель: пластичность выключена',
        'Активность получателя: пластичность включена','Активность получателя: пластичность выключена']
COLORS=['#2468a2','#cf6b24','#777777','#348544','#8b55a1']
MARKERS=['o','s','^','D','x']
INITIAL={'uniform':'Однородные начальные задержки','hetero':'Неоднородные начальные задержки'}


def figures(data,plt):
    rows={r['id']:r for r in data['rows']}
    def row(span,state,variant):return rows[f'span{span}_{state}_{variant}']
    fig,axes=plt.subplots(2,2,figsize=(14,9),layout='constrained')
    for i,state in enumerate(p.STATES):
        for j,(key,label,tolerance) in enumerate([('timing_interval_max_ms','Максимальная временная ошибка, мс',.1),
                ('amplitude_error_max_percent','Максимальная ошибка амплитуды, %',1.)]):
            ax=axes[i,j]
            for k,method in enumerate(p.METHODS):
                ax.scatter([n+(k-2)*.12 for n in range(5)],[row(s,state,method)[key] for s in p.SPANS],
                    s=48,marker=MARKERS[k],color=COLORS[k],label=LABELS[k],zorder=3)
            ax.axhline(tolerance,color='#b52d36',ls='--',lw=1,label='Заданный допуск' if i==0 and j==0 else None)
            maximum=max(row(s,state,m)[key] for s in p.SPANS for m in p.METHODS)
            ax.set_yscale('symlog',linthresh=tolerance)
            ax.set_ylim(-tolerance*.1,max(1.35*maximum,1.3*tolerance))
            ax.set_xticks(range(5),[str(s) for s in p.SPANS]);ax.set_xlabel('Длительность паттерна, мс');ax.set_ylabel(label)
            ax.set_title(INITIAL[state]);ax.grid(alpha=.22)
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='outside lower center',ncols=2,frameon=False,fontsize=9)
    fig.suptitle('Свежая итоговая проверка всех 50 условий P5\nВременная ошибка учитывает края плато; амплитуда сравнивается с исходным эталоном',fontsize=13)
    yield 'p5_final_errors',fig

    fig,axes=plt.subplots(2,5,figsize=(16,7.5),sharey='col',layout='constrained')
    for i,state in enumerate(p.STATES):
        for j,span in enumerate(p.SPANS):
            ax=axes[i,j];control=row(span,state,'teacher_frozen')['final_ticks']
            p.need(all(row(span,state,m)['final_ticks']==control for m in ['activity_plastic','activity_frozen']),
                'three_controls_do_not_overlap')
            for method,label,color,marker,style in [('managed','Управляемый подбор',COLORS[0],'o','-'),
                    ('teacher_plastic','Учитель: пластичность включена',COLORS[1],'s','--'),
                    ('teacher_frozen','Три совпавших контроля',COLORS[2],'^',':')]:
                ax.plot(range(1,5),[v*.05 for v in row(span,state,method)['final_ticks']],marker=marker,
                    color=color,ls=style,lw=1.2,label=label)
            ax.set_xticks(range(1,5),['1','2','3','4*']);ax.set_xlabel('Путь');ax.set_title(str(span)+' мс');ax.grid(alpha=.22)
            if j==0:ax.set_ylabel(('Однородные' if i==0 else 'Неоднородные')+'\nЗадержка, мс')
    handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='outside lower center',ncols=3,frameon=False,fontsize=9)
    fig.suptitle('Фактические конечные задержки четырёх аксонных путей\n4* — неизменяемый опорный путь; три контроля показаны общей линией только при совпадении всех значений',fontsize=13)
    yield 'p5_final_delays',fig

    fig,axes=plt.subplots(1,3,figsize=(15,7.5),layout='constrained');methods=p.METHODS[1:]
    names=['Учитель\nвкл.','Учитель\nвыкл.','Активность\nвкл.','Активность\nвыкл.']
    ordered=[(s,state) for s in p.SPANS for state in p.STATES]
    for ax,key,title in zip(axes,['feedback_edges_per_path','proposed_nonzero_update_windows','actual_delay_change_windows'],
            ['Доставленные обратные фронты\nна один терминальный вход','Предъявления с ненулевым\nпредложением изменения','Предъявления с фактическим\nизменением задержек']):
        values=[]
        for s,state in ordered:
            line=[]
            for m in methods:
                value=row(s,state,m)[key]
                if key=='feedback_edges_per_path':
                    p.need(len(set(value))==1,'feedback_path_counts_differ');value=value[0]
                line.append(value)
            values.append(line)
        image=ax.imshow(values,cmap='Blues',vmin=0,vmax=120,aspect='auto')
        for i,line in enumerate(values):
            for j,value in enumerate(line):ax.text(j,i,str(value),ha='center',va='center',color='white' if value>65 else '#202020',fontsize=10)
        ax.set_xticks(range(4),names,fontsize=9);ax.set_yticks(range(10),[f"{s} мс / "+('одн.' if state=='uniform' else 'неодн.') for s,state in ordered])
        ax.set_title(title,fontsize=11)
    fig.colorbar(image,ax=axes,shrink=.65,label='Число за 120 обучающих предъявлений')
    fig.suptitle('События, предложения и применение локальной пластичности: все 40 условий\nКопии общего обратного сигнала на четырёх путях не суммируются как независимые события',fontsize=13)
    yield 'p5_local_mechanisms',fig


def main():
    a=argparse.ArgumentParser(description=__doc__)
    for name in ['dataset','site-packages','output']:a.add_argument('--'+name,type=Path,required=True)
    a.add_argument('--dataset-sha256',required=True);args=a.parse_args();sys.dont_write_bytecode=True
    p.need(socket.gethostname().upper()=='AQUA3060','server15_only')
    p.need(args.site_packages.resolve(strict=True)==Path(r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Lib\site-packages'),
        'declared_plot_environment')
    raw=args.dataset.read_bytes();p.need(p.sha(raw)==args.dataset_sha256,'immutable_dataset');data=json.loads(raw);p.validate_rows(data['rows'])
    out=args.output.resolve();p.need(out.is_relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Experiments')) and not out.exists(),'fresh_figure_output');out.mkdir()
    result=dict(kind='axone_p5_synthesis_figures',schema_version=1,analysis_complete=False,models_executed=False,
        classification_evaluated=False,raw_waveform_samples_reaudited=0,png_visual_qa_performed=False,files=[])
    try:
        sys.path.insert(0,str(args.site_packages));os.environ['MPLCONFIGDIR']=str(out/'matplotlib-cache')
        for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
        import matplotlib,numpy,PIL
        p.need((matplotlib.__version__,numpy.__version__,PIL.__version__)==('3.10.7','2.5.5','13.0.0'),'pinned_renderer_versions')
        matplotlib.use('Agg');import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
        for name,fig in figures(data,plt):
            for ext in ['png','svg']:
                path=out/(name+'.'+ext);fig.savefig(path,dpi=180,facecolor='white')
                result['files'].append(dict(name=path.name,bytes=path.stat().st_size,sha256=p.sha(path.read_bytes())))
            plt.close(fig)
        p.need(len(result['files'])==6,'six_complete_figure_files')
        result.update(analysis_complete=True,dataset_sha256=args.dataset_sha256,counts=data['counts'],
            renderer=dict(python=sys.version,matplotlib=matplotlib.__version__,numpy=numpy.__version__,pillow=PIL.__version__),
            scope='All retained P5 conditions; selected original initial/final metadata and prior journal decomposition. No new Train, Cal or Test.')
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_bytes(p.encoded(result));print(json.dumps({k:result.get(k) for k in ['analysis_complete','error']}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
