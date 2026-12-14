# Два исходных activity50 опыта722/723: закрытие и независимое чтение728

## Область и неизменность

Два ранее объявленных условия исходной691очереди, MINIPC.8, M=4,
50мс/20кГц, один получатель, одинаковый паттерн и однородные задержки,
локальный activity plastic/frozen. Никаких новых научных запусков,
резерваций, claims или повторов при этой приёмке не выполнялось.

722owner creation134415213632838371 → exit134415398801712987;
Native2200 creation134415213903613128 → exit134415398631944777.
723owner creation134415214110059901 → exit134415400766959511;
Native11068 creation134415214394098525 → exit134415400638823038.
Все returncode0/valid/allclosed/noforce. Процессуальная успешность не
означает успешное обучение или наличие разделяющего порога.

## Консолидация и архивирование

Исходный transfer726 завершён; central publisher727 Root
463f84b9905b16faa027a7718a3d63adc1fd84d7,
Bin1b8f1e0a868fb26f1e14ad60d388895b0876ec0d;
creation134415225723611201 → exit134415401339973311,
JobLocal\AxoneWorker-f40bf372-a6f2-4307-8f6f-f4b5a4d43021,
natural0/valid/allclosed/noforce. Проверены все переданные источники,
исходные Job/captures, полные архивы и только оригинальные691tickets.

Оба архива находятся на.15E вNativeChecks:
p8-activity691-n8-span50-r01-uniform-activity-plastic-01 и
p8-activity691-n8-span50-r01-uniform-activity-frozen-01.
Оригинальные .8файлы не удалены и не переписаны. Quantity settled.
Pointers: plastic1289B SHA
cbadbeb03e5f608d07681a7c199fffb0ee1e12b47cb6d2800ad21b5b3fdf87d1;
frozen1287B SHA
1744e926e35528ea491693373bf832d0b410cdbbc08284b4a7d0a12212d14f1a.

## Полное независимое чтение

728 Rootbd190ddb06c366aecf766d5e376a5706d91ad175,
Bin0b7606116fc81ddd928353822bec2265bd2b3cd0;
creation134415228301266755 → exit134415403799893248,
JobLocal\AxoneWorker-0ffcf0a7-fd43-46b6-a873-5845a8b0f7e0,
natural0/valid/allclosed/noforce. Использован frozen646reader25modules,
предварительно проверенный55тестами, с текущим последовательным профилем.
Новых Native0. Результат full_TrainCal_data_semantics_complete=true для
обоих случаев означает полноту чтения, не LocalTrainSuccess.

В каждом случае Train содержит одно полное исходное окно450015dense
и660022paired скаляров, terminal counts[5,5,5,5]. Состояние
InvalidObservation до обучающих предъявлений; delay_edits=0,
learning_presentations=0, measured_local_events=0, valid_observations=0.
Это нарушение допуска исходного наблюдения, а не измеренный предел
сходимости локального правила. Отсутствие различий plastic/frozen при
нуле обучающих предъявлений не устанавливает эквивалентность обучения.

Cal17окон/7650255dense scalars и510017native samples в каждом случае,
NoMeasuredGap, threshold остаётся1условная единица. Предложение порога
пересчитано независимо; кандидат/подтверждение не начинались. Дополнительное
freshjointокно450015скаляров прочитано. Полные export/typed graph178nodes/
39classimages и69storefiles проверены; это не coldimport/динамический
checkpoint. Test/cold не выполнялись и не объявляются успешными.

Полные чтения .15E Reviews/p8-activity728-full-reading-01:
plastic5458B SHA0237f2e45c9c9f799d959bbe5bf87c7d6ffbe1d43c65c6d8bafc2140e25052c7;
frozen5454B SHA79c287afe6045a6e153eaaa4ad0d3f2b01d03b0399d2d099f3463532b80b4fcf.
Exact receipts вAttempts/p8-closed763764-activity728 обоихGit.

Два случая закрывают2из исходных17опытов, обязательных для сокращённой
цели751; они не открывают остальные16activityусловий. При последней
проверке15остальных Native живы с исходными creationFILETIME и ростомCPU.
Единственный ранее queuedTest200 сохраняется отдельно. Отрицательные
исходы и отсутствие Test нужно включить в сводный научный отчёт; новых
доработанных версий по уже просмотренному Test не настраивать.
