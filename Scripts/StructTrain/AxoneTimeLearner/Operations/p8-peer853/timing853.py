"""Descriptive timing in the entire original Test25. No replay or threshold tuning."""
import csv
import os
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer853-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_FP_timing853' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed','new_claims_allowed')) and
    P['maximum_selected_windows']==257 and P['post_hoc'],'finite853_saved_data_scope')
ctx=support.PeerControl(853,Path(__file__),P,source_files=6)
OUT=D/'Reviews/p8-fp-timing853-scientific-01';ACCEPTED=D/'Reviews/p8-whole-Evaluation527-reading-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-evaluation525527/'

def comparison(cases):
    need=support.need
    tn=[q for q in cases if q['classification']=='TN']
    need(len(tn)==254 and len(cases)==257 and len({q['threshold'] for q in cases})==1,'panel')
    need(all(q['first_threshold_crossing_tick']==q['first_response_tick'] and
        q['native_neuron_onset_ticks']==([] if q['classification']=='TN' else [q['first_response_tick']])
        for q in cases),'frozen_response')
    result=[]
    for i in [0,19,59]:
        a=cases[i]
        narrow=[q for q in tn if q['span']<=a['span']]
        active=[q for q in tn if q['active']>=a['active']]
        both=[q for q in narrow if q['active']>=a['active']]
        result.append(dict(ordinal=i,span=a['span'],active=a['active'],TN_equal_or_narrower=len(narrow),
            TN_as_many_active=len(active),TN_both=len(both),both_ordinals=[q['ordinal'] for q in both],
            narrower_ordinals=[q['ordinal'] for q in narrow],TN_strictly_narrower=sum(q['span']<a['span'] for q in tn)))
    need([q['span'] for q in result]==[1,12,13],'earlier787')
    return dict(complete=True,rows=result,TN_minimum_span=min(q['span'] for q in tn),
        TN_maximum_potential=max(q['peak_potential'] for q in tn),threshold=cases[0]['threshold'],
        post_hoc=True,new_classifications=False,causal_effect_measured=False)


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,threshold_changed=False,
        new_claims_created=False,causal_mechanism_established=False,full_audit_complete=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('Tables','Sources'):(OUT/name).mkdir()
        input_records={}
        for name in ('verification.json','owner.json','independent-reading.json','closed-provenance.json'):
            path=ACCEPTED/name;input_records[name]=support.record(path)
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_accepted527_'+name)
            (OUT/'Sources'/name).write_bytes(path.read_bytes())
        accepted=support.read(ACCEPTED/'verification.json')
        support.need(support.natural(support.read(ACCEPTED/'owner.json')) and accepted['complete'] is
            accepted['all_Evaluation_windows_and_native_frames_independently_read'] is True,'full_closed527')
        old_path=OWN/'read-whole-frozen-evaluation527.py'
        support.need(old_path.read_bytes()==(C/'p8-reading527-source-01'/old_path.name).read_bytes(),'unchanged_original527_reader')
        old=support.load('FP853_original527',old_path);_,policy,parent,context=old.declaration()
        condition,old522,old_context,before=old.provenance(policy,parent,context)
        module=old.reader_context();retained=old_context[5];request=old_context[9]
        def exact_input(key):
            row=condition['input_records'][key];path=retained.OLD_INPUTS/row['workspace_path']
            support.need(support.record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_original_panel_input');return path.read_bytes()
        source=request.strict(exact_input('evaluation'));request.evaluation.validate(source,exact_input('panel'),exact_input('corpus'))
        freeze=support.read(old522.CAL/'evaluation-freeze.json');all_rows=support.read(ACCEPTED/'independent-reading.json')['rows']['R01']
        rows=[r for r in all_rows if r['phase']=='IndependentTest'];trials=source['phases'][0]['trials']
        feature=support.load('FP853_saved_features',OWN/'p8_saved_fp_features.py');selected=feature.selection(trials,rows)
        study=module.Study(old.WINDOW);store=old.WINDOW.parent/'P8ScientificEvaluationStore';cases=[];files=[];total_scalars=0
        for ordinal in range(257):
            entry=study.json('IndependentTest_'+str(ordinal)+'.json');requests=module.requests(source,freeze,'IndependentTest',ordinal)
            audit=module.audit_window(store,entry['window_reference'],requests=requests,phase='IndependentTest',ordinal=ordinal)
            support.need(audit['calibration_loadable'] is True,'full_saved_window_loadable')
            packet=module.values(store,entry['window_reference'])
            checked=module.evaluate_window(study.root,entry,packet,source,freeze,'IndependentTest',ordinal)
            support.need(checked['rows']==[rows[ordinal]],'same_full_independent527_row')
            case=feature.features(study.root,entry,packet,rows[ordinal]['threshold'])
            case.update(ordinal=ordinal,sample_id=rows[ordinal]['sample_id'],classification=rows[ordinal]['classification'],
                source_ticks=trials[ordinal]['source_ticks'],source_ISI_s=trials[ordinal]['isi_s'],
                source_interval_ticks=feature.intervals(trials[ordinal]),all_dense_and_native_scalars_rechecked=checked['scalars'])
            events=case['terminal_events'];quartet=case['minimum_quartet_onset_ticks']
            ports=[[e['onset_tick'] for e in f] for f in events]
            lefts=sorted(set(t for f in ports for t in f))
            alt=min(max(min(t for t in f if t>=a) for f in ports)-a
                for a in lefts if all(f[-1]>=a for f in ports))
            support.need(alt==case['minimum_four_path_onset_span_ticks'] and
                rows[ordinal]['terminal_packet_counts']==list(map(len,ports)) and
                case['native_neuron_onset_ticks']==rows[ordinal]['native_spike_onset_ticks'],'same_events')
            row={k:case[k] for k in ('ordinal','sample_id','classification','source_ticks','threshold',
                'peak_potential','peak_minus_threshold','first_threshold_crossing_tick','first_response_tick',
                'native_neuron_onset_ticks','pre_first_response_peak')}
            row.update(span=alt,active=case['max_simultaneous_high_terminal_paths'],quartet=quartet,
                ranks=[p.index(t)+1 for p,t in zip(ports,quartet,strict=True)],terminal_counts=list(map(len,ports)),
                before_response=max(quartet)<case['first_response_tick'] if case['first_response_tick'] is not None else None)
            cases.append(row);total_scalars+=checked['scalars']
            del packet
        _,_,_,after=old.provenance(policy,parent,context)
        support.need(after==before and all(support.record(ACCEPTED/name)==record for name,record in input_records.items()),'all_original_provenance_unchanged')
        summary=comparison(cases)
        summary.update(dense_scalars_rechecked=total_scalars,source=input_records,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],original_selection=selected)
        support.save(OUT/'summary.json',summary)
        with (OUT/'Tables/timing.csv').open('x',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(cases[0]));writer.writeheader();writer.writerows(cases)
        text=['# Время прихода импульсов и ложные ответы на 25 мс','',
            'По всем 257 сохранённым предъявлениям заново прочитаны временные ряды. '
            'Классификация и порог взяты из исходной проверки. Для каждого окна выбрано '
            'по одному фронту с каждого из четырёх окончаний так, чтобы размах времён был минимальным. '
            'Выбор выполнен после опыта и не описывает механизм принятия решения нейроном.','',
            'В таблице приведено число правильно отвергнутых примеров из 254, '
            'у которых соответствующий признак выражен не слабее, чем в указанном окне. '
            'Максимум числа одновременно активных окончаний определён по всем отсчётам. '
            'Он может приходиться на другое время, чем выбранная четвёрка.','',
            '| Окно | Размах, такты | Активных окончаний в максимуме | Размах не больше | Активных не меньше | Оба признака |',
            '|---|---:|---:|---:|---:|---:|']
        for q in summary['rows']:
            label='Цель' if not q['ordinal'] else 'Ложный ответ '+str(q['ordinal'])
            text.append('| '+label+' | '+' | '.join(str(q[k]) for k in
                ('span','active','TN_equal_or_narrower','TN_as_many_active','TN_both'))+' |')
        text.extend(['','Один такт равен 0,05 мс. Размах 12 тактов соответствует 0,60 мс, '
            '13 тактов — 0,65 мс. Номера окон начинаются с нуля. '
            'На обоих ложных примерах произошёл один разряд получателя. '
            'Первое пересечение порога совпало с началом разряда.','',
            'Это описание фиксированной панели с одной целью и 256 отрицательными примерами. '
            'Причинный вклад отдельного импульса не измерялся. По этим данным нельзя '
            'выбирать новый порог или подтверждать изменение модели.','',
            '[Все окна и признаки](Tables/timing.csv). Время указано в тактах, потенциал в условных единицах. '
            'Порядковые номера фронтов внутри каждого пути начинаются с единицы. '
            'В столбце before_response указано, пришли ли все четыре выбранных фронта до ответа. '
            'У окон без ответа это поле пустое.'])
        (OUT/'Report.ru.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
        members={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        support.need(len(members)==7 and sum(r['bytes'] for r in members.values())<4*1024**2,'size')
        ctx.declaration()
        value.update(complete=True,rows=summary['rows'],TN_minimum_span=summary['TN_minimum_span'],
            windows=len(cases),dense_scalars_rechecked=total_scalars,original_provenance_unchanged=True,
            manifest=support.save(OUT/'manifest.json',dict(files=members,post_hoc=True,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-13-P8-FP-timing853')))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
