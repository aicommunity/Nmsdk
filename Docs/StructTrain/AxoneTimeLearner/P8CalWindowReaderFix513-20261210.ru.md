# Исправление Python name binding в reader окна Cal

512 завершился process_error1/valid/allclosed/noforce за0.11851149995345622с:
worker17016,FT134413865372042451–134413865373045348,
Local\AxoneWorker-5ed19fcc-f8b2-4f3a-b991-decc8476c23e. Перед вызовом declaration
Python счёл это имя локальным из-за поздней переменной с тем же именем.
Исходный отказ650байт/6b09804210150853a11ea6adea5e4984f5e398a71bf4bd8fa0e1f11ef252449a
сохраняется. Ни модели, ни Cal, ни compiler эта проверка не выполняла.
Native510 продолжает дальнейшие окна, full reader511 ждёт его закрытия.

513 переименовывает позднюю переменную в declaration_file. До чтения
требует фактический closed512 owner/job и точный отрицательный proof,
затем сохраняет прежний полный протокол одного completedCal0:30001native
frames/450015dense scalars, actual full images/events и три новых scalar
faults. Runtime508, exact Train499 и source context511 неизменны. Новый
reader source не разрешает повтор510, Train или Test. Сам513 ещё не
проверен AST и не исполнялся; whole Cal/fullP8 не приняты, P7 отложен.
