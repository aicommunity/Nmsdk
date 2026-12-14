"""Plot actual source, terminal fronts and selected soma waves from the accepted external probe."""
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

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','analysis-pointer','gate-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'plot_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('axon_probe_plot_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_axone_probe_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_external_probe_figures','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'producer_sha256':sha(Path(__file__)),'model_executed':False,'auxiliary_process_provenance':'not_captured'}
    try:
        for pointer_path in (args.analysis_pointer,args.gate_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer_path,maximum_bytes=4*1024**3,maximum_files=20000))
        analysis_pointer=read(args.analysis_pointer);gate_pointer=read(args.gate_pointer)
        analysis_root=data/analysis_pointer['attempt_relative'];analysis=read(analysis_root/'result.json')
        require(analysis_pointer['status']['analysis_complete'] is True and analysis['kind']=='axone_external_probe_analysis' and
            analysis['analysis_complete'] is True and analysis['input_manifest_sha256']==gate_pointer['manifest']['sha256'],
            'accepted_matching_physical_analysis_required')
        relative='native-gate/native/AxoneNativeProbe/CapturesCompletePacketsAndMeasuredWavesWithoutRoutingOrOwnershipEdits/probe0.csv'
        primary=data/gate_pointer['attempt_relative']/relative;metadata=primary.with_suffix('.json')
        record=next(row for row in analysis['primary_trials'] if row['primary_relative']==relative)
        require(sha(primary)==record['primary_sha256'] and sha(metadata)==record['metadata_sha256'],'accepted_primary_changed')
        document=read(metadata);observation=document['evidence']['observation'];origin=observation['stimuli'][0]['time']
        with primary.open(encoding='utf-8',newline='') as stream:rows=list(csv.DictReader(stream))
        require(len(rows)==601,'full_primary_window_required')
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache'/'matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_matplotlib_version_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'svg.fonttype':'none'})
        times=[1000*(float(row['time'])-origin) for row in rows];files=[]
        for full in (True,False):
            figure,(potential,events)=plt.subplots(2,1,figsize=(10,7),sharex=True,gridspec_kw={'height_ratios':[3,1]},layout='constrained')
            for column,label,color,style in [('soma1','Участок сомы 1','#2878a0','-'),('soma2','Участок сомы 2','#df7a26','--'),
                                              ('lt_input','Вход LT-зоны','#333333',':')]:
                potential.plot(times,[float(row[column]) for row in rows],color=color,linestyle=style,lw=1.6,label=label)
            for index,(peak,color,marker) in enumerate(zip(observation['peaks'],('#2878a0','#df7a26'),('o','s'))):
                x=1000*(peak['time']-origin);y=peak['raw_potential']
                potential.scatter([x],[y],s=60,color=color,marker=marker,zorder=5,label=f'Выбранная вершина {index+1}')
                potential.annotate(f'{x:g} мс',(x,y),xytext=(0,14),textcoords='offset points',ha='center',color=color)
            for stimulus in observation['stimuli']:
                potential.axvline(1000*(stimulus['time']-origin),color='#777777',lw=.8,alpha=.5)
            potential.margins(y=.25);potential.grid(alpha=.2)
            potential.set_ylabel('Потенциал, условные единицы модели')
            potential.legend(frameon=False,ncol=3,loc='lower center',bbox_to_anchor=(.5,1.11),fontsize=9)
            tracks=[[1000*(event['time']-origin) for event in observation['stimuli']],
                    *[[1000*(tick/2000-origin) for tick in ticks] for ticks in document['terminal_onset_ticks']]]
            for level,points in enumerate(tracks):events.vlines(points,level-.23,level+.23,color=('#222222','#2878a0','#df7a26')[level],lw=1.8)
            events.set_yticks([0,1,2],['Источник','Терминал 1','Терминал 2']);events.set_ylim(2.6,-.6);events.grid(axis='x',alpha=.2)
            events.set_xlabel('Время от первого фактического импульса, мс')
            events.set_xlim((times[0],times[-1]) if full else (-5,130))
            potential.set_title('Полное окно записи' if full else 'Область выбранных ответов')
            figure.suptitle('Оба пути проводят всю пачку; выбранные вершины разделены на 80 мс')
            figure.supxlabel('Каждый участок получает оба импульса; выделены первая волна участка 1 и вторая волна участка 2.\nПорог принимающей LT-зоны равен 1 и находится вне масштаба потенциала.',fontsize=9)
            figure.canvas.draw();name='external_probe_full' if full else 'external_probe_zoom'
            for extension in ('png','svg'):
                path=output/(name+'.'+extension);figure.savefig(path,dpi=200,bbox_inches='tight',facecolor='white')
                files.append({'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
            plt.close(figure)
        result.update(analysis_complete=True,files=files,primary_sha256=sha(primary),metadata_sha256=sha(metadata),
            analysis_manifest_sha256=analysis_pointer['manifest']['sha256'],gate_manifest_sha256=gate_pointer['manifest']['sha256'],
            renderer={'python':sys.version,'executable':sys.executable,'matplotlib':matplotlib.__version__,'backend':matplotlib.get_backend()},
            scope='Original complete 601-row waveform, actual source and terminal fronts, and selected measured soma vertices. No additional model execution, training or classification.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'figures':len(result.get('files',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
