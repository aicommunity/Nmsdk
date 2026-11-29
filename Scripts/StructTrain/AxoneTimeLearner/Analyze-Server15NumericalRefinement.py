"""Compare audited finite clock grids without fitting a continuum limit or rerunning models."""
from __future__ import annotations
import argparse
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
    for name in ('data-root','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--analysis-pointer',type=Path,action='append',required=True)
    for name in ('archive-id','archive-adapter-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'refinement_archive_changed')
    spec=importlib.util.spec_from_file_location('axon_refinement_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_refinement_output_required');output.mkdir(parents=True)
    result={'kind':'axone_numerical_refinement_analysis','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
            'model_executed':False,'full_P1_accepted':False,'producer_sha256':sha(Path(__file__)),'auxiliary_process_provenance':'not_captured'}
    try:
        require(len(args.analysis_pointer)==3,'three_declared_analysis_inputs_required')
        expected={'P1-recovery-alternative-screen-v1':12,'P1-recovery-alternative-confirmation-v1':60,'P1-recovery-convergence-v1':18}
        documents=[];inputs=[];protocols={};profile=None;rows=[]
        for pointer_path in args.analysis_pointer:
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer_path,maximum_bytes=8*1024**3,maximum_files=20000))
            pointer=read(pointer_path);document=read(data/pointer['attempt_relative']/'result.json');pid=document['protocol_id']
            require(pointer['status']['analysis_complete'] is True and document['analysis_complete'] is True and
                    document['kind']=='axone_recovery_followup_analysis' and pid in expected and len(document['rows'])==expected[pid] and
                    pid not in protocols,'complete_disjoint_refinement_inputs_required')
            physics=tuple(document[k] for k in ('profile_input_sha256','reference_node_model_sha256','recovery_analysis_manifest_sha256','recovery_gate_manifest_sha256'))
            if profile is None:profile=physics
            require(physics==profile,'refinement_physics_or_reference_differs')
            # The accepted analysis is bound to its exact sealed native source.
            native_id=Path(pointer['attempt_relative']).name.removesuffix('-analysis-01')
            native_pointer_path=data/'Seals'/native_id/'pointer.archive.json'
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=native_pointer_path,maximum_bytes=8*1024**3,maximum_files=20000))
            native_pointer=read(native_pointer_path);require(native_pointer['manifest']['sha256']==document['source_archive_manifest_sha256'],'refinement_native_binding_changed')
            contract=read(data/native_pointer['attempt_relative']/'source-protocol.json')
            require(contract['protocol_id']==pid,'refinement_contract_binding_changed')
            cases={c['id']:c for c in contract['cases']};protocols[pid]=contract
            for row in document['rows']:
                if row['segments']==3 and row['pattern'] in ('single','span25','m4_isi2ms'):
                    require(row['capture_valid'] is True and row['all_node_physics_match_selected_recovery'] is True,'refinement_invalid_native_row')
                    row=dict(row);row['source_isi_s']=cases[row['id']]['source_isi_s'];rows.append(row)
            inputs.append({'protocol_id':pid,'analysis_manifest_sha256':pointer['manifest']['sha256'],
                           'native_manifest_sha256':native_pointer['manifest']['sha256'],'source_commit':document['source_commit']})
        frequencies=(20000,40000,100000,200000,500000,1000000);carriers=('NAxoneChain','NAxoneChainAndDelay');patterns=('single','span25','m4_isi2ms')
        lookup={(r['carrier'],r['pattern'],r['frequency_hz']):r for r in rows}
        require(len(rows)==len(lookup)==36 and set(lookup)=={(c,p,f) for c in carriers for p in patterns for f in frequencies},'refinement_grid_not_complete')
        measurements=[];differences=[]
        for carrier in carriers:
            for pattern in patterns:
                common_isi=lookup[carrier,pattern,frequencies[0]]['source_isi_s']
                for frequency in frequencies:
                    row=lookup[carrier,pattern,frequency];require(row['source_isi_s']==common_isi,'refinement_continuous_input_changed')
                    elapsed=0.;quantization=[]
                    for gap,event in zip(common_isi,row['source_events']):elapsed+=gap;quantization.append(event['onset_tick']/frequency-elapsed)
                    for segment in row['segment_events']:
                        mapping={pair['input']:pair['output'] for pair in segment['association']['certain_pairs']}
                        for ordinal,event in enumerate(row['source_events']):
                            target=segment['events'][mapping[ordinal]] if ordinal in mapping else None
                            measurements.append({'carrier':carrier,'pattern':pattern,'frequency_hz':frequency,'node':segment['segment'],'ordinal':ordinal,
                                'source_quantization_error_s':quantization[ordinal],
                                'source_time_s':event['onset_tick']/frequency,'source_width_s':event['width_s'],
                                'output_time_s':target['onset_tick']/frequency if target else None,
                                'output_width_s':target['width_s'] if target else None,
                                'lag_s':(target['onset_tick']-event['onset_tick'])/frequency if target else None,
                                'complete_bijection':segment['association']['complete_one_to_one'],
                                'input_count':len(row['source_events']),'node_output_count':len(segment['events'])})
        keyed={(m['carrier'],m['pattern'],m['frequency_hz'],m['node'],m['ordinal']):m for m in measurements}
        for carrier in carriers:
            for pattern in patterns:
                for low,high in zip(frequencies,frequencies[1:]):
                    for node in (1,2,3):
                        for ordinal in range(len(lookup[carrier,pattern,low]['source_events'])):
                            a=keyed[carrier,pattern,low,node,ordinal];b=keyed[carrier,pattern,high,node,ordinal]
                            differences.append({'carrier':carrier,'pattern':pattern,'node':node,'ordinal':ordinal,'low_frequency_hz':low,'high_frequency_hz':high,
                                'lag_change_s':b['lag_s']-a['lag_s'] if a['lag_s'] is not None and b['lag_s'] is not None else None,
                                'width_change_s':b['output_width_s']-a['output_width_s'] if a['output_width_s'] is not None and b['output_width_s'] is not None else None,
                                'source_quantization_change_s':b['source_quantization_error_s']-a['source_quantization_error_s']})
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache'/'matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_matplotlib_version_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.lines import Line2D
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'});files=[]
        titles={'single':'Одиночный импульс','span25':'Историческая пачка M=4, 25 мс','m4_isi2ms':'M=4, интервалы 2 мс'}
        def save(figure,name):
            figure.canvas.draw()
            for extension in ('png','svg'):
                path=output/(name+'.'+extension);figure.savefig(path,dpi=200,bbox_inches='tight',facecolor='white')
                files.append({'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
            plt.close(figure)
        for metric,name,title in [('lag_s','refinement_lags','Разность фронтов на третьем узле'),('output_width_s','refinement_widths','Измеренная ширина импульса на третьем узле')]:
            figure,axes=plt.subplots(3,2,figsize=(12,10),layout='constrained')
            for column,carrier in enumerate(carriers):
                for line,pattern in enumerate(patterns):
                    axis=axes[line,column]
                    for ordinal in range(len(lookup[carrier,pattern,frequencies[0]]['source_events'])):
                        values=[keyed[carrier,pattern,f,3,ordinal][metric] for f in frequencies]
                        axis.plot([f/1000 for f in frequencies],[1000*v if v is not None else float('nan') for v in values],marker='o',label=f'Импульс {ordinal+1}')
                    axis.set_xscale('log');axis.set_xticks([f/1000 for f in frequencies],[str(f//1000) for f in frequencies]);axis.grid(alpha=.25)
                    axis.set(title=titles[pattern]+' / '+carrier,xlabel='Частота расчёта, кГц',ylabel='мс')
            figure.legend(handles=[Line2D([],[],color=f'C{i}',marker='o',label=f'Импульс {i+1}') for i in range(4)],
                          loc='outside right center',title='Номер в пачке',frameon=False,fontsize=9)
            figure.suptitle(title+'; три узла, неизменные физика и входная декларация')
            figure.supxlabel('Показаны измеренные конечные сетки; непрерывный предел и порядок сходимости не назначаются.',fontsize=10);save(figure,name)
        colors=plt.get_cmap('viridis')
        for full in (True,False):
            figure,axes=plt.subplots(3,2,figsize=(12,10),layout='constrained')
            for column,carrier in enumerate(carriers):
                for line,pattern in enumerate(patterns):
                    axis=axes[line,column]
                    for level,frequency in enumerate(frequencies):
                        row=lookup[carrier,pattern,frequency]
                        axis.scatter([1000*e['onset_tick']/frequency for e in row['source_events']],[level]*len(row['source_events']),s=17,
                                     facecolors='none',edgecolors='#777777',linewidths=.7,zorder=3)
                        axis.vlines([1000*e['onset_tick']/frequency for e in row['output_events']],level-.25,level+.25,color=colors(level/5),lw=1.5)
                    axis.set_yticks(range(6),[str(f//1000) for f in frequencies]);axis.set_ylim(5.7,-.7);axis.set_xlim(0,250 if full else 40)
                    axis.set(title=titles[pattern]+' / '+carrier,xlabel='Время от начала пробы, мс',ylabel='Частота расчёта, кГц');axis.grid(axis='x',alpha=.2)
            figure.suptitle('Фактические события источника и выхода третьего узла: '+('полное окно' if full else 'увеличение'))
            figure.legend(handles=[Line2D([],[],marker='o',markerfacecolor='none',color='#777777',linestyle='None',label='Источник'),
                                   Line2D([],[],marker='|',color='#2878a0',linestyle='None',label='Выход')],loc='outside lower center',ncol=2)
            save(figure,'refinement_events_full' if full else 'refinement_events_zoom')
        result.update(analysis_complete=True,input_archives=inputs,measurements=measurements,adjacent_grid_differences=differences,files=files,
                      complete_bijection_conditions=sum(r['association']['complete_one_to_one'] for r in rows),conditions=36,
                      renderer={'python':sys.version,'executable':sys.executable,'matplotlib':matplotlib.__version__,'backend':matplotlib.get_backend()},
                      scope='Audited actual events and equal nonfactor node physics on six finite grids. Certain ordered temporal associations only, with missing values retained. No continuum extrapolation, global stability, learning or P1 completion claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'conditions':result.get('conditions'),'figures':len(result.get('files',[])),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
