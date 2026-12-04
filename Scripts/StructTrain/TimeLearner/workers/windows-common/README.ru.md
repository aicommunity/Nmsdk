# Скрытые управляющие задания Windows

`start-hidden-python-task.ps1 -RequestPath <request.json>` создаёт новое
задание Task Scheduler, используя `pythonw.exe` из той же установки,
что объявленный `python.exe`. Существующее задание не заменяется.
Нативный backend уже использует `CREATE_NO_WINDOW`; флаг `Settings.Hidden`
скрывает только запись Task Scheduler и не скрывает окно `python.exe`.

Запрос содержит `kind=timelearner_hidden_python_task`, `schema_version=1`,
`task_name`, `python_executable`, `worker_script`, `worker_sha256`,
`working_directory`, `controller_user`, `maximum_wall_seconds`.
Контроллер читает свою декларацию из собственного каталога. До импорта
рабочих модулей он должен направить stdout/stderr в свои журналы:
у pythonw эти потоки могут отсутствовать. Процессы CLI, Git и PowerShell
внутри контроллера также запускать с `CREATE_NO_WINDOW`, сохраняя журналы.

Изменение относится к новым заданиям. Действующий контроллер, SDK и
runtime не изменять. Скрытие окна действующего контроллера допустимо
отдельным вспомогательным заданием только после проверки PID, времени
создания и executable по его записанному владельцу; завершать процесс
для скрытия окна нельзя. Видимость окна не является способом отмены:
отмена проходит через штатный протокол owned process.
