Исторический audit snapshot. Исполняемые probes, включая оставшиеся Analyzer
генераторы и сгенерированные C++-стенды, удалены из текущего дерева.
Команды сборки ниже описывают прежнюю процедуру в её архивном checkout;
они не являются инструкцией запуска из текущего дерева. Результаты и
контрпримеры сохранены и не считаются современной native integration приёмкой.
[Точный Git-реестр](../../../Docs/StructTrain/TimeLearner/script_migration.json).

# Дополнительные воспроизведения аудита 2026-09-24

[Отчёт](../../../Docs/Audit/TimeLearner-2026-09-24-review/README.md) и [сохранённые результаты](../../../Docs/Audit/TimeLearner-2026-09-24-review/evidence/probes-summary.json).

Это исследовательские контрпримеры, не зелёный regression gate. Exit 0 скрипта означает, что опыт выполнен; его вывод может демонстрировать ошибочное поведение. Полный Rdk/Console/cold replay не запускается. Production-файлы не меняются; результаты пишутся в build/audit-review-20260924.

## Python

Из корня репозитория, Python 3.10+:

```text
git show 147f6dbcdbc0c0c183ef1068152e4bbee9848dd9:Scripts/audit-probes/review-20260924/verifier_probes.py
git show 147f6dbcdbc0c0c183ef1068152e4bbee9848dd9:Scripts/audit-probes/review-20260924/metrics_probes.py
git ls-tree 20c044f86286f101f344d3c42b78b6558f105508 Configs/SpikeSamples/StructTrain/scripts/tests  # in historical Bin
```

verifier_probes вызывает реальные run_case/validator/overlay/salvage с временными файлами. Внешние Train/gate и Popen подменены: эти fixtures проверяют приёмку и происхождение данных, а не физику. Старый Asym50 flag берётся из tracked-файла. metrics_probes сравнивает реальный scorer Bin d2361191 и текущий; требует доступной локальной git-истории.

## C++ PostTune

```text
git show 147f6dbcdbc0c0c183ef1068152e4bbee9848dd9:Scripts/audit-probes/review-20260924/posttune_probes.py
```

Скрипт извлекает текущие FinalizePostTuneMid/UpdatePostTuneFreeRunPeak TL и Branch, а также soma accumulator из Branch ACalculate. Подменены framework, время и входной scalar signal. Для исторического среза 17854a4 извлекаются Finalize/Handle и соответствующие helper cpp/header. Тела production-методов не редактируются.

На Linux скрипт сам собирает probes через `g++ -std=c++17`. На Windows — MSVC cl.exe при наличии (14.44+/SDK 10). Сохраняются compiler logs, исходники и результаты; GTest не требуется.

## C++ Analyzer

```text
git show adf4fa7a9f14d59b1a223b45dab825690ece449f:Scripts/audit-probes/review-20260924/generate_analyzer_probe.py
```

После этого в x64 Developer PowerShell:

```powershell
cl /nologo /EHsc /std:c++17 build/audit-review-20260924/analyzer/analyzer-boundaries.cpp /Fo:build/audit-review-20260924/analyzer/analyzer-boundaries.obj /Fe:build/audit-review-20260924/analyzer/analyzer-boundaries.exe
& ./build/audit-review-20260924/analyzer/analyzer-boundaries.exe
```

Извлекаются реальные ACalculate, BeginTrial, AppendStim, IsPatternComplete, MaybeClassifyFire, AttributeNeuronToActiveTrial и ResetTrialState. Dataset identity/clock/edges — адаптеры; CloseTrial сохраняет наблюдаемые поля и вызывает настоящий ResetTrialState. I/O и scheduler не моделируются. Coincident sample advance/stimulus fixture проверяет условный переход, а не доказывает его частоту в настоящем Dataset.

Исторический и тогдашний текущий analyzer-срезы A01–A04 доступны в Git:
[analyzer-historical.cpp](https://github.com/aicommunity/Nmsdk/blob/adf4fa7a9f14d59b1a223b45dab825690ece449f/Docs/Audit/TimeLearner-2026-09-24-review/evidence/analyzer/analyzer-historical.cpp)
и [analyzer-current.cpp](https://github.com/aicommunity/Nmsdk/blob/adf4fa7a9f14d59b1a223b45dab825690ece449f/Docs/Audit/TimeLearner-2026-09-24-review/evidence/analyzer/analyzer-current.cpp).
Название current относится к историческому срезу, не к нынешнему коду.

Обычный набор GUI/CE/Branch остаётся в [родительском README](../README.md); A12 исключён из обязательного gate.

После remediation R01–R07 (2026-09-24): production Update/Finalize/analyzer изменены. Пересоберите probes и ожидайте, что прежние контрпримеры timeout/NaN/stale Success / incomplete_sample / branch_ltz_mode **перестанут** демонстрировать ошибочный mid/Success (exit 0 скрипта по-прежнему = «опыт выполнен», не quality PASS). См. [REMEDIATION_NOTES.ru.md](../../../Docs/Audit/TimeLearner-2026-09-24-review/REMEDIATION_NOTES.ru.md).

## D1–D5 debt probes (2026-09-24)

```text
git show 147f6dbcdbc0c0c183ef1068152e4bbee9848dd9:Scripts/audit-probes/review-20260924/n_stim_csv_probe.py
git show 147f6dbcdbc0c0c183ef1068152e4bbee9848dd9:Scripts/audit-probes/review-20260924/posttune_probes.py   # includes R04 double_train_result_reset
git show 147f6dbcdbc0c0c183ef1068152e4bbee9848dd9:Scripts/audit-probes/review-20260924/pulse_delay_probes.py
git show adf4fa7a9f14d59b1a223b45dab825690ece449f:Scripts/audit-probes/generate_probes.py
git ls-tree 20c044f86286f101f344d3c42b78b6558f105508 Configs/SpikeSamples/StructTrain/scripts/tests  # in historical Bin
```

Evidence: `Docs/Audit/TimeLearner-2026-09-24-review/evidence/tails/d1_*.json`, `d1_r04_double_attempt.txt`, `d5_pulse_delay.txt`.
