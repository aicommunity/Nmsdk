# Прерванный локальный Train568: граница восстановления

Сохранённый комплект594 содержит файлы train0.json.zlib…train42.json.zlib,
а также частичные train43.csv.qcf и train43-feedback.csv.qcf. Файлы
training-report, training-windows, frozen-archive и export-manifest отсутствуют.
Наблюдение595/596 перечисляет имена файлов; поле
completed_window_observation_ordinals не является независимым чтением
содержимого этих окон или сертификатом завершения Train.

В фактически скомпилированном test root7b1fb7cf99e6b243780e16aa1d9d0dc284d788f3
файл Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificTrainCal.cpp
имеет Git blob43b689805b07a06673d44e6cc0ea85f239374349. Его Train создаёт
AxoneArborLocalSequence заново, выполняет Next/Begin/Finish до конца и
только затем пишет training-report и training-windows. Доступны полный
ExecutesPublishedTrainingAndJointCalibration и
ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain; второй
восстанавливает завершённую физику Train и запускает свежий Cal, а не
частично выполненную сессию обучения. Динамический checkpoint не заявлен.
Перезапуск полного Train с пропуском43окон этим интерфейсом не поддержан.

Поэтому найденные наблюдения сохраняются как данные технически
прерванной попытки, а не вход для автоматического продолжения Train.
Дальнейшее выполнение именно этого uniform teacher_plastic25мс случая
требует отдельного управляемого повтора: неизменные научные входы и
физический ключ, явная ссылка на original568 и reboot587/retention594,
новая принадлежность исполнителя, собственные закрываемые процессы,
явный учёт исходных и новых данных и особое разрешение однократного
технического повтора. Исходный first claim не удалять и не переписывать.
Прежняя попытка не становится научным отрицательным исходом.

Повтор пока не запущен. Десять hetero-условий595–597 — другие ранее
объявленные случаи, не замена обязательному uniform-случаю568.
