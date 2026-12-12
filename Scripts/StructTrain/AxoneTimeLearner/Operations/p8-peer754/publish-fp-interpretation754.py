"""Publish verified752 outputs with explicit applicability of the LT formula."""
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer754-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_FP_interpretation754' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','threshold_change_allowed')),'read_only754')
ctx=support.PeerControl(754,Path(__file__),P,source_files=4)
SOURCE=D/'Reviews/p8-fp-timing752-scientific-01';OUT=D/'Reviews/p8-fp-interpretation754-scientific-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed752/'

def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,threshold_changed=False,
        original752_outputs_modified=False,causal_mechanism_established=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        controller=C/'p8-peer752-aqua3060-01'
        for name in ('verification.json','owner.json'):
            support.need((controller/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_closed752_'+name)
        checked=support.read(controller/'verification.json')
        support.need(support.natural(support.read(controller/'owner.json')) and checked['complete'] is
            checked['all_selected_windows_fully_reread'] is True and checked['dense_scalars_rechecked']==4050135,'actual_closed_full9window752')
        manifest=SOURCE/'manifest.json';record={k:checked['manifest'][k] for k in ('bytes','sha256')}
        support.need(support.record(manifest)==record,'exact752_manifest')
        inventory=support.read(manifest)['files'];support.need(0<len(inventory)<100 and
            sum(row['bytes'] for row in inventory)<=P['maximum_output_bytes'],'bounded_report_inventory')
        for row in inventory:
            relative=Path(row['name']);support.need(not relative.is_absolute() and '..' not in relative.parts and ':' not in row['name'],'safe_report_relative_name')
            source=SOURCE/relative;support.need(support.record(source)=={k:row[k] for k in ('bytes','sha256')},'exact752_member')
            target=OUT/relative;target.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(source,target)
        summary=support.read(SOURCE/'summary.json');cases=[support.read(SOURCE/'Cases'/name) for name in summary['case_files']]
        support.need(len(cases)==9 and all(case['recurrence_checked'] is False for case in cases),'formula_was_not_applied_to_receiver')
        interpretation=[]
        for case in cases:
            support.need(all(case['decoded_zone_parameters'][key] is None for key in ('TimeConstant','UseLTZIntegtation','UseSpikeStabilizer')),
                'actual_receiver_has_no_extra_integrator_parameters')
            plot=case['plot'];support.need(len(plot)==1601 and [r['tick'] for r in plot]==list(range(1601)),'complete_displayed0_80ms_interval')
            interpretation.append(dict(ordinal=case['ordinal'],zone_class=case['actual_zone_node']['class'],
                integrated_zone_formula_applicable=False,displayed_interval_samples=1601,
                displayed_input_potential_max_abs_difference=max(abs(r['lt_input']-r['lt_potential']) for r in plot)))
        support.save(OUT/'interpretation.json',dict(complete=True,scope='Actual receiver LT parameters and plotted interval only',
            rows=interpretation,new_waveform_reads=False,models_executed=False,threshold_changed=False,
            source752_manifest=checked['manifest'],source752_owner=support.ref(controller/'owner.json')))
        report=(OUT/'Report.ru.md').read_text(encoding='utf-8')
        begin=report.index('Для фактически включённых интеграции и стабилизации')
        end=report.index('\n\nПик в окне',begin)
        replacement=('В сохранённом образе LT-зоны получателя отсутствуют параметры TimeConstant, '
            'UseLTZIntegtation и UseSpikeStabilizer. Поэтому проверка формулы дополнительного интегратора '
            'NPulseLTZone не применялась ни к одному из9окон; это явно отмечено recurrence_checked=false. '
            'Интеграцию LT-зон аксонных сегментов нельзя переносить на этот принимающий профиль. '
            'Фактические параметры сохранены в Cases. Совпадение записанного входа и потенциала '
            'дополнительно оценено только на показанном интервале0–80мс и отражено в interpretation.json; '
            'эта дополнительная проверка не объявляется проверкой равенства всех30001отсчётов.')
        corrected=report[:begin]+replacement+report[end:]
        evidence=('Для цели первое пересечение и ответ зарегистрированы на такте694, '
            'для FP19 — также694, для FP59 —691. Максимальное превышение фиксированного порога '
            'составляет соответственно0.0023248747147550236,0.001080419494300558 и '
            '0.00004309806793388604у.е. У FP59 ответ находится ближе к пороговой границе; '
            'это не означает доказанную устойчивость или неустойчивость к возмущениям. '
            'Минимальный размах фронтов четырёх путей равен1такту у цели,12и13тактов у FP '
            '(0.05,0.60и0.65мс). Такой размах описывает совпадения, но сам по себе не доказывает '
            'причину достижения порога. Прочитанный Test не используется для настройки порога.')
        corrected=corrected.replace('## Область вывода','## Область вывода\n\n'+evidence,1)
        (OUT/'Sources/Report752-original.ru.md').write_bytes((SOURCE/'Report.ru.md').read_bytes())
        (OUT/'Sources/manifest752.json').write_bytes(manifest.read_bytes())
        (OUT/'Sources/owner752.json').write_bytes((controller/'owner.json').read_bytes())
        (OUT/'Report.ru.md').write_text(corrected,encoding='utf-8')
        support.need(support.record(manifest)==record and all(support.record(SOURCE/row['name'])==
            {k:row[k] for k in ('bytes','sha256')} for row in inventory),'all_original752_outputs_unchanged')
        members=[dict(name=path.relative_to(OUT).as_posix(),**support.record(path)) for path in sorted(OUT.rglob('*')) if path.is_file()]
        support.save(OUT/'manifest.json',dict(kind='axone_P8_saved_FP_interpretation754_report',files=members,
            source752_manifest=checked['manifest'],models_executed=False,threshold_changed=False,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-FP-timing752'))
        value.update(complete=True,actual_receiver_integrator_formula_not_applicable=True,source752_unmodified=True,
            manifest=support.ref(OUT/'manifest.json'),interpretation=support.ref(OUT/'interpretation.json'))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
