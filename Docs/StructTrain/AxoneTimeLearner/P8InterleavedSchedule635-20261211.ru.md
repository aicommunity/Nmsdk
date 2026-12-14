# Независимое чтение interleaved managed журнала /635

Проверка двух исходных R2условий488 выявила ожидаемый открытый участок:
C++ scientific TrainCal поддерживает safe_step_round_robin, но нынешний
p8_scientific_parent_reading намеренно требует complete_sessions и пустой
peer_transitions. Снятие этих ограничений без новых проверок недопустимо.
Оба исходных R2условия по-прежнему не запущены; их входы не меняются.

Добавлен отдельный p8_interleaved_schedule_reading.audit_managed_schedule.
Его вход — весь упорядоченный первичный Train JSON inventory и настоящий
coordinator report, а не отфильтрованный список успешных презентаций.
Проверяются:

- полный глобальный журнал/уникальные run-trial пары и роли каждого окна;
- первые4R reference окна в точном круговом порядке, отсутствие recapture;
- неделимость anchor/input пары и полного четырёхоконного final pass;
- все2/4/6оконные managed private steps, единый actor, полное разбиение;
- round-robin среди получателей, имеющих оставшиеся шаги;
- тот же список шагов в closed/current cohort и R-1 peer переходов на шаг;
- отсутствие restart/shared edits/изменения принимающего банка;
- точные whole-burst ISI при initialization/reference/private/joint selection,
  matrix-change/rebuild флаги, identity shape и нулевые скрытые physical steps;
- metadata финального joint barrier для всех получателей.

Самостоятельный результат явно содержит dense_samples_read=false,
peer_revision_semantics_read=false, scientific_TrainCal_accepted=false.
Новая функция пока не подключена в полный parent reader и не разрешает
обход прежнего отказа interleaved. Проверка порядка remaining steps не
доказывает численные решения/момент terminal; это задача будущего чтения
полных per-receiver journals и первичных наблюдений. Native final incomplete/
failed coordinator требует отдельного сохранения частичных данных, а не
передачи ему вымышленного phase=Complete. Локальные методы этой функцией
не квалифицированы. Финальные научные результаты не фабрикуются.

## Фактическая серверная квалификация

Source Root9740b8463 /Binbdf1adff4; finite packs50390/24799B проверены.
На .15 p8-schedule635-tests-01/run-01:13test methods прошли, failures0,
errors0, five analytic roster cases1/2/4/8/16. Негативные проверки включают
подмену round-robin последовательными сессиями даже при согласованном
primary/coordinator journal, смену actor внутри пары, reference recapture,
перестановку final pass, неполное окно, повторtrial, ложный barrier,
peer-count, ISI на1ULP, потерю packet selection, ложный rebuild и restart.
Fixtures явно синтетические и не считаются Native или научными опытами.

Job Local\AxoneWorker-0195eb89-4457-4540-b6d2-da004a886a30,
creation134414882059386171/exit134414882060942738,
1GiB/16/600с: natural0/valid/allclosed/noforce.
13raw receipts+inventory/attrs сохранены на .15E Reviews/
p8-interleaved-schedule635-qualification-01 и Root/Bin Attempts/p8-schedule635.
При техническом экспорте исправлена несовместимость Measure-Object с
hashtable в PowerShell5; существующие13копий не переписывались,
добавлен отсутствовавший inventory. Квалификация не запускалась повторно.

## Следующие обязательные работы R2

1. Подтвердить семантику нового валидатора на настоящих сохранённых native
   interleaved захватах, если они покрывают текущие M4/presentation contracts.
2. Расширить physical stream с отдельным явным interleaved profile: читать
   все dense samples, source/terminal events и статические receiver images.
3. Проверить реальные peer revision переходы и сохранение собственных epochs,
   исходных references и certificates при изменениях чужих частных листьев.
4. Независимо прочитать managed journals, все реальные delay transactions,
   final residuals, fresh-joint/Cal/typed export; сохранить отрицательные исходы.
5. Квалифицировать отдельный frozen context и выполнить исходную научную
   пару R2/25мс/matrix0-1:seq иroundrobin с одинаковой физикой/входами.

Текущие525/616/619,10local600/601,480/589 и readers не изменены.
200пока в очереди; observer634 сохраняет его будущий настоящий startup.
Полные P8/P7, частичные10P6 и итоговая цель остаются открытыми.