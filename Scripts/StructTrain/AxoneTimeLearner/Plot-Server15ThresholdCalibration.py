"""Plot independently audited actual LT input, comparator potential, events and frozen replay."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import socket
import sys
import traceback

DEFAULT='SharedMeasuredProposalNeedsActualSpikesAndFreshFullConfirmation'
INTEGRATED='IntegratedComparatorIsNotReplacedByItsRawInput'
NOGAP='RestrictedHighThresholdKeepsNoMeasuredGapAsAnHonestOutcome'
BUDGET='ReservesTheCompleteCandidateAndConfirmationInsideItsOwnBudget'
SPECS=(
    (DEFAULT,'default_target','Пороговая зона без интегратора: целевой паттерн',
        (('calibration-probe0','Характеризация'),('calibration-probe3','Фактический кандидат'),('calibration-probe6','Свежая проверка'))),
    (INTEGRATED,'integrated_target','Интегрирующая пороговая зона: целевой паттерн',
        (('calibration-probe0','Характеризация'),('calibration-probe3','Фактический кандидат'),('calibration-probe6','Свежая проверка'))),
    (NOGAP,'no_gap','Ограничение порога [1,1]: допустимого промежутка нет',
        (('calibration-probe0','Цель [10,80] мс'),('calibration-probe1','Отрицательный [10,40] мс'),('calibration-probe2','Отрицательный [10,120] мс'))),
    (BUDGET,'budget','Бюджет три: порог не применён, две полные матрицы не зарезервированы',
        (('calibration-probe0','Цель [10,80] мс'),('calibration-probe1','Отрицательный [10,40] мс'),('calibration-probe2','Отрицательный [10,120] мс'))),
    (DEFAULT,'fresh_matrix','Свежая полная матрица подтверждения при фиксированном пороге',
        (('calibration-probe6','Цель [10,80] мс'),('calibration-probe7','Отрицательный [10,40] мс'),('calibration-probe8','Отрицательный [10,120] мс'))),
    (DEFAULT,'independent','Новые отрицательные интервалы и номинальный повтор цели',
        (('heldout_before_test_target','Цель [10,80] мс'),('heldout_before_test_foil60','Новый отрицательный [10,60] мс'),
         ('heldout_before_test_foil100','Новый отрицательный [10,100] мс'))),
)

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def capture(folder,stem):
    metadata=folder/(stem+'.json');primary=folder/(stem+'.csv');value=read(metadata);o=value['observation']
    with primary.open(encoding='utf-8',newline='') as stream:rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(stream)]
    require(value['kind']=='axone_calibration_native_capture' and o['valid'] is True and o['complete'] is True and
        len(rows)==len(o['samples'])==601 and all(all(math.isfinite(v) for v in r.values()) and r['tick']==i and
        abs(r['time']-o['begin']-i/2000)<=1e-12 and r['lt_decision']==o['samples'][i]['lt_potential'] for i,r in enumerate(rows)),
        'calibration_plot_incomplete_primary')
    return {'stem':stem,'rows':rows,'metadata':value,'csv_sha256':sha(primary),'metadata_sha256':sha(metadata)}

def figure(panels,title,full,replay,plt):
    raster=('source','path1','path2','lt_output','neuron_output')
    labels=('Обычный источник','Терминал 1','Терминал 2 (фикс.)','Выход LT-зоны','Выход нейрона')
    colors=('#222222','#2878a0','#d97b2b','#9f3030','#734c92')
    soma_values=[];zone_values=[]
    for panel in panels:
        soma_values.extend(r[k] for r in panel['rows'] for k in ('soma1','soma2'))
        zone_values.extend(r[k] for r in panel['rows'] for k in ('lt_input','lt_decision'))
    def limits(values):
        low=min(values);high=max(values);span=max(high-low,1e-8);return low-.08*span,high+.18*span
    soma_limits=limits(soma_values);zone_limits=limits(zone_values)
    # Keep the full reset transient, and also expose the measured positive
    # peaks on common axes. Changing y limits never changes the primary data.
    focused=min(soma_values+zone_values)<-5*max(max(soma_values+zone_values),1e-8)
    row_count=5 if focused else 3
    fig,axes=plt.subplots(row_count,3,figsize=(17,16 if focused else 10.5),layout='constrained',
        gridspec_kw={'height_ratios':[1.6,1.5,1.7]+([1.5,1.7] if focused else [])})
    def positive_limits(values):
        high=max(max(values),1e-8);return -.04*high,1.22*high
    for column,panel in enumerate(panels):
        raw=panel['rows'];metadata=panel['metadata'];o=metadata['observation'];threshold=metadata['threshold']
        times=[1000*(r['time']-o['begin']) for r in raw];anchor=1000*(o['stimulus_times'][-1]-o['begin'])
        for i,(key,color) in enumerate(zip(raster,colors)):
            axes[0,column].step(times,[2*i+r[key] for r in raw],where='post',color=color,lw=1.1)
        axes[0,column].set_yticks([2*i+.5 for i in range(5)],labels,fontsize=8);axes[0,column].set_ylim(9.8,-.4)
        axes[0,column].set_title(panel['label']+f"\nθ={threshold:.6g}; реальных LT-событий: {o['spike_count']}",fontsize=10,pad=10)
        for key,color,style,label in (('soma1','#2878a0','-','Участок сомы 1'),('soma2','#d97b2b','--','Участок сомы 2')):
            axes[1,column].plot(times,[r[key] for r in raw],color=color,ls=style,lw=1.2,label=label)
        axes[1,column].set_ylim(*soma_limits);axes[1,column].set_ylabel('Потенциал сомы, ед. модели',fontsize=9)
        axes[1,column].legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,frameon=False,fontsize=8)
        for key,color,style,label in (('lt_input','#777777','--','Вход LT до интеграции'),('lt_decision','#202020','-','Потенциал компаратора')):
            axes[2,column].plot(times,[r[key] for r in raw],color=color,ls=style,lw=1.3,label=label)
        axes[2,column].set_ylim(*zone_limits);axes[2,column].set_ylabel('Потенциал LT, ед. модели',fontsize=9)
        if zone_limits[0]<=threshold<=zone_limits[1]:axes[2,column].axhline(threshold,color='#a03030',ls=':',lw=1.,label='Фактический порог')
        else:axes[2,column].text(.01,.04,f'Порог θ={threshold:.6g} вне диапазона оси',transform=axes[2,column].transAxes,fontsize=8,color='#963535')
        axes[2,column].legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=1,frameon=False,fontsize=8)
        if focused:
            for source_row,destination,values,label in ((1,3,soma_values,'Сома: положительный масштаб'),
                                                       (2,4,zone_values,'LT: положительный масштаб')):
                ax=axes[destination,column]
                keys=('soma1','soma2') if source_row==1 else ('lt_input','lt_decision')
                for line,key in zip(axes[source_row,column].lines[:2],keys):
                    ax.plot(times,[r[key] for r in raw],color=line.get_color(),ls=line.get_linestyle(),lw=1.2,label=line.get_label())
                low,high=positive_limits(values);ax.set_ylim(low,high)
                if source_row==2 and low<=threshold<=high:
                    ax.axhline(threshold,color='#a03030',ls=':',lw=1.,label='Фактический порог')
                ax.set_ylabel(label+'\nед. модели',fontsize=9)
                ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=1 if source_row==2 else 2,frameon=False,fontsize=8)
                if min(r[k] for r in raw for k in keys)<low:
                    ax.text(.01,.04,'Перезарядка ниже оси; полный диапазон выше',transform=ax.transAxes,fontsize=7,color='#963535')
        for row in range(row_count):
            ax=axes[row,column];ax.axvline(anchor,color='#446d44',ls=':',lw=.8)
            ax.set_xlim((0,300) if full else (5,150));ax.grid(axis='x' if row==0 else 'both',alpha=.18)
            ax.set_xlabel('Время от явного сброса, мс',fontsize=9)
    view='полное окно 0–300 мс' if full else 'ранний участок 5–150 мс; поздние события см. в полном окне'
    fig.suptitle(f'Измерительная калибровка аксонной сети: {title}\nM=2; F=2000 Гц; ёмкости 1 нФ; {view}',fontsize=13)
    if replay:note='Все шесть CSV независимой матрицы и холодного повтора побайтно совпали. Это повтор трёх инженерных паттернов, не статистическая оценка.\n'
    elif all(p['metadata']['purpose']=='Characterization' for p in panels):
        note='Показана только исходная полная матрица: кандидат и подтверждение не рассчитывались; порог не менялся.\n'
    elif all(p['metadata']['purpose']=='Confirmation' for p in panels):
        note='Показана отдельная свежая полная матрица подтверждения после фактического испытания кандидата.\n'
    else:note='Характеризация, кандидат и свежая проверка — отдельные полные физические предъявления со своими счётчиками.\n'
    fig.supxlabel(note+'Зелёная вертикаль — последний фактический входной спайк; целевой отклик допускается после него, отрицательный — ни в какой части окна.\n'
        'LT-события получены из реальных историй пороговой зоны. Несколько целевых событий сохраняются; вход LT и компаратор записаны раздельно.',fontsize=9)
    fig.canvas.draw();return fig

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','analysis-pointer','gate-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--analysis-producer-sha256',default='cb3ed1e6b252e72f27c3a775ff7713c21c1660e44f61a213bd7690203bdd949a')
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'calibration_plot_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('calibration_figures_archive',args.archive_adapter);adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_calibration_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_threshold_calibration_figures','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'png_visual_qa_performed':False,'producer_sha256':sha(Path(__file__)),
        'auxiliary_process_provenance':'not_captured','files':[],'figures':[]}
    try:
        for pointer in (args.analysis_pointer,args.gate_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        ap,gp=read(args.analysis_pointer),read(args.gate_pointer);gate=data/gp['attempt_relative'];analysis=read(data/ap['attempt_relative']/'result.json')
        require(ap['status']['analysis_complete'] is True and analysis['analysis_complete'] is True and
            analysis['kind']=='axone_threshold_calibration_analysis' and analysis['producer_sha256']==
            args.analysis_producer_sha256 and
            analysis['input_manifest_sha256']==gp['manifest']['sha256'] and analysis['calibration_windows']==24 and
            analysis['independent_replay_windows']==6 and len(analysis['rows'])==5 and
            gp['status']['role']=='native' and gp['status']['validity']=='valid' and gp['status']['native_checks_passed'] is True,
            'calibration_plots_require_matching_complete_independent_audit')
        contract=read(gate/'source-protocol.json');require(contract['protocol_id'] in ('P6-threshold-calibration-v1','P6-threshold-calibration-v2','P6-threshold-calibration-v3') and len(contract['expected_test_ids'])==63,
            'calibration_plot_protocol_changed')
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache'/'matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_calibration_renderer_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
        for name,short,title,columns in SPECS:
            folder=gate/'native-gate/native/AxoneManagedTraining'/name;checked=next(r for r in analysis['rows'] if r['case']==name)
            require(sha(folder/'calibration.json')==checked['report_sha256'],'calibration_plot_report_changed')
            panels=[{**capture(folder,stem),'label':label} for stem,label in columns]
            replay=short=='independent'
            if replay:
                require(checked['all_six_heldout_csv_bytes_checked'] is True and all((folder/(stem+'.csv')).read_bytes()==
                    (folder/(stem.replace('heldout_before_','heldout_after_')+'.csv')).read_bytes() for stem,_ in columns),
                    'calibration_plot_cold_replay_bytes_changed')
            for full in (True,False):
                fig=figure(panels,title,full,replay,plt);stem='calibration_'+short+('_full' if full else '_zoom')
                for extension in ('png','svg'):
                    path=output/(stem+'.'+extension);fig.savefig(path,dpi=200,bbox_inches='tight',facecolor='white')
                    result['files'].append({'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
                plt.close(fig)
            result['figures'].append({'case':name,'name':short,'state':checked['state'],
                'primary_records':[{k:p[k] for k in ('stem','csv_sha256','metadata_sha256')} for p in panels]})
        require(len(result['files'])==24,'calibration_figure_inventory')
        require(len(result['files'])==24 and sum(f['name'].endswith('.png') for f in result['files'])==12,'calibration_figure_inventory_incomplete')
        result.update(analysis_complete=True,analysis_manifest_sha256=ap['manifest']['sha256'],gate_manifest_sha256=gp['manifest']['sha256'],
            renderer={'python':sys.version,'executable':sys.executable,'matplotlib':matplotlib.__version__,'backend':matplotlib.get_backend()},
            scope='Six engineering views, each full and zoom: default/integrated target phases, no-gap and budget controls, fresh full confirmation, held-out/cold replay. No raw-data model rerun, statistical sensitivity, certificate transfer or main P6 acceptance. Twelve PNGs require actual visual inspection.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'files':len(result['files']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
