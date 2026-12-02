# Запуск очереди P6 v5

После [приёмки контроля](P6V5ControlAcceptance-20261202.ru.md)
и [связывания](P6V5RuntimeBinding-20261202.ru.md) серверная проверка
[публикации](P6V5RuntimePublication-20261202.json) приняла57 Git-blobs,
неизменность кода и библиотек и ancestry точного execution commit в93.
Проверка выполнена настоящим OwnedWorker:512 МиБ/16 процессов/600 с,
returncode0, все процессы закрыты, фактическое время6,0511283 с.
Полный журнал — E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p6-v5-runtime-publication-01.

Точный модельный источник — `41f4f1c4632c520791c84e19d747b8e751b0d879`,
Bin `c9aa9c6ff5c57c79d1604213f91855bdbf820a89`, PulseLib579d82af,
Rdkdaaf2836. Он включён в93 через `--no-ff` после Bin;
интеграционный root26a95330, Bin78d6a113. Более поздние документальные
commits не изменяют замороженный execution commit.

[Фактический launch](P6V5MatrixLaunch-20261202.json): PID10712,
создание02.12.2026 в11:53:46.4779750Z. SHA launch —
6151bc06d4fa12e0f6cb0ba6fb3cc0cd562a98f9cf4d230353423e03ca0fdf6e.
Контроллер `C:\Projects\nmsdk-axone-control\lineage-evaluation-v5-matrix-control-01`
подготовил отдельный SDK `C:\Projects\nmsdk-axone-sdks\41f4f1c4`.
Срез11:55:57 UTC подтверждает живого точного владельца, CMake и шесть
компиляторов; фаза building_execution_sdk, finished=false.

Далее автоматически выполняются capsule и пять групп по10 Native
с одним независимым читателем. Сохраняются25/50/100/200/480 мс,
все50 исходов P5, полный новый Cal/Test, прежние30 claims и данные.
Повторного обучения P5 нет. Запуск очереди и сборка ещё не означают
начала численной матрицы, её полноты или результата классификации.
