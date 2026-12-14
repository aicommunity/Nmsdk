"""Refine only the prethreshold zoom of the closed766 scientific report."""
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer767-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_LT_report767_prethreshold_zoom' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','parameter_tuning_allowed')),'visual_only767')
ctx=support.PeerControl(767,Path(__file__),P,source_files=5)
PRIOR=D/'Reviews/p8-leaf766-recovery-scientific-01';OUT=D/'Reviews/p8-leaf767-recovery-scientific-zoom-01'


def render(directory):
    os.environ['MPLCONFIGDIR']=str(ctx.out/'renderer-cache')
    import matplotlib
    support.need(matplotlib.__version__=='3.10.7','qualified_renderer')
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    data=support.read(directory/'plot-data.json');fig,axes=plt.subplots(1,2,figsize=(13,4.7))
    for ax,c in zip(axes,data['late_cases']):
        event=c['onset'];selected=[r for r in c['rows'] if event['tick']-12<=r[0]<=event['tick']]
        support.need(len(selected)==13 and all(r[2]==0. for r in selected),'exact_final13_saved_ticks_no_external_input')
        times=[r[0]/20 for r in selected]
        ax.plot(times,[r[4] for r in selected],color='#333333',label='Записанный мембранный сигнал')
        ax.plot(times,[r[5] for r in selected],color='#e08214',marker='o',ms=2.5,label='Восстановленный LT-потенциал')
        ax.axhline(event['threshold'],color='#238b45',ls='--',label='Порог 0,02')
        ax.axvline(event['tick']/20,color='#b2182b',ls=':',label='Пятый выходной импульс')
        ax.scatter([event['tick']/20],[event['reconstructed_potential']],color='#b2182b',s=24,zorder=5)
        ax.annotate('p = '+format(event['reconstructed_potential'],'.6f'),xy=(event['tick']/20,event['reconstructed_potential']),
            xytext=(-110,-26),textcoords='offset points',arrowprops=dict(arrowstyle='->',lw=.8),fontsize=8)
        ax.set_xlim(times[0]-.02,times[-1]+.07)
        ax.set_title(c['condition']+': '+c['segment']+'; последние 0,6 мс перед включением')
        ax.set_xlabel('Время от начала окна, мс');ax.set_ylabel('Условные единицы модели');ax.grid(alpha=.2);ax.legend(fontsize=8,loc='upper right')
    fig.tight_layout()
    for ext in ('png','svg','pdf'):fig.savefig(directory/'Figures'/('threshold-recrossing.'+ext),dpi=220)
    plt.close(fig)
    support.save(directory/'Sources/zoom-renderer.json',dict(python=sys.version,matplotlib=matplotlib.__version__,backend=matplotlib.get_backend()))


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,parameter_tuning_performed=False,
        primary_scientific_data_modified=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        control=C/'p8-peer766-aqua3060-01';owner=support.read(control/'owner.json');checked=support.read(control/'verification.json')
        support.need(support.natural(owner) and owner['process_times']['creation_filetime']=='134415467894642275' and
            checked['complete'] is checked['original_and_derived_data_unchanged'] is True and
            checked['producer_root']=='3944e0e7524991a4289030bc7794e43744685647','same_closed766_numerical_audit')
        manifest=PRIOR/'manifest.json';support.need(support.record(manifest)==P['original_manifest'],'exact_closed766_manifest')
        old=support.read(manifest);before,total=transport.inventory(PRIOR,32*1024**2,200)
        support.need(before==dict(old['files'],**{'manifest.json':P['original_manifest']}) and
            old['kind']=='axone_scientific_LT_recovery_report','exact_complete_original_scientific_packet')
        replaced={'Figures/threshold-recrossing.'+ext for ext in ('png','svg','pdf')}
        for name,row in old['files'].items():
            if name not in replaced and name not in ('Report.ru.md','source-manifest.json'):
                transport.copy_new(PRIOR/name,OUT/name,row)
        text=(PRIOR/'Report.ru.md').read_text(encoding='utf-8')
        original='На рисунке 2 область повторного пересечения порога увеличена. В обоих'
        replacement=('На рисунке 2 показаны последние 0,6 мс перед повторным включением; '
            'реакция после спайка видна на рисунке 1. В обоих')
        support.need(text.count(original)==1,'one_declared_caption_clarification_only')
        (OUT/'Report.ru.md').write_text(text.replace(original,replacement),encoding='utf-8')
        support.save(OUT/'Sources/visual-revision.json',dict(original_report_manifest=support.ref(manifest),
            numerical_comparison_repeated=False,numerical_findings_changed=False,
            reason='postspike_negative_membrane_response_compressed_threshold_detail_on_shared_axis',
            zoom_includes_final13_samples_before_onset=True,postspike_context_preserved_in_figure1=True))
        python=r'C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe'
        done=subprocess.run([python,'-I','-B',str(Path(__file__)),'--render',str(OUT)],capture_output=True,timeout=180,creationflags=0x08000000)
        support.need(done.returncode==0,'bounded_renderer:'+done.stderr.decode(errors='replace')[:1000])
        support.save(OUT/'source-manifest.json',dict(producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_766_source_manifest=support.ref(PRIOR/'source-manifest.json'),original_766_manifest=support.ref(manifest),
            original_sources=support.read(PRIOR/'source-manifest.json')['sources'],visual_revision_only=True))
        files,total=transport.inventory(OUT,32*1024**2,200)
        support.save(OUT/'manifest.json',dict(kind=old['kind'],schema_version=1,destination=old['destination'],files=files,
            models_executed=False,measured_LT_potential_available=False,causal_intervention_performed=False,full_P8_accepted=False))
        support.need(transport.inventory(PRIOR,32*1024**2,200)[0]==before,'original766_packet_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            report_manifest=support.ref(OUT/'manifest.json'),output_bytes=total,original_report_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--render':render(Path(sys.argv[2]))
    else:raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
