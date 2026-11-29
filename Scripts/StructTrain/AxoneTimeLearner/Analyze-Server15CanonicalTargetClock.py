"""Compare already captured nominal-target signals at initial, later and reimported clocks."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import struct
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','analysis-pointer','archive-adapter','canonical-reader','protocol','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','canonical-reader-sha256','analysis-producer-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256 and
        sha(args.canonical_reader.read_bytes())==args.canonical_reader_sha256,'target_clock_dependency_changed')
    adapter=module(args.archive_adapter,'target_clock_archive');reader=module(args.canonical_reader,'target_clock_reader')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_target_clock_analysis_required');output.mkdir(parents=True)
    result={'kind':'axone_canonical_target_clock_analysis','schema_version':1,'analysis_complete':False,'model_executed':False,
        'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes()),'files':[]}
    try:
        protocol=read(args.protocol)
        require(protocol['kind']=='axone_canonical_target_clock_protocol' and protocol['schema_version']==1 and
            protocol['source_records']==[{'workspace_path':'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalTargetClock.py',
                'canonical_lf_sha256':sha(Path(__file__).read_bytes().replace(b'\r\n',b'\n'))}],
            'target_clock_protocol_or_producer_changed')
        pointers=[]
        for pointer in (args.gate_pointer,args.analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
                maximum_bytes=8*1024**3,maximum_files=20000));pointers.append(read(pointer))
        native,audit=pointers;analysis=read(data/audit['attempt_relative']/'result.json')
        require(native['attempt_relative']=='NativeChecks/'+protocol['native_id'] and native['status']['native_checks_passed'] is True and
            audit['attempt_relative']=='Experiments/'+protocol['analysis_id'] and audit['status']['analysis_complete'] is True and
            analysis['kind']=='axone_canonical_study_analysis' and analysis['analysis_complete'] is True and
            analysis['producer_sha256']==args.analysis_producer_sha256 and
            analysis['input_manifest_sha256']==native['manifest']['sha256'],'target_clock_closed_lineage_required')
        folder=data/native['attempt_relative']/'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128'
        study=read(folder/'study.json');index=study['index'];records={r['path']:r for r in study['artifacts']}
        condition=json.loads(reader.payload(folder,records['condition.json']))
        # Use the archived original SDK's canonical hash definition.
        runtime=read(data/native['attempt_relative']/'runtime.json');source=Path(runtime['windows_source_root'])
        import sys
        sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        require(source_closure(source)==runtime['source_closure'],'target_clock_sdk_changed')
        corpus=read(source/condition['corpus_workspace_path']);target=corpus['target'];panels=[]
        for phase,title in (('independent_Test','Цель в начале Test'),('historical_matrix','Цель позднее: историческая матрица'),
            ('cold_target_replay','Цель после нового импорта')):
            selected=[r for r in index if r['phase']==phase and r['role']=='target']
            require(len(selected)==1 and selected[0]['corpus_id']==target['id'],'target_clock_nominal_target_not_unique')
            record=selected[0]
            for key in ('trace','observation','physical'):
                require(records[record[key]['path']]==record[key],'target_clock_undeclared_artifact')
            primary=reader.payload(folder,record['trace']);observation=json.loads(reader.payload(folder,record['observation']))
            measured,rows=reader.recognition(primary,observation,target,canonical)
            physical=json.loads(reader.payload(folder,record['physical']))
            require(canonical(physical['identity'])==observation['model_before'] and record['threshold']==study['evaluation_threshold'],
                'target_clock_model_or_threshold_changed')
            panels.append({'id':record['id'],'title':title,'phase':phase,'begin':observation['begin'],'end':observation['end'],
                'threshold':record['threshold'],'physical_identity':physical['identity'],'rows':rows,'trace_sha256':sha(primary),
                'source_ticks':measured['source_front_ticks'],'hit':measured['hit'],
                'target_outside_spikes':measured['target_outside_spikes'],
                'lt_spike_offset_ticks':[round((t-observation['begin'])*20000) for t in observation['spike_times']]})
        first,late,replay=panels
        require(first['begin']==replay['begin']==0. and late['begin']>first['end'] and
            first['trace_sha256']==replay['trace_sha256'] and
            all(p['physical_identity']==first['physical_identity'] for p in panels),'target_clock_expected_replay_context_changed')
        signals=[k for k in reader.FIELDS if k not in ('tick','time')];comparisons=[]
        for other in (late,replay):
            differences={}
            for key in signals:
                unequal=[i for i,(a,b) in enumerate(zip(first['rows'],other['rows']))
                    if struct.pack('>d',a[key])!=struct.pack('>d',b[key])]
                differences[key]={'unequal_samples':len(unequal),'first_unequal_tick':unequal[0] if unequal else None,
                    'maximum_absolute_difference':max(abs(a[key]-b[key]) for a,b in zip(first['rows'],other['rows']))}
            comparisons.append({'reference':first['id'],'comparison':other['id'],'signals':differences,
                'all_actual_signals_bitwise_equal':all(v['unequal_samples']==0 for v in differences.values()),
                'same_actual_lt_spike_offset_ticks':first['lt_spike_offset_ticks']==other['lt_spike_offset_ticks'],
                'same_nominal_target_hit':first['hit']==other['hit']})
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        require(matplotlib.__version__=='3.10.7','target_clock_renderer_changed')
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.grid':True,'grid.alpha':.2})
        def limits(keys,positive=False):
            low=min(r[k] for p in panels for r in p['rows'] for k in keys)*1000
            high=max(r[k] for p in panels for r in p['rows'] for k in keys)*1000
            if positive:return -.04*max(high,1e-8),1.25*max(high,1e-8)
            span=max(high-low,1e-8);return low-.06*span,high+.15*span
        soma=[f'soma{i}' for i in range(1,5)];lt=['lt_input','lt_decision'];interesting=.05
        for p in panels:
            for key in ('source',*[f'path{i}' for i in range(1,5)],'lt_output','neuron_output'):
                high=False
                for r in p['rows']:
                    if r[key]>.5 and not high:interesting=max(interesting,r['time']-p['begin'])
                    high=r[key]>.5
            for key in [*soma,'lt_decision']:
                r=max(p['rows'],key=lambda r:r[key]);interesting=max(interesting,r['time']-p['begin'])
        zoom=min(1500.,max(100.,1000*(interesting+.05)))
        for full in (True,False):
            fig,axes=plt.subplots(5,3,figsize=(18,16),layout='constrained')
            for column,p in enumerate(panels):
                rows=p['rows'];x=[1000*(r['time']-p['begin']) for r in rows]
                keys=['source',*[f'path{i}' for i in range(1,5)],'lt_output','neuron_output']
                labels=['Источник',*[f'Терминал {i}' for i in range(1,5)],'Выход LT','Выход нейрона']
                for i,key in enumerate(keys):axes[0,column].step(x,[2*i+r[key] for r in rows],where='post',lw=1.)
                axes[0,column].set_yticks([2*i+.5 for i in range(7)],labels,fontsize=8);axes[0,column].set_ylim(13.8,-.4)
                axes[0,column].set_title(p['title']+f'\nНачало окна {p["begin"]:.7g} с; θ={p["threshold"]:.7g}',fontsize=10)
                for row,positive in ((1,False),(3,True)):
                    for key in soma:axes[row,column].plot(x,[1000*r[key] for r in rows],label=key,lw=1.)
                    axes[row,column].set_ylim(*limits(soma,positive));axes[row,column].set_ylabel('Сома'+(' (положительный масштаб)' if positive else '')+'\n10⁻³ ед. модели')
                for row,positive in ((2,False),(4,True)):
                    for key,label,style in (('lt_input','Сырой вход LT','-'),('lt_decision','Компаратор LT','--')):
                        axes[row,column].plot(x,[1000*r[key] for r in rows],label=label,lw=1.1,ls=style)
                    axes[row,column].set_ylim(*limits(lt,positive));axes[row,column].set_ylabel('LT'+(' (положительный масштаб)' if positive else '')+'\n10⁻³ ед. модели')
                    low,high=axes[row,column].get_ylim()
                    if low<=1000*p['threshold']<=high:axes[row,column].axhline(1000*p['threshold'],ls=':',color='#a33a30',label='Порог')
                for row in range(5):
                    axes[row,column].set_xlim(0,1500. if full else zoom);axes[row,column].set_xlabel('Время от начала окна, мс')
                    if row:axes[row,column].legend(loc='upper right',fontsize=8,framealpha=.8)
            fig.suptitle('Одна зафиксированная цель: начальные часы, поздние часы и новый импорт\n'
                +('Полное окно 1,5 с' if full else 'Увеличение по фактическим событиям и максимумам')
                +'\nСигналы не сдвигались и не пересчитывались; по оси показано время от начала каждого окна. Единицы физически не калиброваны.',fontsize=12)
            stem='nominal_target_clock_'+('full' if full else 'zoom')
            for extension in ('png','svg'):
                path=output/(stem+'.'+extension);fig.savefig(path,dpi=160)
                result['files'].append({'name':path.name,'sha256':sha(path.read_bytes()),'bytes':path.stat().st_size})
            plt.close(fig)
        require(source_closure(source)==runtime['source_closure'],'target_clock_analysis_changed_sdk')
        result.update(analysis_complete=True,input_manifest_sha256=native['manifest']['sha256'],analysis_manifest_sha256=audit['manifest']['sha256'],
            windows=[{k:v for k,v in p.items() if k not in ('rows','physical_identity')} for p in panels],comparisons=comparisons,
            signals_checked_per_comparison=len(signals),samples_per_window=30001,physical_identity_unchanged=True,
            expected_png_review_count=2,visual_review_status='awaiting_actual_png_review',
            independent_initial_trainings=1,nominal_target_repeats_are_not_new_trainings=True,
            full_P7_completed=False,scope='Postprocessing of three already captured nominal-target windows only; does not estimate target variability or change main Test outcomes.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
