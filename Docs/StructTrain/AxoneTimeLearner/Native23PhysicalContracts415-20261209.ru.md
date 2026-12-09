Actual415 закрыт9.12.2026UTC natural0/valid/allclosed/noforce101.9577777с,
FT134412571061714729→134412572080623978. Source5fca645dff45f002b4ca661ec7f971832cb3521f,
Bin9c67496b3cfd60f1e50b1c592f576f8a9e65b16e.
10/10 новых targeted tests,0failures/errors/skipped; старые suites не повторялись.
Proof894B SHAbb7c48f0f9600a0fc426f7479a82b60292090065aa22cb8eeb339a4c2184b9eb;
reading60443B SHA29e7d97a0a17818bedd7df33551e97f76a7ff24f2aae30201d59f5afa7189325.
Owner1227B SHA987c24c4c12b10c4fd29e848fe28fd1b9d01dcea2e0d555591b531665bc943fb.

Archive154файла/103014695B прочитан двумя равными inventories; lifecycle/
capture/loaded45/quantity/source binding подтверждены, SDK686 неизменен.
Физически прочитаны18/23 cases: все3 own-feedback и mutation Cal теперь
завершены в объявленной области доказательств. Exact native nextafter bits,
model hashes, edits и peer transitions проверены; допуск на1ULP не вводился.

Active1:r1 имеет6 valid windows,6origin,6/6delivered,4feedback edges,
ненулевое предложение и1изменённый private step. Active2:r1 аналогичен;
r2 имеет0 valid windows при12origin,12/12delivered,8feedback edges и1изменении.
Таким образом собственная обратная связь и пластичность реально работают,
но whole-burst criterion уr2 не выполнен. Native22/23 и fullP8=false сохранены.

Остались5Cal случаев по native_cal_edit_observation_binding. Source review
обнаружил, что AxoneArborRecognitionCapture::Revision — hash объекта
{tree:tree_sha256,receiver:receiver_sha256,frequency_hz:2000}, а reader ошибочно
сравнивал его с receiver_sha256 отдельно. Summary сохраняет threshold before/
after images, journal и observations, но не tree fingerprint/image. Нельзя
выдумать отсутствующий tree hash или объявить прямую привязку доказанной.

Следующее адресное чтение должно раздельно подтвердить все доступные frames,
proposal/response/journal и физическое изменение только LTZone.Threshold;
временную согласованность composite revisions следует проверить отдельно.
Полная независимая привязка receiver image к composite observation остаётся
неподтверждённой без сохранённого tree fingerprint. Этот недостаток не
закрывается повтором старого Native. Новые научные Cal будут использовать
durable store с полными physical windows; Store5 ещё обязателен.

11 raw receipts75276B;manifest4540B
SHA79895cf71a09f1f1c1185dcc5e177fc085cc865fe097e00fe7600aa142b3c5ac.
Original396/413/414/415 сохраняются, модели и compiler не повторялись.
P6=260full/310+10partial+40pending по последнему закрытому учёту; остальная
P7/P8/интеграция/воспроизводимость/научный отчёт остаются в полном объёме.


# Физические контракты чтения Native23: soma2 и точная история delay

Этап415 продолжает закрытый отрицательный414. Модели, archived CPP/JSON/CSV,
порог, whole-burst criterion, SDK686, runtime, claims и allocations не меняются.
Новых моделей, Train/Cal/Test/Native и compiler нет.

В native engineering profile явно выбираются2 соматические секции.
Каждый601-frame observation обязан содержать ровно2 значения soma.
В before/after образах изменённых receivers дополнительно проверяется
typed NumSomaMembraneParts signed_integer "2", binding=false и полный набор
Soma1/Soma2 nodes. При NoMeasuredGap, где images не сохранены, этот новый
image proof не выдумывается: сохраняется прежняя ограниченная область
physical_ownership_attested=false, а count связан с compiled fixture и записью.
Синтетический legacy profile4 сохранён по умолчанию, mutation requests
параметризованы тем же явным count.

Для private delay edits reader точно воспроизводит CommitProposedDelays:
если floor(current*2000) меняется, новое значение равно
nextafter(double(tick)/2000,+infinity); иначе сохраняются прежние binary64 bits.
Проверяются все физические model hashes, собственные и peer revisions,
последующие windows и joint readout. Возврат к начальному tick сохраняет
историю округления; он не подменяется начальными bits. Прочие поля модели
должны совпадать строго. Приближённое принятие1ULP запрещено.

Новый mode включается только явно. Default legacy case readers сохраняют
прежнюю схему. Git implementation 7e24d4f5/Core/NNeuronAxoneTimeLearner.cpp,
blob0ccaf8ea7bd9fb390e57dd0395d4c21afb80cc0f, связан с recipe; это source binding,
не новый аудит компиляции. Реальная реконструкция будет подтверждена только
совпадением полных физических images/hashes сохранённого396.

Один bounded native23-physical415 job сначала выполняет10 новых targeted
tests, не повторяя старые suites. Затем читает тот же запечатанный архив
через actual owner/pointer/witness396 и проверенные closed owner/proof/reading414.
Предел1GiB/16process/14400с, новые source/owner/job/output namespaces01.
Оригиналы396/413/414 сохраняются. Disabled предыдущие рецепты не меняются.

Negative JUnit22/23 и6 ambiguous windows второго active receiver должны
сохраниться и после полного физического чтения. Они не повышаются до успеха.
До серверного результата415 исходники не считаются принятыми.
Store5, полная научнаяP8, все16740 партийP7, интеграция и финальный отчёт
остаются обязательными этапами.
