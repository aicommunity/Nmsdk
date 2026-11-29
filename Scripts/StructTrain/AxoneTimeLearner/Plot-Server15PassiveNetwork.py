"""Render accepted passive N!=M capture and exact heterogeneous archive replay."""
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
    for name in ('data-root','gate-pointer','archive-analysis-pointer','readout-analysis-pointer','archive-adapter','output'):parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','archive-producer-sha256','readout-producer-sha256'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'passive_plot_archive_adapter_changed')
    spec=importlib.util.spec_from_file_location('passive_plot_archive',args.archive_adapter);adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_passive_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_passive_network_figures','schema_version':1,'analysis_complete':False,'scientific_verdict':None,
        'model_executed':False,'training':False,'classification':False,'png_visual_qa_performed':False,
        'producer_sha256':sha(Path(__file__)),'auxiliary_process_provenance':'not_captured','files':[],'views':[]}
    try:
        for pointer in (args.gate_pointer,args.archive_analysis_pointer,args.readout_analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,maximum_bytes=8*1024**3,maximum_files=20000))
        gp,ap,rp=[read(p) for p in (args.gate_pointer,args.archive_analysis_pointer,args.readout_analysis_pointer)]
        gate=data/gp['attempt_relative'];archive=read(data/ap['attempt_relative']/'result.json');readout=read(data/rp['attempt_relative']/'result.json')
        require(gp['status']['native_checks_passed'] is True and gp['status']['process_closure']=='bound_windows_job_closed' and
            ap['status']['analysis_complete'] is True and rp['status']['analysis_complete'] is True and
            archive['analysis_complete'] is True and readout['analysis_complete'] is True and
            archive['kind']=='axone_network_archive_analysis' and readout['kind']=='axone_native_readout_analysis' and
            archive['producer_sha256']==args.archive_producer_sha256 and readout['producer_sha256']==args.readout_producer_sha256 and
            archive['input_manifest_sha256']==readout['input_manifest_sha256']==gp['manifest']['sha256'],'matching_closed_passive_audits_required')
        copied=next(r for r in archive['rows'] if r['role']=='same_storage');child=next(r for r in archive['rows'] if r['role']=='fresh_process')
        replay_hashes=[copied['before']['csv_sha256'],copied['after']['csv_sha256'],child['original']['csv_sha256'],child['child_csv_sha256']]
        require(copied['all_raw_bytes_equal'] is True and child['all_raw_bytes_equal'] is True and len(set(replay_hashes))==1,'passive_replay_not_four_equal_windows')
        groups=[('passive',readout['rows'][0],'AxoneNativeProbe','Пассивное наблюдение: три входных импульса и два пути',
                 'Задержки фиксированы вручную; обучение и распознавание не выполнялись.'),
            ('archive',copied['before'],'AxoneNativeProbe','Архив полной неоднородной схемы и холодный повтор',
             'Четыре полные таблицы до/после импорта и в новом процессе побайтово совпали; показана исходная.\n'
             'Индивидуальные параметры: Delay1 первого пути 7 мс; C первого канала 2,5 нФ; R второго синапса 43 МОм.')]
        os.environ['MPLCONFIGDIR']=str(data/'PythonPackageCache/matplotlib3107')
        import matplotlib
        require(matplotlib.__version__=='3.10.7','declared_passive_renderer_required');matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
        for name,checked,directory,title,note in groups:
            raw=gate/'native-gate/native'/directory/Path(checked['metadata_relative']).with_suffix('.csv')
            require(sha(raw)==checked['csv_sha256'] and checked['samples']==601 and checked['source_count']==3 and
                checked['path_count']==2 and checked['terminal_counts']==[3,3] and checked['neuron_event_count']==0,'passive_plot_primary_changed')
            with raw.open(encoding='utf-8',newline='') as stream:rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(stream)]
            require(len(rows)==601 and all(int(r['tick'])==i and abs(r['time']-i/2000.)<=1e-12 for i,r in enumerate(rows)),'passive_plot_full_clock_required')
            times=[r['time']*1000 for r in rows]
            for view,limits in (('full',(0,300)),('zoom',(0,180))):
                fig,axes=plt.subplots(4,1,figsize=(14,10),sharex=True,gridspec_kw={'height_ratios':[1.4,1.5,1.2,1.]})
                fig.subplots_adjust(left=.09,right=.81,bottom=.13,top=.89,hspace=.22);fig.suptitle(title+'\n2 кГц; 601 отсчёт полного окна; обычный генератор; вся пачка на каждом пути',fontsize=13,y=.97)
                for index,key in enumerate(('source','path1','path2')):
                    axes[0].step(times,[r[key]+1.5*index for r in rows],where='post',label='Источник' if index==0 else f'Терминаль {index}')
                axes[0].set_yticks([.5,2.,3.5],['И','1','2']);axes[0].set_ylabel('Импульсы\n(разнесены)')
                for index in (1,2):axes[1].plot(times,[r[f'soma{index}']*1000 for r in rows],label=f'Сома {index}')
                axes[1].set_ylabel('Сома, 10⁻³ ед. модели');axes[2].plot(times,[r['lt_input']*1000 for r in rows],label='Фактический LT-вход',color='#333333')
                axes[2].set_ylabel('LT-вход, 10⁻³ ед. модели');axes[3].step(times,[r['neuron_output'] for r in rows],where='post',label='Выход нейрона',color='#b2182b')
                axes[3].set_ylabel('Выход');axes[3].set_ylim(-.1,1.1);axes[3].set_xlabel('Время от начала окна, мс')
                for axis in axes:
                    axis.set_xlim(*limits);axis.grid(alpha=.22);axis.legend(loc='upper left',bbox_to_anchor=(1.01,1.),fontsize=8)
                    for event in checked['source_events']:axis.axvline(event['onset_tick']/2.,lw=.7,color='#888888',alpha=.2)
                fig.text(.09,.035,note+'\nПолное наблюдение и молчание выхода не являются подтверждением обучения или классификации.',fontsize=9)
                for extension in ('png','svg'):
                    path=output/f'{name}_{view}.{extension}';fig.savefig(path,dpi=150,facecolor='white')
                    result['files'].append({'name':path.name,'bytes':path.stat().st_size,'sha256':sha(path)})
                plt.close(fig)
            result['views'].append({'name':name,'source_csv_sha256':sha(raw),'source_events':checked['source_events'],
                'terminal_events':checked['terminal_events'],'neuron_event_count':checked['neuron_event_count']})
        require(len(result['files'])==8 and sum(f['name'].endswith('.png') for f in result['files'])==4,'passive_figure_inventory_incomplete')
        result.update(analysis_complete=True,gate_manifest_sha256=gp['manifest']['sha256'],archive_analysis_manifest_sha256=ap['manifest']['sha256'],
            readout_analysis_manifest_sha256=rp['manifest']['sha256'],renderer_version=matplotlib.__version__,actual_png_review_required=True)
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'files':len(result['files']),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
