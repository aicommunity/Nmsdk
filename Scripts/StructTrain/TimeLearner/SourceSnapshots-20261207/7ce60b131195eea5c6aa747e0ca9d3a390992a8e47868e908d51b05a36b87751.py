from pathlib import Path
import os,json,collections,datetime
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
rows=json.loads((T/'tl-generic-script-source-role-review-20261205.json').read_bytes())
retired={'Scripts/audit-probes/generate_probes.py','Scripts/audit-probes/review-20260924/generate_analyzer_probe.py'}
reviews=[]
for v in rows:
    p=v['path'];repo=v['repository']
    if repo=='Rdk':
        if p.startswith('ThirdParty/curl/lib/') and p.endswith('.c'):
            role='vendored_compiled_C';why='curl protocol/transport implementation, C source rather than an experiment launcher. Broad .c candidate discovery deliberately overselects this family.'
        else:
            assert p in ('GUI/Qt/static/markdown/marked.min.js','GUI/Qt/static/markdown/mermaid.min.js')
            role='vendored_GUI_markdown_renderer';why='Browser-side Markdown/diagram library in Qt static GUI resources; no Train, evaluation or result publication role.'
    elif repo=='Bin':
        if p.startswith('Configs/SpikeSamples/NeuralElements/'):
            role='separate_NeuralElements_study';why='Single/dual-pulse cell or axon delay/chain measurement and its template/watch/latency tools. Not a TimeLearner training or classification pipeline; kept for that separate study.'
        else:role='general_installation_or_legacy_cleanup';why='Generic Windows deploy/toolchain or old-config cleanup utility; no TimeLearner case/scoring role. Not admitted for current immutable experiment runtimes.'
    elif p in retired:
        role='retired_historical_extracted_method_probe';why='Reads Analyzer/Delay method bodies, substitutes scalar framework/dataset adapters and writes a standalone C++ probe. Removed with exact Git retrieval; actual component tests retained.'
    elif p.startswith('Scripts/WatchPresets/'):
        role='generic_GUI_Watch_catalog';why='Parses Interface.xml/Model.xml, mines/deduplicates watch series and curates reusable ClDesc presets; no stimulus playback or classification verdict.'
    elif p.startswith('Scripts/doc-audit/') or p.startswith('Scripts/update_literature') or p=='Scripts/ci-doc-audit.sh':
        role='generic_documentation_maintenance';why='Markdown bilingual sections, link/mermaid checks, indices, references and documentation commit tooling. Does not calculate neuron responses or score trials.'
    elif 'arduino' in p.lower() or 'hardwarelib' in p.lower() or 'mega_pins' in p:
        role='separate_hardware_firmware_workflow';why='Arduino firmware, board configuration/ClDesc, hardware naming or tool installation; outside structural-learning experiment scope.'
    elif 'llm' in p.lower() or 'agent_scenario' in p:
        role='separate_LLM_validation_workflow';why='LLM builds, agent-scenario fixtures, risk/SLO checks and their documentation commits; unrelated to PulseLib TimeLearner.'
    elif p.startswith(('Scripts/fix_class','Scripts/fix_component','Scripts/fix_invalid','Scripts/fix_missing','Scripts/replace_config','Scripts/remove_empty','Scripts/migrate_old_pulse')):
        role='generic_configuration_maintenance';why='Legacy general model/class/link/structure repair utility. Retained for project maintenance; must not modify current frozen TimeLearner inputs or replace native storage/import mechanisms.'
    elif p.startswith(('Scripts/check_motion','Scripts/check_registered','Scripts/generate_detailed_validation')) or 'debug_messages' in p:
        role='generic_component_configuration_diagnostic';why='Motion/storage/config validation or maze-memory debug-message checks; no TimeLearner training/scoring verdict. Existing generic runner paths are not approved experiment runtime bindings.'
    elif any(x in p for x in ('encoding','cp1251','mojibake')):
        role='generic_source_encoding_maintenance';why='Encoding detection, comment recovery or source-text normalization; no neuron calculation/evaluation.'
    else:
        assert p.startswith(('Installers/','Tests/Integration/GUI/','Skills/Cursor/','Scripts/copy_runtime_')) or '/' not in p or p=='Scripts/curate_cldesc_favorites.py',p
        role='generic_build_GUI_or_project_maintenance';why='Shared packaging/toolchain/runtime copying, GUI test invocation, class-description favorites or editor-skill synchronization; retained outside TimeLearner migration.'
    entry={k:v[k] for k in ('repository','commit','path','mode','blob_sha1','bytes','sha256')}
    entry.update(role=role,decision='retire_exact_Git_source' if p in retired and repo=='root' else 'retain_outside_TimeLearner_migration',reason=why,
        evidence_header=(v.get('docstring') or v['source_header'])[:1100])
    if 'functions' in v:
        entry['function_names']=v['functions'];entry['effect_call_names']=v['effects_call_names']
    reviews.append(entry)
counts=collections.Counter(x['role'] for x in reviews)
assert len(reviews)==235 and sum(x['decision']=='retain_outside_TimeLearner_migration' for x in reviews)==233
report=dict(kind='timelearner_review_of_untagged_four_repository_candidates',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 discovery_input='Final63ScriptSourceReview-20261205.json plus exact four-tree candidate snapshot',
 candidates=235,retained=233,additional_historical_generators=2,
 additional_generated_CPP_sources='Two standalone Analyzer programs in Docs, separately recorded in FinalExtractedAnalyzerRetirement-20261205.json',
 role_counts=dict(counts),files=reviews,all235_exact_source_blobs_rehashed=True,Python_AST_reviewed_without_import_or_execution=True,
 limitation='Source-role classification at the recorded commits. Does not attest runtime safety/equivalence of retained generic tools, rule out arbitrary external callers, or authorize their use in immutable TimeLearner jobs. Global current CLI/docs/runtime closure remains separate.',
 whole_stage9_complete=False)
(D/'GenericScriptScopeReview-20261205.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
(D/'GenericScriptScopeReview-20261205.ru.md').write_text('''# Разбор оставшихся общих кандидатов скриптов

Сверены235 файлов четырёх зафиксированных Git trees, не выбранных прежними
TimeLearner/StructTrain/normsync-токенами. Все байты прочитаны и повторно
проверены по размеру/SHA; для Python разобраны AST, импорты и эффекты вызовов.
Файлы не импортировались и не выполнялись. Отсутствие токена не принималось
за достаточный признак отсутствия связи с обучением.

Найдены два исторических генератора Analyzer/Delay: они извлекали тела методов
и подменяли framework/dataset скалярными адаптерами. Вместе с двумя готовыми
C++-стендами из Docs они удалены из текущего дерева с точным Git retrieval.
В standalone CMake сохранены действующие прямые PostTune/GUI tests; убраны
только Python/извлечение и сгенерированная translation unit. До серверной
проверки текущий CMake не считается принятым.

Остальные233 файла сохранены с индивидуальными мотивировками. В их числе
112 C-исходников vendored curl: расширение.c было широким кандидатом поиска,
но эти исходники не являются запускателями экспериментов. Две minified JS
библиотеки обслуживают Qt Markdown/диаграммы. Общие Watch, документационные,
hardware/LLM, installer/config-maintenance и NeuralElements/axon инструменты
принадлежат собственным подсистемам. Их сохранение не означает проверки
численной корректности и не разрешает использовать старые XML repair,
общий Bin/Platform или удаление логов в новом TimeLearner pipeline.

[Поимённая ведомость и исходные Git blobs](GenericScriptScopeReview-20261205.json).
[Четыре архивированных инструмента](FinalExtractedAnalyzerRetirement-20261205.json).
В реестре теперь467 записей:460 retired и7 moved; complete=false до приёмки.
Остаток этапа9 — серверные проверки текущих удалений/CMake, единый CLI и
проверка актуальных ссылок документации. Полный этап9 этой классификацией
не объявляется выполненным.
''','utf8')
print('classified235 source candidates:',dict(counts),'retained233; no broad deletions')
