# Адресное исправление допуска первой проверки построения P8

490 принят natural0/valid/allclosed/noforce959.3666с, proof4198байт
SHA097073618f126aa0fbd2f3382eff159017aab014c589af14a136cacc9792211a.
491 принят natural0/valid/allclosed/noforce670.9252с с ожиданием490,
proof1868байт SHAc8c66b90fe983071d3f556d6bd60db27a7e39c6c0094d76efa758e0b33464bd0.
Проверены647 Git blobs,96 объектов и1423 consumed headers; runtime fingerprint
7378aa812719cf1d0f5346555c9ed8b24eb86dd5fa53d591e283b66aabd5c18c.
Успешные489 OBJ и490 EXE не повторять.

492 остановился до reserve/claim/Native: case_id содержал прописные буквы,
а реальный DiskCapacity принимает [a-z0-9_]+. Затем sealer отказал из-за
пропущенного kind в result, unsupported_native_gate_kind. Оба исходных
отказа сохраняются без изменения. Первый actor11740/FT134413722165130537→
134413722285604295/Job8829a0f5… закрылся process_error1/valid/allclosed/noforce
12.05895с; seal1916/FT134413722285812542→134413722303767568/Job07201c1a…
также закрылся1/valid/allclosed/noforce1.81846с. Это не исполнение модели
и не отрицательный результат обучения.

493 меняет только собственный namespace, capacity case_id и обязательный
результат native gate. Постоянный semantic claim directory прежний:
PrimaryClaims/P8PrivateSymmetricM4V1. Перед новым допуском проверяются обе
реальные закрытые идентичности492, terminal result с native_launch_consumed=false,
отсутствие ticket/claim/gate и отдельный read-only SQL COUNT по попытке492.
Нулевая строка реестра проверяется наряду с исходной причиной отказа;
отсутствие каталога само по себе не доказывает неисполнение. Новая грамматика
идентификаторов проверяется до reserve. Старые reservations не освобождаются.

Source493 ещё требует AST/запуска/приёмки. Он использует готовый491 runtime;
компиляция и Calculate/Train/Cal/Test запрещены. Пять размеров, M4, P5 archive,
пределы ресурсов, sealer и независимый reader6 неизменны. Далее реальные
научные TrainCal→export/freeze→Evaluation и остальные сценарии P8; P7 отложен.
