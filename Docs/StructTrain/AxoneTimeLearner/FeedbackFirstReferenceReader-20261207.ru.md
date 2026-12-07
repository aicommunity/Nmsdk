# Независимое численное чтение семи первых reference-окон

Читатель334 обрабатывает feasibility.json,probe0.json и полный probe0.csv.
Он требует все семь заранее объявленных gain-условий,по601 отсчёту,
строгий заголовок девяти колонок,непрерывные ticks/time,конечные числа
и исходные времена событий. Проверяются источники20/180 и оба
терминала32/192; полные три сигнала должны совпадать во всех условиях.
Неполная или переупорядоченная сетка не принимается.

Четыре FeedbackGain и threshold0.0035 читаются из настоящего canonical
binary64 receiver identity,а не только из таблицы,созданной fixture.
Также проверяются восемь ёмкостей1e-9,два возбуждающих сопротивления86e6
и исходные два банка по одному синапсу. Полная принимающая модель
сравнивается после исключения только четырёх gain-значений и технического
префикса имён зарегистрированных class images. Числа не масштабируются.

Native complete/valid,reasons,peaks и burst assignments сохраняются.
Wave/peak policy должна быть исходной OrderedWholeBurst/AssignedBurstWave.
Времена и raw potentials записанных native-волн сверяются с CSV сомы.
Численные экстремумы не подменяют native verdict. Успех одной выборки
не означает обучение или выбор профиля. Проверяются одно предъявление,
отсутствие поисковых/изменяющих журналов и training certificate.
Потенциалы и пороги выражены в условных единицах.

Pure helper не удостоверяет native execution:его execution_attested,
training_attested,classification_evaluated,full_P8_accepted остаютсяfalse.
Перед научным чтением нужен отдельный wrapper проверки запечатанного
Native7,точных code/runtime/recipe,полного XML и всех трёх файлов каждого
случая. Такой archive admission не заменяется JSON-флагом helper.

До новых моделей проверка читателя включает19 synthetic fault tests:
они не являются нейронными наблюдениями. Дополнительно читатель должен
прочитать два настоящих закрытых отрицательных managed окна Native13
(Ns/Rs,gain2),сверить их hashes с прежним audit325 и повторить его
численные результаты. Это1202 прежних отсчёта,а не семь новых опытов;
отрицательный Native13 не повышается до положительного.
Режим обработки ограничен1GiB/8 процессов/900с на .15.

Настройки опубликованы в Bin/Configs/SpikeSamples/StructTrain/
AxoneTimeLearner/protocols/P8-feedback-first-reference-reader-v1.json.
Новые физические gain-окна ещё не выполнены,научный итог серии неизвестен.
Сборка gain-SDK333 и подготовка пакета readiness21 идут независимо.

## Серверная приёмка читателя

Root750ea3da59fa4cfbd185aaece07ff02cbf237060 и
Bina101630db2fb8899b05f352496cae073add293e5 приняты на .15:
19/19 fault tests,0failures/0errors/0skips. Два реальных отрицательных
managed Ns/Rs окна,gain2,1202 отсчёта прочитаны с проверкой исходных
hashes по audit325 и сопоставлением его прежних результатов.
Сохранены отрицательные native verdict/reasons/peaks/assignments,
численные экстремумы и их времена. Все входные файлы после чтения
неизменны. Семь новых gain-окон этим не исполнялись и не читались.

Worker5592,creation_filetime134411338261613624,
exit_filetime134411338401619723,Job3c53538b-95ee-40db-a22d-f9348ff6f2aa:
14.2713292с,completed/valid,returncode0,allclosed,без forced descendants.
Proof13316B,SHA25625deba0521b6b4fd25e1020d351aaafda401af382ebdf9a95e3aef3867297f0e,
E:\Nmsdk-AxoneTimeLearner-Data\Reviews\first-reference334-source-01\verification.json.
Технические доказательства находятся в Attempts/first-reference334-accepted.
