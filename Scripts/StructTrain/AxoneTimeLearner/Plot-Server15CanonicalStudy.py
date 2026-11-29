"""Plot predeclared representative windows of the independently audited complete M4 pilot."""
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

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','analysis-pointer','archive-adapter','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','analysis-producer-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256,'canonical_plot_adapter_changed')
    spec=importlib.util.spec_from_file_location('canonical_plot_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_canonical_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_canonical_study_figures','schema_version':1,'analysis_complete':False,'model_executed':False,
        'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes()),'files':[]}
    try:
        pointers=[]
        for pointer in (args.gate_pointer,args.analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
                maximum_bytes=8*1024**3,maximum_files=20000));pointers.append(read(pointer))
        native,audit=pointers;analysis=read(data/audit['attempt_relative']/'result.json')
        require(native['status']['native_checks_passed'] is True and audit['status']['analysis_complete'] is True and
            analysis['kind']=='axone_canonical_study_analysis' and analysis['analysis_complete'] is True and
            analysis['input_manifest_sha256']==native['manifest']['sha256'] and
            analysis['producer_sha256']==args.analysis_producer_sha256,'canonical_plot_requires_closed_audited_study')
        folder=data/native['attempt_relative']/'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128'
        study=read(folder/'study.json');index={r['id']:r for r in study['index']};records={r['path']:r for r in study['artifacts']}
        checked_index={r['id']:r for r in analysis['checked_windows']}
        def payload(record):
            require(records.get(record['path'])==record,'canonical_plot_undeclared_payload');stored=(folder/record['path']).read_bytes()
            require(len(stored)==record['stored_bytes'] and sha(stored)==record['stored_sha256'],'canonical_plot_stored_hash')
            if record['encoding']=='identity':raw=stored
            else:
                require(record['encoding']=='qt-qcompress-zlib-v1' and len(stored)>4 and
                    int.from_bytes(stored[:4],'big')==record['raw_bytes']<=512*1024**2,'canonical_plot_compression_header')
                stream=zlib.decompressobj();raw=stream.decompress(stored[4:],record['raw_bytes']+1)
                require(stream.eof and not stream.unused_data and not stream.unconsumed_tail,'canonical_plot_extra_or_incomplete_stream')
            require(len(raw)==record['raw_bytes'] and sha(raw)==record['raw_sha256'],'canonical_plot_raw_hash');return raw
        def capture(window,label):
            record=index[window];raw=payload(record['trace'])
            rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''))]
            require(len(rows)==30001,'canonical_plot_incomplete_window')
            threshold=1. if record['phase']=='Train' else checked_index[window]['observed_threshold']
            return {'id':window,'label':label,'rows':rows,'threshold':threshold,'trace_sha256':record['trace']['raw_sha256']}
        train=[r['id'] for r in study['index'] if r['phase']=='Train']
        calibration=[r for r in analysis['checked_windows'] if r['phase']=='Characterization']
        test=[r for r in analysis['checked_windows'] if r['phase']=='independent_Test']
        foil=max((r for r in test if not r['target']),key=lambda r:r['maximum_full'])
        cal_foil=max((r for r in calibration if not r['target']),key=lambda r:r['maximum_full'])
        cal_target=next(r for r in calibration if r['target'])
        candidate_targets=[r for r in analysis['checked_windows'] if r['target'] and r['phase'] in ('Candidate','Confirmation')]
        last_cal=candidate_targets[-1] if candidate_targets else cal_target
        groups=[('training','Начальная и последняя измеренные пробы обучения',
            [(train[0],'Первая проба'),(train[-1],'Последняя проба'),('test0','Зафиксированная модель: цель')]),
            ('calibration','Калибровка: цель и ложный паттерн с наибольшим компараторным пиком',
                [(cal_target['id'],'Характеризация: цель'),(cal_foil['id'],'Характеризация: максимум среди 16 ложных'),
                 (last_cal['id'],'Последняя доступная фаза: цель')]),
            ('independent','Независимая оценка и повтор после нового импорта',
                [('test0','Номинальная цель'),(foil['id'],'Максимум компаратора среди 256 новых ложных'),
                 ('target-replay','Цель после нового импорта')])]
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        require(matplotlib.__version__=='3.10.7','canonical_plot_renderer_changed')
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.grid':True,'grid.alpha':.2})
        counts=analysis['independent_counts'];mode='Обучение и калибровка подтверждены' if analysis['classifier_accepted_before_test'] else 'Диагностическая модель: положительная приёмка обучения/калибровки отсутствует'
        selections=[]
        for stem,title,windows in groups:
            panels=[capture(window,label) for window,label in windows];selections.append({'group':stem,'windows':windows})
            def limits(keys):
                low=min(r[k] for p in panels for r in p['rows'] for k in keys)*1000
                high=max(r[k] for p in panels for r in p['rows'] for k in keys)*1000
                span=max(high-low,1e-8);return low-.06*span,high+.15*span
            soma_limits=limits([f'soma{i}' for i in range(1,5)]);zone_limits=limits(['lt_input','lt_decision'])
            def positive_limits(keys):
                high=max(r[k] for p in panels for r in p['rows'] for k in keys)*1000
                high=max(high,1e-8);return -.04*high,1.25*high
            soma_positive=positive_limits([f'soma{i}' for i in range(1,5)]);zone_positive=positive_limits(['lt_input','lt_decision'])
            interesting=.05
            for panel in panels:
                rows=panel['rows'];begin=rows[0]['time']
                for key in ('source',*[f'path{i}' for i in range(1,5)],'lt_output','neuron_output'):
                    high=False
                    for r in rows:
                        if r[key]>.5 and not high:interesting=max(interesting,r['time']-begin)
                        high=r[key]>.5
                for key in ('lt_decision',*[f'soma{i}' for i in range(1,5)]):
                    r=max(rows,key=lambda r:r[key]);interesting=max(interesting,r['time']-begin)
            zoom_end=min(1500.,max(100.,1000*(interesting+.05)))
            for full in (True,False):
                fig,axes=plt.subplots(5,3,figsize=(18,17),layout='constrained',gridspec_kw={'height_ratios':[1.6,1.2,1.2,1.4,1.4]})
                for column,panel in enumerate(panels):
                    rows=panel['rows'];begin=rows[0]['time'];x=[1000*(r['time']-begin) for r in rows]
                    raster=['source',*[f'path{i}' for i in range(1,5)],'lt_output','neuron_output']
                    labels=['Обычный источник',*[f'Терминал {i}' for i in range(1,5)],'Выход LT-зоны','Выход нейрона']
                    for i,key in enumerate(raster):axes[0,column].step(x,[2*i+r[key] for r in rows],where='post',lw=1.)
                    axes[0,column].set_yticks([2*i+.5 for i in range(7)],labels,fontsize=8);axes[0,column].set_ylim(13.8,-.4)
                    axes[0,column].set_title(panel['label']+'\n'+panel['id']+f'; θ={panel["threshold"]:.7g}',fontsize=9,pad=10)
                    for i in range(1,5):
                        for row in (1,3):axes[row,column].plot(x,[1000*r[f'soma{i}'] for r in rows],label=f'Участок {i}',lw=1.1,ls=('-','--',':','-.')[i-1])
                    axes[1,column].set_ylim(*soma_limits)
                    axes[3,column].set_ylim(*soma_positive)
                    for key,label,style in (('lt_input','Сырой вход LT','-'),('lt_decision','Компаратор LT','--')):
                        for row in (2,4):axes[row,column].plot(x,[1000*r[key] for r in rows],lw=1.2,ls=style,label=label)
                    axes[2,column].set_ylim(*zone_limits)
                    axes[4,column].set_ylim(*zone_positive)
                    threshold=1000*panel['threshold']
                    for row in (2,4):
                        low,high=axes[row,column].get_ylim()
                        if low<=threshold<=high:axes[row,column].axhline(threshold,ls=':',color='#a33a30',lw=1.,label='Порог')
                        else:axes[row,column].text(.02,.04,'Порог вне диапазона оси',transform=axes[row,column].transAxes,fontsize=8,color='#95342b')
                    axes[1,column].set_ylabel('Потенциалы сомы, 10⁻³ ед. модели');axes[2,column].set_ylabel('Потенциал LT, 10⁻³ ед. модели')
                    axes[3,column].set_ylabel('Сома: положительный масштаб\n10⁻³ ед. модели');axes[4,column].set_ylabel('LT: положительный масштаб\n10⁻³ ед. модели')
                    for row in range(5):axes[row,column].set_xlim(0,1500 if full else zoom_end);axes[row,column].set_xlabel('Время от начала окна, мс')
                    for row in (1,2,3,4):axes[row,column].legend(loc='upper right',fontsize=8,framealpha=.8)
                fig.suptitle(title+'\n'+mode+f'\nОдна номинальная цель: TP={counts["TP"]}, FN={counts["FN"]}; 256 новых ложных: FP={counts["FP"]}, TN={counts["TN"]}\n'
                    +'Пилот: M=4, 25 мс; C=25 пФ; 20 кГц; амплитудный допуск 1%; временной допуск 0,1 мс\n'
                    +('Полное окно 1,5 с' if full else 'Увеличение по фактическим событиям и пикам')+'; физическая калибровка единиц не проверена',fontsize=12)
                name=stem+('_full' if full else '_zoom')
                for extension in ('png','svg'):
                    path=output/(name+'.'+extension);fig.savefig(path,dpi=160)
                    result['files'].append({'name':path.name,'sha256':sha(path.read_bytes()),'bytes':path.stat().st_size})
                plt.close(fig)
        result.update(analysis_complete=True,pngs=6,selection_rules=selections,input_manifest_sha256=native['manifest']['sha256'],
            analysis_manifest_sha256=audit['manifest']['sha256'],actual_png_visual_review='pending',
            scope='Six illustrative full/zoom views. Counts use the entire declared Test; selected extrema are not a replacement evaluation or a threshold search.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'pngs':result.get('pngs'),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
