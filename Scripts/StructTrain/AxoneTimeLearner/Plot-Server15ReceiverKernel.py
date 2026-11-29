"""Render full and enlarged views of four independently audited short-receiver references."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','analysis-pointer','archive-adapter','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','analysis-producer-sha256'):
        parser.add_argument('--'+name,required=True)
    args=parser.parse_args()
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter)==args.archive_adapter_sha256,'kernel_figure_adapter_changed')
    spec=importlib.util.spec_from_file_location('kernel_figure_archive',args.archive_adapter)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_kernel_figures_required');output.mkdir(parents=True)
    result={'kind':'axone_receiver_kernel_figures','schema_version':1,'analysis_complete':False,'model_executed':False,
        'scientific_verdict':None,'producer_sha256':sha(Path(__file__)),'files':[]}
    try:
        pointers=[]
        for pointer in (args.gate_pointer,args.analysis_pointer):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=args.archive_id,verify_pointer=pointer,
                maximum_bytes=8*1024**3,maximum_files=20000));pointers.append(read(pointer))
        native,audit=pointers
        require(native['status']['native_checks_passed'] is True and audit['status']['analysis_complete'] is True,
            'kernel_figures_require_successful_closed_native_and_audit')
        analysis=read(data/audit['attempt_relative']/'result.json')
        require(analysis['kind']=='axone_receiver_kernel_analysis' and analysis['analysis_complete'] is True and
            analysis['input_manifest_sha256']==native['manifest']['sha256'] and
            analysis['producer_sha256']==args.analysis_producer_sha256 and len(analysis['rows'])==4,'kernel_figure_audit_lineage')
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        require(matplotlib.__version__=='3.10.7','kernel_figure_renderer_changed')
        plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.grid':True,'grid.alpha':.2})
        for reference in analysis['rows']:
            case=reference['id'];folder=data/native['attempt_relative']/'native-gate/native/AxoneReceiverKernel'/case
            require(sha(folder/'single-pulse.csv')==reference['primary_csv_sha256'],'kernel_figure_primary_changed')
            with (folder/'single-pulse.csv').open(encoding='utf-8',newline='') as stream:
                rows=[{k:float(v) for k,v in r.items()} for r in csv.DictReader(stream)]
            x=[1000*r['time'] for r in rows];f=reference['soma'];count=reference['somas'];capacity=reference['capacity_f']*1e12
            for full in (True,False):
                fig,axes=plt.subplots(5,1,figsize=(12,13),layout='constrained',gridspec_kw={'height_ratios':[.9,1.4,1.4,1.4,1.4]})
                for i,key in enumerate(('source','lt_output','neuron_output')):
                    axes[0].step(x,[2*i+r[key] for r in rows],where='post',lw=1.1,label=key)
                axes[0].set_yticks((.5,2.5,4.5),('Обычный источник','Выход LT-зоны','Выход нейрона'));axes[0].set_ylim(5.6,-.4)
                for i in range(1,count+1):
                    for a in (axes[1],axes[3]):a.plot(x,[1000*r[f'soma{i}'] for r in rows],lw=1.3,ls=('-','--',':','-.')[i-1],label=f'Участок сомы {i}')
                for key,label,style in (('lt_input','Сырой вход LT','-'),('lt_decision','Компаратор LT','--')):
                    for a in (axes[2],axes[4]):a.plot(x,[1000*r[key] for r in rows],lw=1.2,ls=style,label=label)
                axes[1].set_ylabel('Сома, 10⁻³ ед. модели');axes[2].set_ylabel('LT, 10⁻³ ед. модели')
                axes[3].set_ylabel('Сома: положительный масштаб\n10⁻³ ед. модели');axes[4].set_ylabel('LT: положительный масштаб\n10⁻³ ед. модели')
                for a,keys in ((axes[3],[f'soma{i}' for i in range(1,count+1)]),(axes[4],['lt_input','lt_decision'])):
                    maximum=max(r[k] for r in rows for k in keys)*1000;require(maximum>0.,'kernel_figure_no_positive_peak');a.set_ylim(-.04*maximum,1.25*maximum)
                axes[3].hlines(1000*f['half_height'],1000*f['half_rise'],1000*f['half_fall'],color='#b35b21',lw=2.2,label='Измеренная полуширина')
                axes[3].plot([1000*f['half_rise'],1000*f['half_fall']],[1000*f['half_height']]*2,'o',color='#b35b21',ms=4)
                for i,a in enumerate(axes):
                    a.set_xlim(0,400) if full else a.set_xlim(0,max(25.,1000*f['half_fall']+max(5.,1000*f['fwhm_s'])))
                    a.set_xlabel('Время после сброса, мс')
                    if i:a.legend(loc='upper right',fontsize=8,framealpha=.85)
                topology='Общая ветвь' if reference['branch'] else 'Четыре независимых пути'
                fig.suptitle(f'{topology}; ёмкость {capacity:g} пФ; короткий путь L=1\n'
                    f'FWHM={1000*f["fwhm_s"]:.6g} мс; ε={1000*f["suggested_sync_tolerance_s"]:.6g} мс; θ=1; реальных выходных спайков 0\n'
                    +('Полное окно 0–400 мс' if full else 'Увеличение одиночного отклика')+'; физическая калибровка единиц не проверена',fontsize=12)
                stem=case+('_full' if full else '_zoom')
                for extension in ('png','svg'):
                    path=output/(stem+'.'+extension);fig.savefig(path,dpi=160)
                    result['files'].append({'name':path.name,'sha256':sha(path),'bytes':path.stat().st_size})
                plt.close(fig)
        result.update(analysis_complete=True,input_manifest_sha256=native['manifest']['sha256'],
            analysis_manifest_sha256=audit['manifest']['sha256'],actual_png_visual_review='pending',conditions=4,pngs=8,
            scope='Short-path reference only; no training or carrier comparison.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'pngs':result.get('pngs'),'error':result.get('error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
