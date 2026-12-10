# Исправление импорта перед первым Cal

503 завершился в подготовительной части до case-worker, reservations и Native:
model_identity.py импортирован с временным top-level именем, хотя его
относительный import требует package Scripts.StructTrain.TimeLearner.
Original C/p8-cal503-owner-01/result.json complete=false/finished=true
сохраняется. Это отказ Python loader, не результат модели или Cal.

504 меняет только Python package name и создаёт свежие собственные имена
контроллера/attempt. Исходная физическая Cal задача, CPP500, успешный501/502
runtime5636c1f4…, original Train499 и постоянный physical key неизменны.
Никакого нового compiler или повторного Train. До исполнения дополнительно
обязательны фактические Task Scheduler stateReady/exit1 старого503,
его сохранённый ImportError, read-only SQL COUNT allocations=0 для прежнего
attempt, отсутствие case-worker/job и primary directory. Затем прежний
Cal-only admission выполняется в новом ограниченном case-worker. Если хотя бы
одна проверка не докажет отсутствие старого запуска, новая модель запрещена.
В самом case-worker эти проверки повторяются перед резервированием.

Новый код/протокол ещё не проверены серверной AST и не исполнялись. Подробный
Cal-only контракт остаётся в P8RetainedCal503-20261210.ru.md; новый воспроизводимый
протокол — P8-retained504-Cal-only-v1.json.30raw47944байт успешных501/502
сохраняются в Attempts/p8-501-502-accepted; OBJ/EXE/dependency indices в Git
не копируются. Full P8/Cal/Test ещё не приняты. P8 продолжается раньше P7.
