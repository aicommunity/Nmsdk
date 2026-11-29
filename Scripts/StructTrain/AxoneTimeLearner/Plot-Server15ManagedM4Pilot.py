"""Plot actual first/last audited M=4 records, retaining physical negative outcomes."""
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

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','analysis-pointer','gate-pointer','archive-adapter','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'m4_plot_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('m4_figures_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_m4_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_managed_m4_pilot_figures','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'producer_sha256':sha(Path(__file__)),'model_executed':False,'png_visual_qa_performed':False,
            'auxiliary_process_provenance':'not_captured','files':[],'cases':[]}
    try:
        for pointer in (args.analysis_pointer,args.gate_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
                                             maximum_bytes=8*1024**3,maximum_files=20000))
        ap,gp=read(args.analysis_pointer),read(args.gate_pointer)
        analysis=read(data/ap['attempt_relative']/'result.json');gate=data/gp['attempt_relative']
        require(ap['status']['analysis_complete'] is True and analysis['analysis_complete'] is True and
                analysis['kind']=='axone_managed_m4_pilot_analysis' and
                analysis['input_manifest_sha256']==gp['manifest']['sha256'],'matching_complete_m4_audit_required')
        contract=read(gate/'source-protocol.json')
        require(len(analysis['rows'])==len(contract['cases'])==4,'four_declared_m4_cases_required')
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache'/'matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_matplotlib_version_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'svg.fonttype':'none'})
        colors=('#286f9e','#e27c2c','#3d9056','#a34f9b');styles=('-','--','-.',':')
        for case in contract['cases']:
            checked=next(row for row in analysis['rows'] if row['case']==case['id'])
            folder=gate/'native-gate/native/AxoneManagedPilot'/case['id'];report=read(folder/'attempt.json')
            require(sha(folder/'attempt.json')==checked['report_sha256'] and
                    len(checked['trials'])==checked['presentations']==report['saved_trials']>=1,'m4_audited_journal_changed')
            residuals=report.get('final_certificate',{}).get('residuals',[])
            quality={'timing_tolerance_s':case['training']['sync_tolerance_s'],
                'amplitude_absolute_tolerance':case['training']['amplitude_absolute_tolerance'],
                'maximum_absolute_timing_residual_s':max((abs(r[k]) for r in residuals for k in ('timing_low','timing_high')),default=None),
                'maximum_absolute_amplitude_residual':max((abs(r['amplitude_residual']) for r in residuals),default=None)}
            if residuals:
                detail=(f"Макс. |Δt|={1000*quality['maximum_absolute_timing_residual_s']:.6g} мс "
                    f"при допуске {1000*quality['timing_tolerance_s']:g} мс; "
                    f"макс. |ΔA|={quality['maximum_absolute_amplitude_residual']:.6g} при допуске {quality['amplitude_absolute_tolerance']:g}")
            else:detail='Полная физическая запись сохранена; четыре отдельные соматические волны не назначены'
            state={'Exact':'В допусках учебной проверки','InvalidObservation':'Назначение волн недостоверно',
                'OutsideTolerance':'Вне допусков учебной проверки','BudgetExhausted':'Исчерпан бюджет'}[checked['state']]
            indices=sorted({0,len(checked['trials'])-1});captures=[]
            for index in indices:
                primary=folder/f'probe{index}.csv';metadata=primary.with_suffix('.json');record=checked['trials'][index]
                require(sha(primary)==record['primary_sha256'] and sha(metadata)==record['metadata_sha256'],'m4_audited_primary_changed')
                value=read(metadata);observation=value['evidence']['observation']
                with primary.open(encoding='utf-8',newline='') as stream:
                    reader=csv.DictReader(stream);columns=reader.fieldnames;rows=list(reader)
                require(columns==contract['capture']['columns'] and len(rows)==30001,'full_m4_primary_required')
                series={key:[float(row[key]) for row in rows] for key in columns}
                require(all(math.isfinite(item) for values in series.values() for item in values),'m4_nonfinite_primary')
                front_ticks=[i for i,v in enumerate(series['source']) if v>.5 and (i==0 or series['source'][i-1]<=.5)]
                require(len(front_ticks)==4,'m4_actual_source_event_count')
                origin=series['time'][front_ticks[0]];times=[1000*(t-origin) for t in series['time']]
                captures.append({'index':index,'purpose':value['purpose'],'data':series,'times':times,
                                 'observation':observation,'origin':origin,'source_fronts_ms':[times[i] for i in front_ticks],
                                 'primary_sha256':sha(primary),'metadata_sha256':sha(metadata)})
            peak_times=[1000*(peak['time']-capture['origin']) for capture in captures
                        for peak in capture['observation'].get('peaks',[])
                        if isinstance(peak.get('time'),(int,float)) and math.isfinite(peak['time'])]
            zoom_end=max([case['nominal_span_ms']+100.,*peak_times])+30.
            zoom_end=min(zoom_end,max(c['times'][-1] for c in captures))
            case_figures=[]
            for full in (True,False):
                figure,axes=plt.subplots(4,len(captures),figsize=(15 if len(captures)==2 else 10,12),squeeze=False,
                    sharex='col',gridspec_kw={'height_ratios':[1.5,3,2,1]},layout='constrained')
                for column,capture in enumerate(captures):
                    pulse,soma,lt,spikes=(axes[i,column] for i in range(4));series=capture['data'];times=capture['times']
                    for level,key in enumerate(('source','path1','path2','path3','path4')):
                        pulse.plot(times,[level-.28*v for v in series[key]],color=('#333333',*colors)[level],lw=.9)
                    pulse.set_yticks(range(5),['Источник','Терминал 1','Терминал 2','Терминал 3','Терминал 4'])
                    pulse.set_ylim(4.4,-.55);pulse.grid(axis='x',alpha=.2)
                    title='Единственная запись' if len(captures)==1 else ('Исходная запись' if capture['index']==0 else 'Последняя запись')
                    phase={'CapturingReferences':'Сбор исходных опор','FinalVerification':'Свежая итоговая проверка'}.get(capture['purpose'],capture['purpose'])
                    pulse.set_title(f"{title}: probe{capture['index']}\n{phase}")
                    for i in range(4):
                        soma.plot(times,series[f'soma{i+1}'],color=colors[i],ls=styles[i],lw=1.3,label=f'Сома {i+1}')
                    if capture['observation'].get('valid') is True:
                        for i,peak in enumerate(capture['observation'].get('peaks',[])):
                            soma.scatter([1000*(peak['time']-capture['origin'])],[peak['raw_potential']],
                                         color=colors[i],marker=('o','s','^','D')[i],s=38,zorder=4)
                    soma.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=4,frameon=False,fontsize=9)
                    soma.grid(alpha=.2);soma.set_ylabel('Соматический потенциал,\nединицы модели')
                    lt.plot(times,series['lt_input'],color='#333333',lw=1.2)
                    threshold=case['receiver']['initial_threshold'];lower,upper=min(series['lt_input']),max(series['lt_input'])
                    if lower<=threshold<=upper:
                        lt.axhline(threshold,color='#b84040',ls='--',lw=.9,label=f'Порог LT = {threshold:g}')
                        lt.legend(loc='lower center',bbox_to_anchor=(.5,1.01),frameon=False,fontsize=9)
                    else:lt.set_title(f'Порог LT = {threshold:g}, вне масштаба этого потенциала',fontsize=10)
                    lt.set_ylabel('Фактический вход LT,\nединицы модели');lt.grid(alpha=.2)
                    spikes.plot(times,series['neuron_output'],color='#333333',lw=1.)
                    spikes.set_ylabel('Выход нейрона');spikes.grid(alpha=.2)
                    limits=(times[0],times[-1]) if full else (-3.,zoom_end)
                    for axis in (pulse,soma,lt,spikes):axis.set_xlim(limits)
                    spikes.set_xlabel('От первого фактического входа, мс')
                figure.suptitle(f"M=4, размах {case['nominal_span_ms']} мс, C получателя {case['receiver']['channel_capacity_f']*1e12:g} пФ\n"
                    f"{state}; физических окон {checked['presentations']}, допустимых учебных измерений {checked['completed_observations']}\n"
                    f"{detail}",fontsize=12)
                figure.supxlabel('На каждом пути предъявляется вся пачка. Показаны реальные записи начала и конца попытки.\n'
                    'Маркеры сомы обозначают выбранные обучающим наблюдателем вершины только при достоверном назначении; классификация не выполнялась.',fontsize=9)
                figure.canvas.draw();stem=case['id']+('_full' if full else '_zoom')
                for extension in ('png','svg'):
                    path=output/(stem+'.'+extension);figure.savefig(path,dpi=180,bbox_inches='tight',facecolor='white')
                    record={'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)}
                    result['files'].append(record);case_figures.append(path.name)
                plt.close(figure)
            result['cases'].append({'case':case['id'],'state':checked['state'],'quality':quality,'files':case_figures,'zoom_limits_ms':[-3.,zoom_end],
                'captures':[{key:value for key,value in capture.items() if key not in ('data','times','observation')} for capture in captures]})
        result.update(analysis_complete=True,analysis_manifest_sha256=ap['manifest']['sha256'],gate_manifest_sha256=gp['manifest']['sha256'],
            renderer={'executable':sys.executable,'python':sys.version,'matplotlib':matplotlib.__version__,'backend':matplotlib.get_backend()},
            scope='Four audited physical M=4 conditions, actual whole-packet digital traces, all somatic potentials and LT/receiver outputs. First and last records only, full windows and explicit zooms. No model rerun, forced successful assignment or recognition claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'figures':len(result['files']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
