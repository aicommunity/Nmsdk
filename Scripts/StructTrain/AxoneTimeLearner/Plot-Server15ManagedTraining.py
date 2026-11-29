"""Plot measured before/after full-packet M=2 waves from the audited managed attempt."""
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
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'managed_plot_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('axon_managed_plot_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_managed_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_managed_training_figures','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'producer_sha256':sha(Path(__file__)),'model_executed':False,'auxiliary_process_provenance':'not_captured'}
    try:
        for pointer in (args.analysis_pointer,args.gate_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,maximum_bytes=4*1024**3,maximum_files=20000))
        ap,gp=read(args.analysis_pointer),read(args.gate_pointer);analysis=read(data/ap['attempt_relative']/'result.json')
        require(ap['status']['analysis_complete'] is True and analysis['analysis_complete'] is True and
                analysis['kind']=='axone_managed_training_analysis' and analysis['input_manifest_sha256']==gp['manifest']['sha256'],
                'matching_accepted_managed_analysis_required')
        case='CompleteAttemptKeepsFullPacketsAndSeparatesFreshVerification'
        checked=next(row for row in analysis['rows'] if row['case']==case)
        folder=data/gp['attempt_relative']/'native-gate/native/AxoneManagedTraining'/case
        report=read(folder/'attempt.json');require(sha(folder/'attempt.json')==checked['report_sha256'] and report['state']=='Exact','audited_exact_attempt_required')
        presentations=[e for e in report['journal'] if e['kind']=='presentation']
        before=next(i for i,e in enumerate(presentations) if e['purpose']=='CapturingReferences' and e['input_index']==0)
        after=next(i for i,e in reversed(list(enumerate(presentations))) if e['purpose']=='FinalVerification' and e['input_index']==0)
        require(before<after and checked['delay_edits']==1 and checked['normalization_edits']==0,'actual_delay_training_required')
        captures=[]
        for index,label in ((before,'До обучения'),(after,'После обучения')):
            primary=folder/f'probe{index}.csv';metadata=primary.with_suffix('.json');record=checked['primary_records'][index]
            require(sha(primary)==record['primary_sha256'] and sha(metadata)==record['metadata_sha256'],'audited_managed_primary_changed')
            document=read(metadata);observation=document['evidence']['observation']
            require(document['capture_complete'] and document['packet_preserved'] and observation['valid'],'complete_valid_trial_required')
            with primary.open(encoding='utf-8',newline='') as stream:rows=list(csv.DictReader(stream))
            require(len(rows)==601,'complete_601_sample_window_required');origin=observation['stimuli'][0]['time']
            fronts={}
            for column in ('source','path1','path2'):
                high=False;points=[]
                for row in rows:
                    current=float(row[column])>.5
                    if current and not high:points.append(1000*(float(row['time'])-origin))
                    high=current
                require(len(points)==2 and not high,'full_uncensored_packet_required');fronts[column]=points
            captures.append({'label':label,'index':index,'rows':rows,'observation':observation,'origin':origin,'fronts':fronts,
                             'primary_sha256':sha(primary),'metadata_sha256':sha(metadata)})
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache'/'matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_matplotlib_version_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':11,'svg.fonttype':'none'})
        files=[];colors=('#2878a0','#df7a26');markers=('o','s')
        for full in (True,False):
            figure,axes=plt.subplots(2,2,figsize=(14,8),sharey='row',gridspec_kw={'height_ratios':[3,1]},layout='constrained')
            for column,capture in enumerate(captures):
                potential,events=axes[0,column],axes[1,column];rows=capture['rows'];origin=capture['origin'];observation=capture['observation']
                times=[1000*(float(r['time'])-origin) for r in rows]
                for key,label,color,style in [('soma1','Участок сомы 1',colors[0],'-'),('soma2','Участок сомы 2',colors[1],'--'),
                                               ('lt_input','Вход LT-зоны','#333333',':')]:
                    potential.plot(times,[float(row[key]) for row in rows],color=color,linestyle=style,lw=1.5,label=label)
                peak_times=[]
                for i,peak in enumerate(observation['peaks']):
                    x=1000*(peak['time']-origin);y=peak['raw_potential'];peak_times.append(x)
                    potential.scatter([x],[y],color=colors[i],marker=markers[i],s=55,zorder=5,label=f'Выбранная вершина {i+1}')
                    potential.annotate(f'{x:g} мс',(x,y),xytext=(-26,22) if i==0 else (26,-25),textcoords='offset points',
                                       ha='center',color=colors[i],arrowprops={'arrowstyle':'-','color':colors[i],'lw':.7})
                for point in capture['fronts']['source']:potential.axvline(point,color='#888888',lw=.7,alpha=.4)
                potential.set_title(f"{capture['label']}: Δt = {peak_times[0]-peak_times[1]:g} мс")
                potential.grid(alpha=.2);potential.margins(y=.30)
                potential.legend(frameon=False,ncol=3,loc='lower center',bbox_to_anchor=(.5,1.12),fontsize=8.5)
                for level,key in enumerate(('source','path1','path2')):
                    events.vlines(capture['fronts'][key],level-.22,level+.22,color=('#222222',*colors)[level],lw=1.8)
                events.set_yticks([0,1,2],['Источник','Терминал 1','Терминал 2']);events.set_ylim(2.6,-.6);events.grid(axis='x',alpha=.2)
                limits=(times[0],times[-1]) if full else (-5,125)
                potential.set_xlim(limits);events.set_xlim(limits);events.set_xlabel('От первого фактического входа, мс')
            axes[0,0].set_ylabel('Потенциал, условные единицы модели')
            figure.suptitle('M=2: синхронизация выбранных соматических ответов частной аксонной задержкой')
            figure.supxlabel('Оба пути проводят оба импульса. После обучения показано одно из отдельных свежих финальных предъявлений.\n'
                               'Порог LT-зоны равен 1 и находится вне масштаба; ранние и поздние невыбранные волны сохраняются.',fontsize=10)
            figure.canvas.draw();name='managed_training_full' if full else 'managed_training_zoom'
            for extension in ('png','svg'):
                path=output/(name+'.'+extension);figure.savefig(path,dpi=200,bbox_inches='tight',facecolor='white')
                files.append({'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
            plt.close(figure)
        result.update(analysis_complete=True,files=files,case=case,
                      captures=[{k:v for k,v in c.items() if k in ('index','primary_sha256','metadata_sha256','fronts')} for c in captures],
                      analysis_manifest_sha256=ap['manifest']['sha256'],gate_manifest_sha256=gp['manifest']['sha256'],
                      renderer={'python':sys.version,'executable':sys.executable,'matplotlib':matplotlib.__version__,'backend':matplotlib.get_backend()},
                      scope='Actual complete before/after records from the independently audited M=2 session. Full-packet fronts and soma/LT traces, without another model execution or classification claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'figures':len(result.get('files',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
