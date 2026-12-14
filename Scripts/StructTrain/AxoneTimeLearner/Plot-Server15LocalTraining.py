"""Plot audited physical local-learning signals, measured local proposals and actual batch delays."""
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

CASES=[
    ('PhysicalTeacherUpdatesOnlyThePrivateNonreferenceDelay','teacher','Внешний физический учитель'),
    ('FrozenPlasticityRetainsPhysicalDelaysDespiteMeasuredLocalProposals','frozen','Пластичность выключена'),
    ('ReceiverActivityModeKeepsSilenceWithoutInventingATeacher','self_silent','Собственная обратная связь: молчание'),
    ('IdenticalPlasticPathsRemainIdenticalWithACommonDeliveredTeacher','symmetric','Одинаковые пути и общий обратный канал'),
    ('FrozenManuallyAlignedControlNeedsItsOwnFreshFinalVerification','aligned_control','Заранее выровненный замороженный контроль'),
]
STATES={'Exact':'в допусках свежей проверки','OutsideTolerance':'вне допусков свежей проверки',
    'MissingInitialReference':'нет полного исходного эталона','InvalidObservation':'недостоверная итоговая диагностика'}
COLORS=('#2878a0','#dc7b2c','#38814a');STYLES=('-','--','-.')
def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def capture(folder,index,checked):
    primary=folder/f'probe{index}.csv';metadata=primary.with_suffix('.json');record=checked['trials'][index]
    require(sha(primary)==record['primary_sha256'] and sha(metadata)==record['metadata_sha256'],'local_plot_primary_changed')
    with primary.open(encoding='utf-8',newline='') as stream:
        rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(stream)]
    require(len(rows)==601 and all(all(math.isfinite(v) for v in row.values()) and row['tick']==i and
        abs(row['time']-i/2000)<=1e-12 for i,row in enumerate(rows)),'local_plot_incomplete_or_nonfinite_window')
    value=read(metadata);require(value['capture_complete'] is True and value['packet_preserved'] is True,'local_plot_incomplete_physics')
    return {'index':index,'rows':rows,'metadata':value,'primary_sha256':sha(primary),'metadata_sha256':sha(metadata)}

def impulses(axis,rows,columns,labels,colors):
    times=[1000*r['time'] for r in rows]
    for i,(column,color) in enumerate(zip(columns,colors)):
        axis.step(times,[2*i+r[column] for r in rows],where='post',color=color,lw=1.1)
    axis.set_yticks([2*i+.5 for i in range(len(columns))],labels,fontsize=8)
    axis.set_ylim(2*len(columns)-.3,-.4);axis.grid(axis='x',alpha=.18)

def figure(report,checked,before,after,title,full,plt):
    m=len(report['source_isi_s']);learning=report['declared_learning_presentations'];journal=report['journal']
    edits=report['edit_journal'];local=journal[before['index']];events=local['local_events']
    require(local['purpose']=='LocalPlasticity' and journal[after['index']]['purpose']=='FinalVerification' and len(edits)==learning,
        'local_plot_phase_or_edit_inventory')
    fig,axes=plt.subplots(4,2,figsize=(16,11.5),layout='constrained',gridspec_kw={'height_ratios':[1.5,1.1,2.0,1.5]})
    potential_values=[]
    for column,(data,label) in enumerate(((before,'Первое локальное предъявление: до первой правки'),
                                        (after,'Последняя свежая проверка: после локальной фазы'))):
        rows=data['rows'];times=[1000*r['time'] for r in rows];observation=data['metadata']['evidence']['observation']
        impulses(axes[0,column],rows,['source','feedback_origin',*(f'feedback{i+1}' for i in range(m))],
            ['Обычный источник','Начало обратного пути',*(f'Обратный вход {i+1}' for i in range(m))],['#202020','#8c4a91',*COLORS[:m]])
        axes[0,column].set_title(label,fontsize=11,pad=8)
        impulses(axes[1,column],rows,[*(f'path{i+1}' for i in range(m)),'neuron_output'],
            [*(f'Терминал {i+1}'+(' (фикс.)' if i==m-1 else '') for i in range(m)),'Выход получателя'],[*COLORS[:m],'#af3030'])
        potential=axes[2,column]
        for i in range(m):
            values=[r[f'soma{i+1}'] for r in rows];potential_values+=values
            potential.plot(times,values,color=COLORS[i],ls=STYLES[i],lw=1.3,label=f'Участок сомы {i+1}')
        values=[r['lt_input'] for r in rows];potential_values+=values
        potential.plot(times,values,color='#252525',ls=':',lw=1.4,label='Вход пороговой зоны')
        if observation['valid']:
            for i,peak in enumerate(observation['peaks']):
                potential.scatter([1000*peak['time']],[peak['raw_potential']],s=25,color=COLORS[i],marker=('o','s','^')[i],zorder=4)
        else:potential.text(.01,.97,'Соматическое назначение недостоверно',transform=potential.transAxes,va='top',fontsize=8)
        potential.grid(alpha=.2);potential.set_ylabel('Потенциал, ед. модели',fontsize=9)
        potential.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,frameon=False,fontsize=8)
        for row in range(3):
            axes[row,column].set_xlim((0,300) if full else (5,115))
            axes[row,column].set_xlabel('Время от сброса, мс',fontsize=9)
    low=min(potential_values);high=max(potential_values);span=max(high-low,1e-5)
    for ax in axes[2]:
        ax.set_ylim(low-.08*span,high+.15*span)
        ax.text(.01,.03,'Порог 1 выше показанного диапазона' if high+.15*span<1 else 'Порог получателя = 1',
            transform=ax.transAxes,fontsize=8,color='#505050')
        if low<=1<=high+.15*span:ax.axhline(1,color='#a03030',ls='--',lw=.8)
    times=[1000*r['time'] for r in before['rows']];updates={}
    for event in events:updates.setdefault((event['tick'],event['path']),[]).append(event['delay_increment_s'])
    for i in range(m):
        total=0.;values=[]
        for tick in range(601):
            total+=sum(updates.get((tick,i),[]));values.append(1000*total)
        axes[3,0].step(times,values,where='post',color=COLORS[i] if i<m-1 else '#777777',ls=STYLES[i],lw=1.2,
            label=f'Путь {i+1}'+(' (не применяется)' if i==m-1 else ''))
        require(math.isclose(total,edits[0]['increments_s'][i],rel_tol=1e-11,abs_tol=1e-13),'local_plot_rule_sum_changed')
    axes[3,0].set_xlim((0,300) if full else (5,115));axes[3,0].grid(alpha=.2)
    axes[3,0].set_xlabel('Время первого локального предъявления, мс',fontsize=9)
    axes[3,0].set_ylabel('Накопленное предложение, мс',fontsize=9)
    axes[3,0].legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=m,frameon=False,fontsize=8)
    xs=list(range(learning+1));frequency=report['frequency_hz'];to_ms=1000/frequency
    for i in range(m):
        actual=[edits[0]['before_ticks'][i],*(e['after_ticks'][i] for e in edits)]
        latent=[edits[0]['before_latent_ticks'][i],*(e['latent_ticks'][i] for e in edits)]
        axes[3,1].step(xs,[to_ms*v for v in actual],where='post',color=COLORS[i],ls=STYLES[i],lw=1.5,marker='o',ms=3,
            label=f'Путь {i+1}'+(' (фикс.)' if i==m-1 else ''))
        axes[3,1].plot(xs,[to_ms*v for v in latent],color=COLORS[i],ls=':',lw=.8,alpha=.65)
        if not report['plasticity_enabled'] and i<m-1:
            axes[3,1].scatter(xs[1:],[to_ms*e['proposed_ticks'][i] for e in edits],color=COLORS[i],marker='x',s=30)
    axes[3,1].set_xlim(-.1,learning+.15);axes[3,1].set_xticks(xs);axes[3,1].grid(alpha=.2)
    axes[3,1].set_xlabel('Число завершённых локальных предъявлений',fontsize=9);axes[3,1].set_ylabel('Частная задержка, мс',fontsize=9)
    axes[3,1].legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=m,frameon=False,fontsize=8)
    mode='полное окно 0–300 мс' if full else 'ранний участок 5–115 мс; поздние события см. в полном окне'
    fig.suptitle(f'Локальное обучение аксонных задержек: {title}\nM={m}, L={learning}; {mode}\n'
        f"Итог: {STATES[report['state']]}; пакетных изменений: {report['model_epoch']}; "
        f"фактических предъявлений: {report['actual_presentations']}/{report['maximum_presentations']}",fontsize=13)
    fig.supxlabel('Вершины потенциалов — только внешняя диагностика; локальное правило получает терминальные и доставленные обратные фронты.\n'
        'Слева внизу — предложения до ограничения и квантизации; справа — физические задержки (ступени), дробные оценки (тонкие линии).\n'
        'При выключенной пластичности кресты показывают неприменённые предложения. Опорный путь фиксирован; классификация не выполнялась.',fontsize=9)
    fig.canvas.draw();return fig

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','analysis-pointer','gate-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--analysis-producer-sha256',default='467c7859b6470f2fc3c6a1a464a70e26a10c7f8031b7d846b85de1073263a0b3')
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'local_figures_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('local_figures_archive',args.archive_adapter);adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_local_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_local_training_figures','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'classification':False,'png_visual_qa_performed':False,'producer_sha256':sha(Path(__file__)),
        'auxiliary_process_provenance':'not_captured','files':[],'cases':[]}
    try:
        for pointer in (args.analysis_pointer,args.gate_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        ap,gp=read(args.analysis_pointer),read(args.gate_pointer);gate=data/gp['attempt_relative'];analysis=read(data/ap['attempt_relative']/'result.json')
        require(ap['status']['analysis_complete'] is True and analysis['analysis_complete'] is True and
            analysis['kind']=='axone_local_training_analysis' and analysis['input_manifest_sha256']==gp['manifest']['sha256'] and
            gp['status']['role']=='native' and gp['status']['validity']=='valid' and gp['status']['native_checks_passed'] is True and
            gp['status']['process_closure']=='bound_windows_job_closed' and gp['status']['process_evidence']['runtime_provenance']=='loaded_files_captured',
            'matching_accepted_local_physics_and_analysis_required')
        gate_id=Path(gp['attempt_relative']).name
        require(ap['attempt_relative'] in ('Experiments/'+gate_id+'-analysis-02','Experiments/'+gate_id+'-local-analysis-01') and
            analysis['producer_sha256']==args.analysis_producer_sha256 and len(analysis['rows'])==5 and
            sum(row['complete_windows'] for row in analysis['rows'])==28,'local_figures_require_strong_v2_audit')
        contract=read(gate/'source-protocol.json');verdict=read(gate/'result.json')
        require(contract['kind']=='axone_local_training_contract' and contract['protocol_id'] in ('P5-local-training-v1','P5-local-training-v2') and
            verdict['expected_cases']==len(contract['expected_test_ids'])==53,'local_figures_require_declared_native_group')
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache'/'matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_local_renderer_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
        for name,short,title in CASES:
            checked=next(row for row in analysis['rows'] if row['case']==name);folder=gate/'native-gate/native/AxoneLocalTraining'/name
            report=read(folder/'attempt.json');require(report['state']==checked['state'] and report['complete_physical_windows']==checked['complete_windows'],
                'local_plot_attempt_disagrees_with_audit')
            journal=report['journal'];before=next(i for i,e in enumerate(journal) if e['purpose']=='LocalPlasticity')
            after=next(i for i,e in reversed(list(enumerate(journal))) if e['purpose']=='FinalVerification' and e['input_index']==0)
            first,last=capture(folder,before,checked),capture(folder,after,checked)
            for full in (True,False):
                fig=figure(report,checked,first,last,title,full,plt);stem='local_'+short+('_full' if full else '_zoom')
                for extension in ('png','svg'):
                    path=output/(stem+'.'+extension);fig.savefig(path,dpi=200,bbox_inches='tight',facecolor='white')
                    result['files'].append({'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
                plt.close(fig)
            result['cases'].append({'case':name,'state':report['state'],'first_local_index':before,'fresh_final_index':after,
                'primary_records':[{key:item[key] for key in ('index','primary_sha256','metadata_sha256')} for item in (first,last)],
                'actual_presentations':report['actual_presentations'],'local_presentations':report['learning_presentations'],
                'physical_edit_batches':report['model_epoch']})
        require(len(result['files'])==20,'local_figure_inventory')
        require(len(result['files'])==20 and sum(f['name'].endswith('.png') for f in result['files'])==10,'local_figure_inventory_incomplete')
        result.update(analysis_complete=True,analysis_manifest_sha256=ap['manifest']['sha256'],gate_manifest_sha256=gp['manifest']['sha256'],
            renderer={'python':sys.version,'executable':sys.executable,'matplotlib':matplotlib.__version__,'backend':matplotlib.get_backend()},
            scope='Five audited sparse engineering local-learning controls, full and early zoom views, actual terminal/feedback/somatic/LT/receiver signals, recorded local proposals and measured batch delays. No model rerun, classification or full P5 acceptance. Ten PNG files still require actual visual inspection.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'figures':len(result['files']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
