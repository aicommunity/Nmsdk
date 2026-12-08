Принято8.12.2026,20:03UTC. Source qualification398 реально закрыта:
13 tests_run,0 failures/errors/skipped; natural0/valid/allclosed/noforce
43.34876с, FT134412337128799763→134412337561774101.
Proof456B SHA921c3273be2a823577edb8b84f5f9cb91b34f0e6f2a1f40029ad01283b8c178b.
Проверены13/14 columns, свой actor и peer, вся форма feedback, аналитические
отдельные/одновременные события, подмены журналов, дробные/rounded/clipped
edits и last-fixed path. Не вызывались compiler/EXE/neuron models.
Старые390/392/393 и378 модели/тесты не повторялись. SDK closure неизменна.
Raw receipts10ф/10529B,manifest4033B
SHAc7dbed9713a2399e4be1c519da3f19a79ee5a89113c914f8b35d4b81f6ebedc5.
Это source qualification: actual Native23 traces ещё не прочитаны.
Следующий шаг — связать этот reader с внешними actor/run/trial/packet,
нативными observations, physical profiles, joint windows и closed lifecycle.
Классификация/fullP8 не принимаются данным модулем.

# Независимое чтение собственного feedback одного и двух получателей

Подготовка8.12.2026. own_feedback_trace_reading.py закрывает отдельный пробел
в полном независимом чтении нового Native23: настоящий CSV active1 содержит
13 столбцов, quiet2/active2 —14. Пустой фиктивный столбец для active1
не добавляется. Индексы origin=9+n и feedback=10+n,11+n вычисляются по
внешне объявленному числу получателей; actor выбирается внешним расписанием.

Модуль проверяет все601 отсчёт инженерной2кГц пачки, фактические2 события
источника, равенство active neuron/output actor/feedback origin на каждом
отсчёте, измеренную задержку обоих feedback-путей и полную сдвинутую
high/low форму, включая конец импульса и отсутствие цензурированного хвоста.
Сигналы остальных получателей сохраняются отдельно.

Для каждого LocalPlasticity окна независимо пересчитываются затухающие
arrival/feedback traces и age traces, вклад одновременных событий,
каждый event journal и накопленные increments. Затем проверяются внешнее
before-state, дробное накопление, clamp, round, настоящий after readback,
неизменный последний путь4tick, changed flag, epoch/revision и clipped paths.
Отсутствие физического изменения при дробном накоплении не считается ошибкой.

Протокол P8-own-feedback-trace-reading-qualification-v1 объявляет13 source
checks на рукописных сигналах и аналитических решениях: реальные13/14 columns,
другой actor/peer, padding/неполные/нечисловые CSV, источник, начало/конец
feedback, отдельные и одновременные события, подмена журналов и delay edits,
дробное изменение без integer edit, round и обе границы clamp.
Это необходимые проверки научного reader; они не исполняют нейромодели.
Qualification проводится только на .15 в OwnedWorker512MiB/16/600с;
ранее принятые390/392/393 и378 модели/тесты повторно не запускаются.

До фактического серверного результата это подготовленные исходники.
Модуль не доказывает physical ownership, полноту архива, корректность JUnit
или классификацию: соответствующие process/capture/seal, native observations,
профили threshold/gain, расписание, peer invariance и совместные итоговые окна
должен проверить полный Native23 reader. Инженерный M2/2кГц контроль
не заменяет научные исторические M4/20кГц, P7 или полнуюP8.
