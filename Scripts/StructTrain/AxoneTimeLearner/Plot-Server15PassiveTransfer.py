"""Plot every audited passive condition at full and individually enlarged time scales."""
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
import zlib

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def payload(folder,record):
    stored=(folder/record['path']).read_bytes()
    require(len(stored)==record['stored_bytes'] and sha(stored)==record['stored_sha256'],'passive_plot_stored_hash')
    require(record['encoding']=='qt-qcompress-zlib-v1' and len(stored)>4 and
        int.from_bytes(stored[:4],'big')==record['raw_bytes']<=512*1024**2,'passive_plot_compression_header')
    stream=zlib.decompressobj();raw=stream.decompress(stored[4:],record['raw_bytes']+1)
    require(stream.eof and not stream.unused_data and not stream.unconsumed_tail and
        len(raw)==record['raw_bytes'] and sha(raw)==record['raw_sha256'],'passive_plot_raw_hash')
    return raw
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','analysis-pointer','archive-adapter','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','analysis-producer-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256,'passive_plot_adapter_changed')
    spec=importlib.util.spec_from_file_location('passive_plot_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_passive_figures_required');output.mkdir(parents=True)
    result={'kind':'passive_dendritic_transfer_figures','schema_version':1,'analysis_complete':False,'model_executed':False,
        'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes()),'files':[]}
    try:
        pointers=[]
        for pointer in (args.gate_pointer,args.analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
                maximum_bytes=8*1024**3,maximum_files=20000));pointers.append(read(pointer))
        native,audit=pointers;analysis=read(data/audit['attempt_relative']/'result.json')
        require(native['status']['native_checks_passed'] is True and audit['status']['analysis_complete'] is True and
            analysis['kind']=='passive_dendritic_transfer_analysis' and analysis['analysis_complete'] is True and
            analysis['input_manifest_sha256']==native['manifest']['sha256'] and
            analysis['producer_sha256']==args.analysis_producer_sha256 and len(analysis['rows'])==20,
            'passive_plot_requires_closed_audited_study')
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        require(matplotlib.__version__=='3.10.7','passive_plot_renderer_changed')
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.grid':True,'grid.alpha':.2})
        def save(fig,stem):
            fig.canvas.draw();renderer=fig.canvas.get_renderer();legend_count=0
            for axis in fig.axes:
                legend=axis.get_legend()
                if legend is None:continue
                box=legend.get_window_extent(renderer);legend_count+=1
                for panel in fig.axes:
                    require(not box.overlaps(panel.bbox),'passive_plot_legend_overlaps_data_panel')
                    labels=[panel.title,panel.xaxis.label,panel.yaxis.label,
                        panel.xaxis.get_offset_text(),panel.yaxis.get_offset_text(),
                        *panel.get_xticklabels(),*panel.get_yticklabels()]
                    for label in labels:
                        if label.get_visible() and label.get_text().strip():
                            require(not box.overlaps(label.get_window_extent(renderer)),
                                'passive_plot_legend_overlaps_axis_text')
            result.setdefault('legend_geometry_checks',[]).append({'stem':stem,'legends':legend_count,'overlap_free':True})
            for extension in ('png','svg'):
                path=output/(stem+'.'+extension);fig.savefig(path,dpi=160,bbox_inches='tight',pad_inches=.18)
                result['files'].append({'name':path.name,'sha256':sha(path.read_bytes()),'bytes':path.stat().st_size})
            plt.close(fig)
        selections=[]
        for suffix,capacity in (('c1000pf',1e-9),('c25pf',25e-12)):
            measured=sorted((r for r in analysis['rows'] if r['capacity_f']==capacity),key=lambda r:r['length'])
            require(len(measured)==10,'passive_plot_condition_inventory')
            for group in (measured[:5],measured[5:]):
                panels=[]
                for record in group:
                    folder=data/native['attempt_relative']/'native-gate/native/PassiveDendriticTransfer'/record['id']
                    study=read(folder/'study.json');index={r['path']:r for r in study['artifacts']}
                    raw=payload(folder,index['single-pulse.csv.zlib'])
                    require(sha(raw)==record['primary_csv_sha256'],'passive_plot_trace_lineage')
                    rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(io.StringIO(raw.decode(),newline=''))]
                    require(len(rows)==30001,'passive_plot_incomplete_trace');panels.append((record,rows))
                def limits(keys):
                    low=min(r[k] for _,rows in panels for r in rows for k in keys)*1000
                    high=max(r[k] for _,rows in panels for r in rows for k in keys)*1000
                    span=max(high-low,1e-8);return low-.06*span,high+.15*span
                soma_limits=limits([f'soma{i}' for i in range(1,5)]);zone_limits=limits(['lt_input','lt_decision'])
                for full in (True,False):
                    fig,axes=plt.subplots(5,5,figsize=(24,18),gridspec_kw={'height_ratios':[.8,1.3,1.3,1.3,1.3]})
                    fig.subplots_adjust(left=.07,right=.985,bottom=.045,top=.925,wspace=.43,hspace=.58)
                    for column,(record,rows) in enumerate(panels):
                        x=[1000*r['time'] for r in rows];f=record['soma'][0]
                        zoom=min(1500.,max(25.,1000*f.get('half_fall',f['maximum_observed_time'])+max(5.,1000*f.get('fwhm_s',.05))))
                        for i,key in enumerate(('source','lt_output','neuron_output')):
                            axes[0,column].step(x,[2*(2-i)+r[key] for r in rows],where='post',lw=1.)
                        axes[0,column].set_yticks((.5,2.5,4.5),('Выход нейрона','Выход LT','Источник'),fontsize=8);axes[0,column].set_ylim(-.4,5.6)
                        status='Пригодная временная опора' if record['delay_map_eligible'] else 'Нет пригодной временной опоры'
                        axes[0,column].set_title(f'L={record["length"]}; спайков LT: {0 if record["nonspiking"] else "есть"}\n'+status,fontsize=9,pad=10)
                        for i in range(1,5):
                            for a in (axes[1,column],axes[3,column]):
                                a.plot(x,[1000*r[f'soma{i}'] for r in rows],lw=1.,ls=('-','--',':','-.')[i-1],label=f'Участок {i}')
                        for key,label,style in (('lt_input','Сырой вход LT','-'),('lt_decision','Компаратор LT','--')):
                            for a in (axes[2,column],axes[4,column]):a.plot(x,[1000*r[key] for r in rows],lw=1.,ls=style,label=label)
                        axes[1,column].set_ylim(*soma_limits);axes[2,column].set_ylim(*zone_limits)
                        for a,keys in ((axes[3,column],[f'soma{i}' for i in range(1,5)]),(axes[4,column],['lt_input','lt_decision'])):
                            maximum=max(r[k] for r in rows for k in keys)*1000
                            a.set_ylim(-.04*max(maximum,1e-8),1.25*max(maximum,1e-8))
                        for row,label in ((1,'Сома: общий масштаб'),(2,'LT: общий масштаб'),(3,'Сома: положительный масштаб'),(4,'LT: положительный масштаб')):
                            axes[row,column].set_ylabel(label+'\n10⁻³ ед. модели')
                            axes[row,column].legend(loc='lower left',bbox_to_anchor=(0,1.08),ncol=2,
                                fontsize=7,framealpha=.95,borderaxespad=0,columnspacing=.7,labelspacing=.2)
                        for row in range(5):axes[row,column].set_xlim(0,1500. if full else zoom);axes[row,column].set_xlabel('Время после сброса, мс')
                        axes[3,column].text(.02,.04,f'Наблюдаемый максимум: {f["maximum_observed_raw"]:.5g}',transform=axes[3,column].transAxes,fontsize=8)
                    fig.suptitle(f'Пассивные пути: ёмкость {capacity*1e12:g} пФ; один импульс на каждом из четырёх путей; θ=1\n'
                        +('Полное окно 1,5 с' if full else 'Увеличение каждого условия по измеренному отклику')
                        +'\nПолные масштабы общие для пяти столбцов; положительные масштабы отдельные. Единицы физически не калиброваны.',fontsize=12)
                    stem=f'{suffix}_lengths{group[0]["length"]}-{group[-1]["length"]}_'+('full' if full else 'zoom');save(fig,stem)
                selections.append({'capacity':suffix,'conditions':[r['id'] for r in group],'full_and_zoom':True})
            fig,axes=plt.subplots(3,1,figsize=(12,11),layout='constrained')
            eligible=[r for r in measured if r['delay_map_eligible']]
            for key,a,label,scale in (('measured_extra_peak_delay_s',axes[0],'Добавочная задержка максимума, мс',1000),
                ('peak_amplitude',axes[1],'Амплитуда отклика сомы, ед. модели',1),('fwhm_s',axes[2],'Полуширина отклика, мс',1000)):
                selected=eligible if key=='measured_extra_peak_delay_s' else [r for r in measured if key in r['soma'][0]]
                a.plot([r['length'] for r in selected],[(r[key] if key in r else r['soma'][0][key])*scale for r in selected],'o',ms=5)
                a.set_xscale('log',base=2);a.set_xticks([r['length'] for r in measured],[str(r['length']) for r in measured]);a.set_ylabel(label);a.set_xlabel('Длина дендритного пути, сегментов')
                if not selected:a.text(.5,.5,'Нет пригодных измерений',transform=a.transAxes,ha='center')
            fig.suptitle(f'Измеренная карта пассивных путей: {capacity*1e12:g} пФ\n'
                f'Временных опор {len(eligible)}/10; пропуски не интерполируются. Допуск короткого пути {measured[0]["comparison_tolerance_s"]*1000:.7g} мс сохраняется.\n'
                'Амплитуды и полуширины показаны, когда измерение завершено; они сами по себе не подтверждают пригодность временной опоры.',fontsize=11)
            save(fig,suffix+'_measured_map')
        require(len(result['files'])==20,'passive_plot_figure_inventory')
        result.update(analysis_complete=True,input_manifest_sha256=native['manifest']['sha256'],
            analysis_manifest_sha256=audit['manifest']['sha256'],selections=selections,full_primary_windows=20,
            expected_png_review_count=10,visual_review_status='awaiting_actual_png_review')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'files':len(result['files']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
