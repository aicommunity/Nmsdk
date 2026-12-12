$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$source='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-whole-Evaluation527-reading-01'
$primary='E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\p8-evaluation525-span25-r01-seq-01'
$report='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-span25-evaluation527-scientific-report-01'
$technical='E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-span25-evaluation527-accepted-metadata-01'
if((Test-Path -LiteralPath $report) -or (Test-Path -LiteralPath $technical)){throw 'fresh immutable report and receipt destinations required'}
$v=[IO.File]::ReadAllText((Join-Path $source 'verification.json'))|ConvertFrom-Json
$o=[IO.File]::ReadAllText((Join-Path $source 'owner.json'))|ConvertFrom-Json
$reading=[IO.File]::ReadAllText((Join-Path $source 'independent-reading.json'))|ConvertFrom-Json
$native=[IO.File]::ReadAllText((Join-Path $primary 'native-gate/process/result.json'))|ConvertFrom-Json
if(!$v.complete -or !$v.all_Evaluation_windows_and_native_frames_independently_read -or $v.windows -ne 266 -or $v.all_dense_scalars -ne 119703990 -or $o.returncode -ne 0 -or !$o.all_processes_closed -or $o.descendants_terminated -or $native.returncode -ne 0 -or !$native.all_processes_closed -or $native.descendants_terminated){throw 'actual complete independent result required'}
$r=$v.recipients[0];$test=$r.primary_Test;$history=$r.historical_readout
$fp=@($reading.rows.R01|Where-Object {$_.phase -eq 'IndependentTest' -and $_.classification -eq 'FP'})
if($v.recipients.Count -ne 1 -or $r.target_sample_id -ne 'matrix_7' -or $test.TP -ne 1 -or $test.FP -ne 2 -or $test.FN -ne 0 -or $test.TN -ne 254 -or $fp.Count -ne 2){throw 'exact reported scientific condition required'}
New-Item -ItemType Directory -Path (Join-Path $report 'Sources')|Out-Null
New-Item -ItemType Directory -Path (Join-Path $report 'Tables')|Out-Null
New-Item -ItemType Directory -Path $technical|Out-Null
foreach($name in @('verification.json','owner.json','closed-provenance.json','independent-reading.json','outer-membership-query.json')){
 Copy-Item -LiteralPath (Join-Path $source $name) -Destination (Join-Path (Join-Path $report 'Sources') $name)
 Copy-Item -LiteralPath (Join-Path $source $name) -Destination (Join-Path $technical $name)
}
foreach($name in @('source.json','protocol.json')){Copy-Item -LiteralPath (Join-Path 'C:\Projects\nmsdk-axone-control\p8-reading527-source-01' $name) -Destination (Join-Path $technical $name)}
Copy-Item -LiteralPath (Join-Path $primary 'native-gate/process/result.json') -Destination (Join-Path $technical 'native-result525.json')
$summary=@{kind='axone_P8_span25_R1_frozen_evaluation_scientific_result';schema_version=1;complete=$true;target_sample_id=$r.target_sample_id;receiver_id=$r.receiver_id;span_ms=25;frequency_hz=20000;threshold=$r.threshold;potential_units='arbitrary_model_units';calibration_state=$r.calibration_state;primary_Test=$test;historical_readout=$history;false_positive_rows=$fp;cold_native_waveform_equal=$r.cold_native_waveform_equal_to_primary_target;cold_spike_onsets_equal=$r.cold_spike_onsets_equal_to_primary_target;windows=$v.windows;dense_scalars=$v.all_dense_scalars;scientific_program_complete=$false;new_Native_or_training_executed=$false}
[IO.File]::WriteAllText((Join-Path $report 'Results.json'),($summary|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $technical 'scientific-summary.json'),($summary|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $report 'Tables/Confusion.csv'),("Phase,TP,FP,FN,TN`r`nIndependentTest,1,2,0,254`r`nHistoricalReadout,1,0,0,7`r`n"),[Text.UTF8Encoding]::new($true))
$csv="Sample,Ordinal,OnsetTicks,TerminalPacketCounts`r`n"
foreach($row in $fp){$csv+=$row.sample_id+','+$row.ordinal+',"'+($row.native_spike_onset_ticks -join ';')+'","'+($row.terminal_packet_counts -join ';')+'"'+"`r`n"}
[IO.File]::WriteAllText((Join-Path $report 'Tables/FalsePositiveCases.csv'),$csv,[Text.UTF8Encoding]::new($true))
$text=@'
# P8: независимая оценка управляемой модели 25 мс, один получатель

12 декабря 2026 года. Завершён один научный случай P8; вся программа P8/P7 остаётся открытой. Здесь не выполнялись новые расчёты модели: отчёт сформирован из уже законченного независимого чтения 527.

## Условие и процедура

M=4, длительность паттерна 25 мс, частота расчёта 20 кГц, один получатель R01, цель matrix_7, однородное начальное состояние, управляемое обучение, последовательное расписание. Источник — обычный генератор, вся пачка предъявляется каждому аксонному пути. Принимающие участки и алгоритм не менялись по результатам Test. Порог 0,054520671118012246 в условных единицах модели определён и заморожен после Cal; состояние калибровки Confirmed.

Отдельное выполнение 525 импортировало сохранённую модель и предъявило 257 окон новой Test-панели (одна цель и 256 отрицательных паттернов), восемь исторических окон и один холодный повтор цели. Train и Cal не повторялись. Независимый читатель 527 проверил все 266 окон, нативные кадры, физические состояния и 119703990 плотных отсчётов. Источники и метаданные закрытия находятся в Sources.

## Результат

| Панель | TP | FP | FN | TN |
|---|---:|---:|---:|---:|
| Новая Test | 1 | 2 | 0 | 254 |
| Исторические восемь | 1 | 0 | 0 | 7 |

Цель распознана, выходов цели вне допустимого окна нет. Строгий критерий отсутствия ошибок на новой панели не выполнен из-за двух ложноположительных ответов. Успешная Cal и успешное распознавание исторической восьмёрки не заменяют этот отрицательный результат независимой оценки.

| Ложноположительный паттерн | Ordinal | Начало выходного спайка, такт | Событий на четырёх терминальных путях |
|---|---:|---:|---|
| mainv1_span25_test_foil_018 | 19 | 694 | 5 / 5 / 5 / 5 |
| mainv1_span25_test_foil_058 | 59 | 691 | 4 / 4 / 4 / 4 |

Оба ответа пришлись внутрь диагностируемого окна. Первый сопровождается дополнительным терминальным событием на каждом пути, второй — обычным количеством четырёх событий. Поэтому наличие дополнительных событий не является общим объяснением обоих FP. Для установления причины нужны отдельные проверки динамики и устойчивости; настоящая таблица не устанавливает причинность.

Холодный повтор цели дал TP; форма нативного сигнала и времена выходных фронтов совпали с первым предъявлением цели. Это подтверждает повторяемость сохранённой модели и сброса в данном случае. Холодный повтор не является независимым случайным обучением. Проверка полного XML roundtrip здесь не заявляется.

## Границы интерпретации

Одна фиксированная цель и фиксированная панель из 256 отрицательных входов не оценивают универсальную вероятность ошибки или устойчивость к шуму. Результат не переносится автоматически на другие длительности, цели и получателей. Его нельзя объединять с P5/P6 по одному только признаку длительности: сопоставление требует совпадения цели, панели, параметров и процедуры. Дендритное сравнение пока не выполнялось.

Потенциалы приведены в условных единицах. Из задержек не выводятся физиологические длины аксонов или скорости проведения. Полная программа многополучательного обучения и взаимодействий, локальные правила, P7 и итоговая интеграция не завершены.

## Воспроизводимость

Первичное выполнение: .15E NativeChecks/p8-evaluation525-span25-r01-seq-01. Независимое чтение: .15E Reviews/p8-whole-Evaluation527-reading-01, producer Root421ae74b56e8fd92e195190ba6714b73be6fafcf. Все источники, точные метрики и сведения о закрытии скопированы без изменения в Sources и снабжены SHA-256 в manifest.json. Машиночитаемые таблицы лежат в Tables. Исходные конфиги и протоколы сохраняются в Bin/Configs; тяжёлые трассы остаются на .15E.
'@
[IO.File]::WriteAllText((Join-Path $report 'Report.ru.md'),$text,[Text.UTF8Encoding]::new($false))
$records=@(Get-ChildItem -LiteralPath $report -Recurse -File|Sort-Object FullName|ForEach-Object{@{name=$_.FullName.Substring($report.Length+1).Replace('\','/');bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}})
$manifest=@{kind='axone_scientific_report';schema_version=1;created_utc=[DateTime]::UtcNow.ToString('o');authoring_node=$env:COMPUTERNAME;new_Native_executed=$false;final_program_report=$false;destination='E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-12-P8-span25-R1-evaluation';files=$records}
[IO.File]::WriteAllText((Join-Path $report 'manifest.json'),($manifest|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
$rows=@(Get-ChildItem -LiteralPath $technical -File|Sort-Object Name|ForEach-Object{@{name=$_.Name;bytes=$_.Length;sha256=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()}})
[IO.File]::WriteAllText((Join-Path $technical 'raw-inventory.json'),(ConvertTo-Json -InputObject $rows -Depth 6),[Text.UTF8Encoding]::new($false))
@{report=$report;technical=$technical;complete=$true;FP=$test.FP}|ConvertTo-Json -Compress
