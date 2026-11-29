"""Render audited unchanged physical signals and measured observer costs."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def save(fig,output,stem,plt):
    values=[]
    for extension in ('png','svg'):
        path=output/(stem+'.'+extension);fig.savefig(path,dpi=150,facecolor='white')
        values.append({'path':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
    plt.close(fig);return values

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','analysis-pointer','gate-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','analysis-producer-sha256'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--auxiliary-profile',action='store_true',help='Explicitly render the preliminary single-case relink without accepting the full group.')
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'cost_plot_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('cost_plot_archive',args.archive_adapter);adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_cost_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_native_probe_cost_figures','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'png_visual_qa_performed':False,'producer_sha256':sha(Path(__file__)),'files':[],
        'auxiliary_profile_only':args.auxiliary_profile,'full_thirteen_case_group_accepted':False if args.auxiliary_profile else None}
    try:
        for pointer in (args.analysis_pointer,args.gate_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        ap,gp=read(args.analysis_pointer),read(args.gate_pointer);analysis=read(data/ap['attempt_relative']/'result.json');gate=data/gp['attempt_relative']
        require(ap['status']['analysis_complete'] is True and analysis['analysis_complete'] is True and
            analysis['kind']==('axone_auxiliary_probe_cost_analysis' if args.auxiliary_profile else 'axone_native_probe_cost_analysis') and analysis['producer_sha256']==args.analysis_producer_sha256 and
            analysis['input_manifest_sha256']==gp['manifest']['sha256'] and len(analysis['rows'])==6 and
            analysis['all_six_full_windows_equal_to_accepted_prefix'] is True and gp['status']['native_checks_passed'] is True,
            'matching_complete_cost_audit_required')
        if args.auxiliary_profile:
            native=read(gate/'result.json')
            require(analysis['auxiliary_profile_only'] is True and analysis['full_thirteen_case_group_accepted'] is False and
                native['auxiliary_diagnostic_only'] is True and native['acceptance_build'] is False and native['expected_cases']==1,
                'explicit_auxiliary_cost_scope_required')
        source=gate/'native-gate/native/AxoneManagedPilot/probe_cost/run0.csv'
        require(sha(source)==analysis['rows'][0]['raw_sha256']==analysis['accepted_prefix_sha256'],'cost_plot_primary_changed')
        with source.open(encoding='utf-8',newline='') as stream:rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(stream)]
        require(len(rows)==3001 and rows[0]['time']==0. and abs(rows[-1]['time']-.15)<1e-12,'cost_plot_grid_changed')
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache/matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_cost_renderer_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
        times=[r['time']*1000 for r in rows];colors=plt.cm.tab10.colors
        for name,limits in (('full',(0,150)),('zoom',(0,70))):
            fig,axes=plt.subplots(4,1,figsize=(14,10),sharex=True,gridspec_kw={'height_ratios':[1.5,1.5,1.2,1.]})
            fig.subplots_adjust(left=.09,right=.82,bottom=.11,top=.88,hspace=.22)
            fig.suptitle('Неизменные сигналы при измерении стоимости наблюдения\nИсторическая пачка 25 мс, M=4; 20 кГц, 25 пФ; обучение не выполнялось',fontsize=13,y=.97)
            for index,key in enumerate(('source','path1','path2','path3','path4')):
                axes[0].step(times,[r[key]+1.5*index for r in rows],where='post',color=colors[index],label='Источник' if index==0 else f'Терминаль {index}')
            axes[0].set_yticks([.5+1.5*i for i in range(5)],['И','1','2','3','4']);axes[0].set_ylabel('Импульсы\n(разнесены)')
            for i in range(1,5):axes[1].plot(times,[r[f'soma{i}']*1000 for r in rows],color=colors[i],label=f'Сома {i}')
            axes[1].set_ylabel('Сома, 10⁻³ ед. модели');axes[2].plot(times,[r['lt_input']*1000 for r in rows],color='#252525',label='Фактический LT-вход')
            axes[2].set_ylabel('LT-вход, 10⁻³ ед. модели')
            if min(r['lt_input'] for r in rows)<=1.<=max(r['lt_input'] for r in rows):
                axes[2].axhline(1000.,ls='--',color='#777777',label='Фиксированный порог 1 ед. модели')
            else:axes[2].text(1.015,.72,'Порог 1 ед. модели\nвне диапазона оси',transform=axes[2].transAxes,fontsize=8,va='top')
            axes[3].step(times,[r['neuron_output'] for r in rows],where='post',color='#b2182b',label='Выход нейрона');axes[3].set_ylim(-.1,1.1)
            axes[3].set_ylabel('Выход');axes[3].set_xlabel('Время от начала окна, мс')
            for axis in axes:
                axis.set_xlim(*limits);axis.grid(alpha=.22);axis.legend(loc='upper left',bbox_to_anchor=(1.01,1.),fontsize=8)
                for tick in analysis['rows'][0]['source_ticks']:axis.axvline(tick/20.,color='#888888',alpha=.2,lw=.7)
            fig.text(.09,.035,'Все шесть полных таблиц побайтово совпадают между собой и с префиксом принятого пилота M=4. Показана run0.\n'
                +('Вспомогательная перелинковка одного теста; полная группа 13 не принята.' if args.auxiliary_profile else
                  'На полном окне сохранены 3001 отсчёт и вся пачка на каждом пути; увеличенный вид не заменяет полного окна.'),fontsize=9)
            result['files']+=save(fig,output,'signals_'+name,plt)
        fig,axes=plt.subplots(2,1,figsize=(14,9));fig.subplots_adjust(left=.09,right=.96,bottom=.16,top=.89,hspace=.55)
        fig.suptitle('Измеренные затраты одной физической схемы: три пары окон\nТаймеры выключены / включены; физический расчёт и все проверки сохранены',fontsize=13,y=.97)
        positions=list(range(6));calculate=[r['phase_ms']['calculate_ns'] for r in analysis['rows']];observe=[r['phase_ms']['observe_ns'] for r in analysis['rows']]
        axes[0].bar(positions,calculate,label='Calculate');axes[0].bar(positions,observe,bottom=calculate,label='Observe с записью CSV')
        axes[0].set_xticks(positions,[f'Пара {i//2+1}: '+('без таймеров' if i%2==0 else 'с таймерами') for i in positions],rotation=13,ha='right')
        axes[0].set_ylabel('Сумма за окно, мс');axes[0].legend(loc='lower left',bbox_to_anchor=(0.,1.01),ncol=2,frameon=False);axes[0].grid(axis='y',alpha=.2)
        timed=[r for r in analysis['rows'] if r['timers_enabled']];bottom=[0.,0.,0.]
        for key,label in (('context_ns','Контекст и lifecycle'),('tree_revision_ns','Ревизия дерева'),
            ('receiver_revision_ns','Ревизия получателя'),('pattern_ns','Паттерн и источник')):
            values=[r['check_ms'][key] for r in timed];axes[1].bar(range(3),values,bottom=bottom,label=label);bottom=[a+b for a,b in zip(bottom,values)]
        axes[1].set_xticks(range(3),['Пара 1','Пара 2','Пара 3']);axes[1].set_ylabel('Проверки Observe + Finish, мс');axes[1].grid(axis='y',alpha=.2);axes[1].legend(loc='lower left',bbox_to_anchor=(0.,1.01),ncol=2,fontsize=8,frameon=False)
        counters=timed[0]['counters']
        fig.text(.09,.035,f"Check в каждом измеренном окне: {counters['checks']}. Первое измеренное окно: полных чтений дерева {counters['tree_full_reads']}, получателя {counters['receiver_full_reads']}.\n"
            +('Вспомогательная перелинковка одного теста; полная группа 13 не принята. Это профиль до оптимизации.' if args.auxiliary_profile else
              'Три пары одной схемы измеряют вариацию времени. Это не независимые обучения и не результат ещё не выполненной оптимизации.'),fontsize=9)
        result['files']+=save(fig,output,'measured_cost',plt)
        require(len(result['files'])==6 and sum(f['path'].endswith('.png') for f in result['files'])==3,'cost_figure_inventory_incomplete')
        result.update(analysis_complete=True,analysis_manifest_sha256=ap['manifest']['sha256'],gate_manifest_sha256=gp['manifest']['sha256'],
            source_csv_sha256=sha(source),renderer_version=matplotlib.__version__,png_count=3,actual_png_review_required=True)
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'files':len(result['files']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
