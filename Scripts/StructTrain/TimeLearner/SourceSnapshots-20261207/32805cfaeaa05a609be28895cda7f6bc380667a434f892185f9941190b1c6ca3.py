from pathlib import Path
import os,json,datetime
T=Path(os.environ['TEMP'])
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
D=R/'Docs/StructTrain/TimeLearner'
def load(name):return json.loads((T/name).read_bytes())
def write(name,data):(D/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
s=next(x for x in json.loads((D/'FinalTwoColdHistoriesAccepted-20261205.json').read_bytes())['cases'] if 'Branch-Ns-Fast3' in x['source_case'])
e=load('tl-goal-BranchNsFast-final-terminal-20261205.json')
g=load('tl-goal-BranchNsFast-initial-final-effective-graph-20261205.json')
primary=load('tl-goal-BranchNsFast-primary-current-20261205.json')['terminal.json']
qa=load('tl-goal-BranchNsFast-independent-selected-local-20261205.json')
receipt=qa['receipt.json'];terminal=e['terminal.json']
assert receipt['all_primary_bytes_restored'] and receipt['metrics_recomputed_equal']
binding=receipt['training_role_and_physical_source_bound']
assert receipt['source_training_evidence_checked'] is False
assert binding['prior_full_training_reader_bytes_bound'] and binding['source_model_revision']==s['model_revision']
assert binding['full_training_audit_recomputed_here'] is False and binding['original_process_ownership_reattested'] is False
assert receipt['observations']==24 and receipt['figure_sets']==48
assert primary['members']==receipt['bundle_members']==2653
assert primary['expanded_bytes']==receipt['expanded_bytes']==1735950251
assert terminal['threshold_really_confirmed'] and terminal['protocol']=='historical_same_matrix'
phases={}
for k,v in terminal['phases'].items():
    m=v['metrics']
    phases[k]={'counts':m['pooled_counts'],'model_revision':m['model_revision'],
               'effective_threshold':m['effective_threshold'],
               'spike_lags_from_final_input':v['target_spike_lags_from_last_input'],
               'early_target_spike_count':v['early_target_spike_count'],
               'physical_archive':v['physical_archive'],'native_gate':v['native_gate']}
assert {k:phases['Test']['counts'][k] for k in ('TP','FP','FN','TN')}==dict(TP=1,FP=2,FN=0,TN=5)
assert all(x['closed'] for x in e['groups'])
selected=[]
for v in qa['selected']:
    selected.append(dict(label=v['label'],source=v['path'],bytes=v['size'],sha256=v['sha256'],local_copy=v['local_copy'],actual_visual_review=True))
report=dict(kind='timelearner_Branch_Ns_Fast3_independent_visual_acceptance',schema_version=1,UTC=now,
 source_training={'job_id':'M40-final-Branch-Ns-Fast3-cold-20261204-r1','model_revision':s['model_revision'],
    'outcome':s['training_outcome'],'completed_boundary':s['completed_boundary'],
    'full_history_groups':s['logical_groups'],'full_history_probes':s['native_probes'],
    'sampled_frames':s['sampled_frames'],'primary_bytes':s['primary_bytes'],
    'final_artifacts_rehashed':s['final_artifacts_rehashed'],
    'source_records':{k:s[k] for k in ('source_job','physical_DATA','execution_record','native_process_result','reader_terminal')},
    'initial_model_revision':s['initial_model_revision'],'final_model_matches_initial':s['final_model_matches_initial']},
 effective_model={'profile':'Fast3','class':'TLNativeFast3F2000_Neuron','frequency_hz':2000,
    'additional_LTMembrane':False,'LTZone_present':True,'initial_graph_nodes':g['initial']['nodes'],
    'final_graph_nodes':g['final']['nodes'],'initial_cable_parts':1,'final_cable_parts':241,
    'first_dendrite_initial_ExcSyn_count':1,'first_dendrite_final_ExcSyn_count':13,
    'counts_do_not_describe_other_banks':True,'evidence':'FinalTwoColdHistoriesAccepted-20261205.json and original initial/final semantic_model_identity in the archived DATA'},
 actual_evaluation_job='Jump12-final-BranchNs-Fast3-DATA4-frozen8-20261205-r1',
 actual_terminal_record=e['terminal.json_record'],actual_final_closure=e['final-closure.json_record'],
 protocol=terminal['protocol'],independent_holdout=False,threshold_really_confirmed=True,
 phases=phases,primary_archive_at_publication=primary,
 independent_reader={'job_id':'Worker4-final-BranchNs-Fast3-DATA4-independent24-gallery48-20261205-r1',
    'terminal':qa['terminal_record'],'receipt':qa['terminal.json']['receipt'],
    'bundle_members':receipt['bundle_members'],'expanded_bytes':receipt['expanded_bytes'],
    'observations':receipt['observations'],'metrics_recomputed_equal':True,'figure_sets':receipt['figure_sets'],
    'cache':receipt['cache'],'cache_manifest':qa['cache_manifest_record'],
    'source_training_evidence_checked':receipt['source_training_evidence_checked'],
    'training_role_and_physical_source_bound':binding,
    'negative_source_bindings':qa['negative-source-bindings.json']},
 selected_figures=selected,selected5_manually_reviewed=True,all48_figures_manually_reviewed=False,
 visual_findings=['Readable complete2s windows, actual input events and separate LTZone decision signal with real threshold.',
    'Target has one registered crossing3ms after final stimulus; no early target spike.',
    'FP and TN traces retained; selected FP is phasea-row-4, selected TN phasea-row-1, chosen from actual classification IDs.',
    'Native-sample detail around480–486ms shows actual threshold crossing, spike marker and subsequent recharge without downsampling.'],
 timing_success_for_this_target=True,Exact_training_attested=False,robustness_of_this_state_attested=False,
 causal_profile_effect_attested=False,whole_plan_complete=False,scientific_verdict=None)
write('FinalBranchNsFast3IndependentVisualAcceptance-20261205.json',report)
(D/'FinalBranchNsFast3ScientificResult-20261205.ru.md').write_text('''# Branch с настройкой числа синапсов, профиль Fast3

05.12.2026 конечное состояние нового холодного обучения дало **1 TP,2 FP,0 FN,5 TN**
в отдельном восьмипаттерновом Test. Единственный целевой спайк зарегистрирован
через **3мс после последнего импульса**. Раннего целевого срабатывания нет.
Состояние удовлетворяет пользовательскому критерию работающего примера
TP≥1/TN≥2, но Train закончился по бюджету, без сертификата Exact.

Использован Branch, настройка Ns, M=4,2000Гц и фактический профиль
`TLNativeFast3F2000_Neuron` **без дополнительной LTMembrane**. LTZone остаётся
компонентом принятия решения. Целевые межимпульсные интервалы80;160;240мс
дают длительность480мс. Для каждой пробы применяется сброс динамики;
наблюдение продолжается2с. Раздельные ранние вершины допустимы при обучении;
общее распознавание проверяется фактическими спайками в объявленном окне.

| Фаза | Порог | TP / FP / FN / TN | Время целевого выхода относительно последнего импульса |
|---|---|---|---|
| Baseline | 100 | 0 / 0 / 1 / 7 | Нет выхода |
| Реальное подтверждение порога | 0,05218898569934377 | 1 / 2 / 0 / 5 | +3мс |
| Отдельный frozen Test | 0,05218898569934377 | 1 / 2 / 0 / 5 | +3мс |

Порог выбран по Historical Same-Matrix и проверен реальным предъявлением.
Последующий Test использует зафиксированные модель и порог. Он не является
independent holdout: те же восемь паттернов участвовали в калибровке.

Полный исходный журнал содержит116 групп,696 нативных проб и2506296 кадров;
2210 конечных артефактов повторно проверены. Итоговое состояние отличается
от начального: эффективный граф вырос с14 до1224 узлов, длина общего кабеля
—с1 до241 участка, число возбуждающих синапсов первого дендритного элемента
—с1 до13. Эти последние два числа не описывают все индивидуальные подключения
и банки. Значения исходного ModelSpec не подменяют эффективный конечный граф.

Первичный комплект2653 файлов,1735950251Б, сохранён вне Git в архиве55,46МБ.
Независимый читатель на .4 восстановил весь комплект, заново проверил24
baseline/confirmation/Test наблюдения и получил те же метрики. Два отрицательных
контроля отвергают неверную ревизию модели и неверный SHA исходной DATA.
Нового Train или Test для подготовки иллюстраций не выполнялось.

Галерея содержит48 наборов временных рисунков сомы и LT для всех24 реакций.
Просмотрены пять выбранных PNG: TP/FP/TN сомы, полный целевой LT и увеличение
реальных отсчётов у срабатывания. На графиках показаны входные импульсы,
порог и события выхода; окно2с и увеличение480–486мс позволяют визуально
проверить и классификацию, и задержку. Просмотр пяти PNG не означает ручного
просмотра всех48 наборов. Полные изображения воспроизводимы и хранятся во
внешнем кэше, указанном в квитанции.

[Точные источники, модели, архив и рисунки](FinalBranchNsFast3IndependentVisualAcceptance-20261205.json).
[Исходная полная история](FinalTwoColdHistoriesAccepted-20261205.json).

Сравнение с LT-вариантом или другими профилями не доказывает причинного
влияния одной мембраны: различаются конечные состояния поиска. Этот результат
не подтверждает устойчивость данной модели к порядку, ITI или новому набору
отвлекающих паттернов. Такие выводы требуют собственных объявленных условий.
Лучший ранее принятый Classic/Rs/Tau с0 FP сохраняется отдельным результатом.
''','utf8')

root=load('tl-463-root-published-integration-20261205.json')
bin_merge=load('tl-463-Bin-noff-integration-20261205.json')
sync=load('tl-463-primary-branches-sync-20261205.json')
elder=load('tl-463-Elder-Git-object-sync-20261205.json')
assert root['published'] and root['local_dendr_synchronized']
rows=[]
for ip,v in sync.items():
    if ip=='11':continue
    for r in v['rows']:
        assert r['execution']=='completed' and r['index_unchanged'] and not r['source_checkout_changed']
        assert set(r['local'].values())=={r['expected']} and set(r['remote_tracking'].values())=={r['expected']}
        rows.append(dict(host='10.245.1.'+ip,**r))
for r in elder['rows']:
    assert r['execution']=='completed' and r['index_unchanged'] and not r['source_checkout_changed']
    rows.append(dict(host='10.245.1.11',**r))
assert len(rows)==10
write('ScriptMigration463RootIntegrationAndWorkerRefs-20261205.json',dict(
 kind='timelearner_migration463_root_noff_and_allocated_worker_refs',schema_version=1,UTC=now,
 root=root,Bin=bin_merge,updated_databases=10,worker_references=rows,
 original_Elder_DNS_failure=sync['11'],Elder_verified_transport={
    'root_pack_bytes':364310,'root_pack_sha256':'64edd61f47d3b1aea17e17a59b01b172367274159b5b27824199a53a5e92b3c9',
    'Bin_pack_bytes':213250,'Bin_pack_sha256':'7ec0adea6f7dbfaeb9b3af9b458b700950573b717df40f12f23096eb317c2fd5'},
 unchanged_children={'PulseLib':'025652b1fbe94094edd2a44328c46ed02aeac9b9','Rdk':'33e9b664306b49ad93d2fd7886c249f1026407fa'},
 Windows8_14_accessed=False,user_E_Science_Repo_nmsdk_git_accessed=False,
 live_source_checkouts_changed=False,scientific_runtime_changed=False,whole_stage9_complete=False,whole_plan_complete=False))
print('recorded Fast3 science and accepted Root/Bin noff integration; ten Linux reference databases')
