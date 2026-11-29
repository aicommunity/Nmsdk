"""Plot audited composition/growth windows without recalculating or aligning any signal."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','analysis-pointer','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','analysis-producer-sha256'):p.add_argument('--'+name,required=True)
    args=p.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256,'tree_figure_adapter_changed')
    adapter=module(args.archive_adapter,'tree_figure_archive');data,_,_=adapter.root_identity(args.data_root,args.archive_id)
    output=args.output.resolve();require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_tree_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_tree_physical_equivalence_figures','schema_version':1,'analysis_complete':False,'model_executed':False,
            'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes()),'files':[]}
    try:
        pointers=[]
        for pointer in (args.gate_pointer,args.analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,maximum_bytes=8*1024**3,maximum_files=20000));pointers.append(read(pointer))
        native,audit=pointers;analysis=read(data/audit['attempt_relative']/'result.json');gate=data/native['attempt_relative']
        require(native['status']['native_checks_passed'] is True and audit['status']['analysis_complete'] is True and
            analysis['kind']=='axone_tree_physical_equivalence_analysis' and analysis['analysis_complete'] is True and
            analysis['input_manifest_sha256']==native['manifest']['sha256'] and analysis['producer_sha256']==args.analysis_producer_sha256 and
            analysis['actual_windows']==20 and analysis['actual_samples']==900020,'tree_figures_require_complete_independent_audit')
        source=Path(read(gate/'runtime.json')['windows_source_root'])
        payload=module(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py','tree_figure_payload').payload
        config=read(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P2/tree-physical-equivalence-v1/conditions.json')
        checked={c['id']:c for c in analysis['cases']};require(set(checked)=={c['id'] for c in config['cases']},'tree_figure_case_inventory')
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        require(matplotlib.__version__=='3.10.7','tree_figure_renderer_changed')
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.grid':True,'grid.alpha':.2})
        def save(fig,stem):
            for extension in ('png','svg'):
                path=output/(stem+'.'+extension);fig.savefig(path,dpi=160)
                result['files'].append({'name':path.name,'sha256':sha(path.read_bytes()),'bytes':path.stat().st_size})
            plt.close(fig)
        def label(name):return {'Root':'Ствол','Left':'Левая ветвь','Right':'Правая ветвь'}.get(name,'Ветвь '+name.removeprefix('Leaf'))
        groups=[(kind,False) for kind in ('chain','chain_delay','mixed')]+[(kind,True) for kind in ('chain','chain_delay')]
        selections=[]
        for kind,growth in groups:
            selected=[c for c in config['cases'] if c['topology_kind']==kind and c['grow_left'] is growth]
            selected.sort(key=lambda c:(c['frequency_hz'],c['span_ms']) if growth else (c['span_ms'],c['frequency_hz']))
            panels=[]
            for condition in selected:
                folder=gate/'native-gate/native/AxoneTreePhysicalStudy'/condition['id'];study=read(folder/'study.json');records={r['path']:r for r in study['artifacts']}
                for phase in ('before','after') if growth else ('before',):
                    raw=payload(folder,records[phase+'.csv.zlib']);row=next(w for w in checked[condition['id']]['windows'] if w['phase']==phase)
                    require(sha(raw)==row['primary_csv_sha256'],'tree_figure_primary_not_audited')
                    reader=csv.DictReader(io.StringIO(raw.decode(),newline=''));rows=[{k:float(v) for k,v in item.items()} for item in reader]
                    require(len(rows)==condition['samples_per_window'],'tree_figure_incomplete_trace')
                    panels.append((condition,phase,rows,row,condition['topology_after'] if phase=='after' else condition['topology_before']))
            require(len(panels)==4,'tree_figure_four_declared_panels_required')
            membrane=[];zone=[];positive_membrane=0.;positive_zone=0.
            for c,phase,rows,summary,topology in panels:
                for section in topology['sections']:
                    key=f'tree_{section["id"]}_node{section["segments"]}_membrane';membrane.extend(r[key]*1000 for r in rows)
                main=topology['ports'][topology['output_port']];count=next(s['segments'] for s in topology['sections'] if s['id']==main)
                zone.extend(r[f'tree_{main}_node{count}_{suffix}']*1000 for r in rows for suffix in ('lt_input','decision'))
            def limits(values):
                low,high=min(values),max(values);pad=.08*max(high-low,abs(low),abs(high),1e-8);return low-pad,high+pad
            membrane_limits=limits(membrane);zone_limits=limits([*zone,20.])
            positive_membrane=max(max(membrane),1e-8);positive_zone=max(max(zone),20.,1e-8)
            for full in (True,False):
                fig,axes=plt.subplots(5,4,figsize=(22,18),layout='constrained',gridspec_kw={'height_ratios':[1.25,1,1,1,1]})
                for column,(c,phase,rows,summary,topology) in enumerate(panels):
                    time=[r['time']*1000 for r in rows];sections=topology['sections'];count_fields=['source',*[f'tree_{s["id"]}_output' for s in sections]]
                    last_events=[i for key in count_fields for i,r in enumerate(rows) if r[key]==1.]
                    peaks=[max(range(len(rows)),key=lambda i:rows[i][f'tree_{s["id"]}_node{s["segments"]}_membrane']) for s in sections]
                    end=max([0,*last_events,*peaks]);zoom=min(1500.,time[end]+max(15.,.15*max(time[end],1.)))
                    axes[0,column].plot(time,[-.35*r['source'] for r in rows],color='black',lw=1)
                    names=['Генератор']
                    for j,section in enumerate(sections):
                        name=section['id'];nodes=section['segments'];color=f'C{j}'
                        names.append(label(name))
                        for side,style in (('tree','-'),('explicit','--')):
                            axes[0,column].plot(time,[j+1-.35*r[side+'_'+name+'_output'] for r in rows],style,color=color,lw=1)
                            values=[r[f'{side}_{name}_node{nodes}_membrane']*1000 for r in rows]
                            for a in (axes[1,column],axes[3,column]):a.plot(time,values,style,color=color,lw=1,
                                label=label(name)+f', узел {nodes}'+(' (дерево)' if side=='tree' else ' (явная)'))
                    axes[0,column].set_yticks(range(len(names)),names);axes[0,column].invert_yaxis()
                    main=topology['ports'][topology['output_port']];nodes=next(s['segments'] for s in sections if s['id']==main)
                    for suffix,color,title in (('lt_input','C0','Сырой LT-вход'),('decision','C1','Компаратор LT')):
                        for side,style in (('tree','-'),('explicit','--')):
                            for a in (axes[2,column],axes[4,column]):a.plot(time,[r[f'{side}_{main}_node{nodes}_{suffix}']*1000 for r in rows],
                                style,color=color,lw=1,label=title+(' (дерево)' if side=='tree' else ' (явная)'))
                    for a in (axes[2,column],axes[4,column]):a.axhline(20.,color='firebrick',ls=':',lw=1,label='Порог 20·10⁻³')
                    axes[1,column].set_ylim(*membrane_limits);axes[2,column].set_ylim(*zone_limits)
                    axes[3,column].set_ylim(-.04*positive_membrane,1.25*positive_membrane);axes[4,column].set_ylim(-.04*positive_zone,1.25*positive_zone)
                    phase_label=('До роста' if phase=='before' else 'После роста') if growth else f'Пачка {c["span_ms"]} мс'
                    counts='/'.join(str(summary['front_counts']['tree_'+s['id']+'_output']) for s in sections)
                    axes[0,column].set_title(f'{phase_label}; {c["frequency_hz"]//1000} кГц\nФронты выходов участков: {counts}',fontsize=10)
                    for r in range(5):axes[r,column].set_xlim(0,1500. if full else zoom);axes[r,column].set_xlabel('Время от начала окна после сброса, мс')
                    for r,text in ((1,'Мембраны конечных узлов'),(2,'LT конечного узла main'),(3,'Мембраны: положительный масштаб'),(4,'LT: положительный масштаб')):
                        axes[r,column].set_ylabel(text+'\n10⁻³ ед. модели');axes[r,column].legend(loc='upper right',fontsize=6.5,framealpha=.85)
                title={'chain':'Цепи без FIFO-звеньев','chain_delay':'Цепи с FIFO-задержками','mixed':'Общий ствол и четыре частные ветви'}[kind]
                fig.suptitle(title+(' — рост левой ветви 3 → 7' if growth else ' — дерево и явная схема')+'\n'
                    +('Полное окно 1,5 с' if full else 'Увеличение каждого окна по фактическим событиям и максимумам')+'; M=4; узлы 25 пФ / 1,44 мс\n'
                    'Сплошные линии — дерево, штриховые — явная схема. Исходные сигналы не сдвигались.\n'
                    'Все соответствующие ряды проверены побитно; повтор одной структуры не является независимым обучением. Единицы физически не калиброваны.',fontsize=12)
                stem=kind+('_growth' if growth else '')+('_full' if full else '_zoom');save(fig,stem)
            selections.append({'topology_kind':kind,'growth':growth,'windows':[{'case':c['id'],'phase':phase} for c,phase,_,_,_ in panels]})
        require(len(result['files'])==20,'tree_figure_inventory_incomplete')
        result.update(analysis_complete=True,input_manifest_sha256=native['manifest']['sha256'],analysis_manifest_sha256=audit['manifest']['sha256'],
                      selections=selections,scope='Audited composition/growth signals; not training, classification or physiological validation.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'files':len(result['files']),'error':result.get('error')}));return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
