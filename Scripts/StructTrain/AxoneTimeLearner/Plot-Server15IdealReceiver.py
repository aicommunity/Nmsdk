"""Plot the sealed receiver pilot, preserving the full observation and a labelled zoom."""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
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
def module(path,expected,name):
    require(sha(path)==expected,'figure_dependency_changed')
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','analysis-pointer','gate-pointer','archive-adapter','conduction-helper','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','conduction-helper-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    adapter=module(args.archive_adapter,args.archive_adapter_sha256,'axon_receiver_figure_archive')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_receiver_figure_output_required')
    output.mkdir(parents=True,exist_ok=False)
    result={'kind':'axone_receiver_figures','schema_version':2,'analysis_complete':False,'scientific_verdict':None,
            'producer_sha256':sha(Path(__file__)),'archive_id':args.archive_id,'model_executed':False,'training':False,
            'auxiliary_process_provenance':'not_captured'}
    try:
        for pointer in (args.analysis_pointer,args.gate_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
                                             maximum_bytes=4*1024**3,maximum_files=20000))
        pointer=read(args.analysis_pointer);gate_pointer=read(args.gate_pointer)
        require(pointer['status']['role']=='analysis' and pointer['status']['analysis_complete'] is True,'verified_receiver_analysis_required')
        analysis_path=data/pointer['attempt_relative']/'result.json';analysis=read(analysis_path)
        require(analysis['kind']=='axone_ideal_receiver_analysis' and analysis['analysis_complete'] is True and
                len(analysis['rows'])==4 and all(row['capture_valid'] for row in analysis['rows']) and
                analysis['source_archive_manifest_sha256']==gate_pointer['manifest']['sha256'],'receiver_figure_input_mismatch')
        gate=data/gate_pointer['attempt_relative'];protocol=read(gate/'source-protocol.json')
        helpers=module(args.conduction_helper,args.conduction_helper_sha256,'axon_receiver_figure_trace')
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache'/'matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_matplotlib_version_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.font_manager import FontProperties,findfont
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,'svg.fonttype':'none'})
        colors=('#0072B2','#D55E00','#009E73','#CC79A7');files=[];inputs=[]
        for row in analysis['rows']:
            phase=next(value for value in row['phases'] if value['phase']=='target');frequency=row['frequency_hz']
            folder=gate/'native-gate/native/AxoneIdealReceiver';metadata_path=folder/(row['id']+'.json')
            require(sha(metadata_path)==row['metadata_sha256'],'receiver_figure_metadata_changed')
            metadata=read(metadata_path);payload=folder/(row['id']+'_target.csv')
            require(sha(payload)==phase['csv_sha256'],'receiver_figure_trace_changed')
            trace=helpers.trace(payload,frequency,1.1,protocol['recorded_columns']);times=[value*1000 for value in trace['time']]
            target=metadata['manual_delay_config']['selected_arrival_tick']/frequency*1000
            zoom=(0,80) if row['nominal_span_ms']==25 else (target-25,target+40)
            soma_upper=max(max(trace[f'soma{i+1}']) for i in range(4))*1.1
            lt_upper=max(.0117,max(trace['lt_input']))*1.1
            figure,axes=plt.subplots(6,2,figsize=(13,13),sharex='col',sharey='row',layout='constrained',
                                     gridspec_kw={'width_ratios':[1.1,1]})
            for column,limits in enumerate(((0,1100),zoom)):
                ax=axes[0,column]
                for level,events in enumerate([phase['source_events']]+[path['events'] for path in phase['paths']]):
                    values=[event['onset_tick']/frequency*1000 for event in events]
                    ax.vlines(values,level-.28,level+.28,color='black' if level==0 else colors[level-1],lw=1.2)
                ax.scatter([target]*4,range(1,5),marker='x',color='#16803a',s=32,zorder=4)
                ax.set_yticks(range(5),['Источник','Путь 1','Путь 2','Путь 3','Путь 4']);ax.set_ylim(4.6,-.6)
                ax.set_title('Полное окно 0–1100 мс' if column==0 else f'Увеличение {limits[0]:.2f}–{limits[1]:.2f} мс')
                for index in (1,2):
                    ax=axes[index,column]
                    for i,color in enumerate(colors):
                        ax.plot(times,trace[f'soma{i+1}'],color=color,lw=.9,label=f'Участок {i+1}')
                        peaks=phase['soma_features'][i]['positive_maxima']
                        ax.scatter([peak['time_s']*1000 for peak in peaks],[peak['raw_potential'] for peak in peaks],color=color,s=12,zorder=4)
                    ax.set_ylabel('Сома: полный диапазон\nед. модели' if index==1 else 'Сома: положительный диапазон\nед. модели')
                    if index==2:ax.set_ylim(0,soma_upper)
                    if column==0 and index==1:ax.legend(loc='upper right',fontsize=8,ncol=2,frameon=False)
                for index in (3,4):
                    ax=axes[index,column];ax.plot(times,trace['lt_input'],color='#633974',lw=1.)
                    ax.axhline(.0117,color='#b22222',ls='--',lw=.9,label='Порог 0,0117')
                    ax.set_ylabel('Вход LT: полный диапазон\nед. модели' if index==3 else 'Вход LT: положительный диапазон\nед. модели')
                    if index==4:ax.set_ylim(0,lt_upper)
                    if column==0 and index==3:ax.legend(loc='upper right',fontsize=8,frameon=False)
                ax=axes[5,column];ax.plot(times,trace['neuron_output'],color='#333333',lw=.9)
                ax.set_ylabel('Выход нейрона');ax.set_xlabel('Время от начала предъявления, мс');ax.set_ylim(-.08,1.15)
                for axis in axes[:,column]:axis.axvline(target,color='#16803a',ls=':',lw=.9);axis.set_xlim(limits);axis.grid(axis='x',alpha=.2)
            capacity='1 нФ' if row['capacity_f']==1e-9 else '25 пФ'
            figure.suptitle(f"Заданные задержки: {row['nominal_span_ms']} мс, C={capacity}, 20 кГц; выходных событий: {len(phase['neuron_events'])}",fontsize=12)
            figure.supxlabel('Зелёные кресты: выбранный фронт i-го спайка пути i; T. Точки сомы: все локальные максимумы, без назначения входам.\nКаждый путь передаёт всю пачку. Обучение и подбор порога не выполнялись.',fontsize=9)
            figure.canvas.draw()
            for extension in ('png','svg'):
                path=output/(row['id']+'.'+extension);require(not path.exists(),'figure_output_exists')
                figure.savefig(path,dpi=180,bbox_inches='tight',facecolor='white')
                require(path.stat().st_size>1000,'empty_receiver_figure');files.append({'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
            plt.close(figure);inputs.append({'id':row['id'],'csv_sha256':sha(payload),'metadata_sha256':sha(metadata_path),
                'observed_ranges':{name:{'minimum':min(trace[name]),'maximum':max(trace[name])}
                                   for name in ('soma1','soma2','soma3','soma4','lt_input')},
                'positive_panel_limits':{'soma':[0,soma_upper],'lt_input':[0,lt_upper]}})
        font=Path(findfont(FontProperties(family='DejaVu Sans')))
        result.update(analysis_complete=True,files=files,input_files=inputs,input_result_sha256=sha(analysis_path),
                      input_archive_manifest_sha256=pointer['manifest']['sha256'],source_gate_manifest_sha256=gate_pointer['manifest']['sha256'],
                      source_commit=analysis['source_commit'],renderer={'python':sys.version,'executable':sys.executable,'backend':matplotlib.get_backend(),
                          'versions':{name:importlib.metadata.version(name) for name in ('matplotlib','numpy','Pillow','contourpy','fonttools','kiwisolver')},
                          'font':str(font),'font_sha256':sha(font)},
                      claim_scope='Verified full target traces, an explicit temporal zoom, and separately labelled positive potential ranges; the full negative excursions remain visible. Unassigned somatic maxima and actual output events. No additional model run, numerical-stability certification, causal peak assignment, training or classification.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    write(output/'result.json',result)
    print(json.dumps({'analysis_complete':result['analysis_complete'],'figures':len(result.get('files',[])),'error':result.get('error')},ensure_ascii=False))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
