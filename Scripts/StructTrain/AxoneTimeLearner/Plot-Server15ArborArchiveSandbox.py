"""Render representative audited M=2 engineering traces on .15, outside Git."""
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
import subprocess
import sys

GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
REPO=Path(r'C:\Projects\nmsdk-axone-timelearner')
SOURCE='Scripts/StructTrain/AxoneTimeLearner/Plot-Server15ArborArchiveSandbox.py'


def need(value,reason):
    if not value:raise RuntimeError('arbor_figure_'+reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(path):return json.loads(Path(path).read_bytes())


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--configuration',type=Path,required=True)
    p.add_argument('--configuration-sha256',required=True);p.add_argument('--archive-adapter',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','server15_required')
    need(sha(a.configuration.read_bytes())==a.configuration_sha256,'configuration_changed');c=read(a.configuration)
    code=Path(__file__).read_bytes()
    registered=subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(REPO),'show',c['plotter_source_commit']+':'+SOURCE])
    need(code==registered and sha(code)==c['plotter_sha256'] and
        sha(a.archive_adapter.read_bytes())==c['archive_adapter_sha256'],'unregistered_tools')
    spec=importlib.util.spec_from_file_location('arbor_figure_archive',a.archive_adapter);seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    data,_,_=seal.root_identity(Path(c['data_root']),c['archive_id'])
    pointer=data/c['analysis_pointer_relative']
    seal.verify(argparse.Namespace(data_root=data,archive_id=c['archive_id'],verify_pointer=pointer,maximum_bytes=64*1024**3,maximum_files=1000000))
    parent=read(pointer);need(parent['manifest']['sha256']==c['analysis_manifest_sha256'],'analysis_parent_changed')
    analysis=read(data/parent['attempt_relative']/'result.json')
    native=data/c['native_pointer_relative'];np=read(native)
    need(analysis['analysis_complete'] is True and analysis['full_P8_accepted'] is False and
        analysis['independent_scope']=='archive_and_sandbox_only' and analysis['raw_samples']==18030 and
        analysis['native_manifest_sha256']==np['manifest']['sha256'] and analysis['native_pointer_sha256']==sha(native.read_bytes()),'analysis_scope')
    folder=data/np['attempt_relative']/'native-gate/native/AxoneNativeProbe';rows={r['test']:r for r in analysis['rows']}
    old=c['archive_case'];private=c['sandbox_case'];need(old in rows and private in rows,'unknown_audited_case')
    inputs=[]
    def trace(case,name,record):
        path=folder/case/(name+'.csv');raw=path.read_bytes();need(sha(raw)==record['csv_sha256'],'raw_trace_changed')
        inputs.append({'native_relative':path.relative_to(data).as_posix(),'bytes':len(raw),'sha256':sha(raw)})
        reader=csv.DictReader(io.StringIO(raw.decode()));values={k:[] for k in reader.fieldnames}
        for row in reader:
            for key in values:values[key].append(float(row[key]))
        need(len(values['tick'])==601,'raw_window_changed');return values
    before=trace(old,'before_import',rows[old]['traces'][0]);after=trace(old,'after_import',rows[old]['traces'][1])
    live=trace(private,'working_reference',rows[private]['traces'][0])
    candidate=trace(private,'sandbox-trace',rows[private]['traces'][1])
    untouched=trace(private,'working_without_another_reset',rows[private]['traces'][2])
    def difference(first,second):
        need(first.keys()==second.keys(),'comparison_dimensions')
        return max(abs(a0-b0) for key in first for a0,b0 in zip(first[key],second[key]))
    residuals={'after_import':difference(before,after),'private_environment':difference(live,candidate),
        'working_without_another_reset':difference(live,untouched)}
    need(set(residuals.values())=={0.},'audited_signal_mismatch')
    output=(data/'Experiments'/c['output_id']).resolve()
    need(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_external_output_required');output.mkdir()
    os.environ['MPLCONFIGDIR']=str(data/'AnalysisScratch'/'mpl-arbor-archive-sandbox')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,gridspec_kw={'height_ratios':[1.2,1.3,1.]})
    t=[v*1000 for v in before['time']]
    for key,offset,color in (('source',2.4,'#303030'),('first',1.2,'#176caa'),('last',0.,'#d77518')):
        axes[0].step(t,[v+offset for v in before[key]],where='post',color=color,lw=1.2)
    axes[0].set_yticks([0.,1.2,2.4],['Last','First','Источник']);axes[0].set_ylim(-.15,3.55)
    axes[0].set_title('Два исходных импульса и выходы участков; вертикальные сдвиги только для показа',fontsize=10)
    axes[1].plot(t,before['r1_soma1'],color='#176caa',label='Получатель 1: 86 МОм',lw=1.5)
    axes[1].plot(t,before['r2_soma1'],color='#d77518',label='Получатель 2: 43 МОм',lw=1.5)
    axes[1].set_ylabel('Потенциал Soma1\n(единицы модели)');axes[1].legend(loc='upper right',frameon=False)
    for first,second,color,label in ((before,after,'#176caa','После импорта'),(live,candidate,'#d77518','Частное окружение'),
        (live,untouched,'#23794a','Рабочая сеть без нового Reset')):
        axes[2].plot(t,[a0-b0 for a0,b0 in zip(first['r2_soma1'],second['r2_soma1'])],label=label,color=color,lw=1.2)
    axes[2].set_ylim(-1e-15,1e-15);axes[2].set_ylabel('Разность потенциалов');axes[2].legend(loc='upper right',frameon=False,fontsize=9)
    axes[2].set_xlabel('Время, мс')
    for axis in axes:axis.grid(alpha=.2);axis.set_xlim(0,300)
    fig.suptitle('Аксонное дерево: сохранение записанных сигналов (инженерный вход M=2)',fontsize=12,y=.985)
    fig.text(.5,.015,'Диагностика прошедшей части отрицательного native gate. Обучение M=4 и весь P8 этим рисунком не подтверждаются.',
        ha='center',fontsize=8)
    fig.subplots_adjust(left=.12,right=.98,top=.93,bottom=.09,hspace=.32)
    files=[]
    for extension in ('png','pdf'):
        path=output/('arbor-archive-sandbox.'+extension);fig.savefig(path,dpi=180)
        files.append({'path':path.name,'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())})
    plt.close(fig)
    result={'kind':'axone_arbor_archive_sandbox_figures','schema_version':1,'analysis_complete':True,'models_executed':False,
        'full_P8_accepted':False,'input_scope':analysis['input_scope'],'analysis_manifest_sha256':parent['manifest']['sha256'],
        'plotter_source_commit':c['plotter_source_commit'],'producer_sha256':sha(code),'matplotlib_version':matplotlib.__version__,
        'plot_scope':'two representative two-receiver engineering cases; independent analysis covers thirty windows',
        'maximum_absolute_difference':residuals,'inputs':inputs,'figures':files}
    (output/'plot-producer.py').write_bytes(code);(output/'configuration.json').write_bytes(a.configuration.read_bytes())
    (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'analysis_complete':True,'output':str(output),'figures':files,'maximum_absolute_difference':residuals}))


if __name__=='__main__':main()
