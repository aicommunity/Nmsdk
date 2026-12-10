# Чтение научного родителя P8: артефакты, Cal и freeze

Source497 продолжает квалифицированный496. Его no-ff объединение принято
только в рабочий candidate495: Root7909ce529f7541db7ad26809b2467e17a56d5ce2,
Bine0147a44f8d0228ee0698b1d5b4e65686b6cc480.
Whole TrainCal495 ещё не принят; accepted484 не менялся.

Новый artifact reader ограниченно разбирает фактический study inventory,
проверяет все имена, повторения, stored/raw SHA и размеры JSON/QCF,
допустимые кодировки и полный namespace. Actual post-Cal manifest связывается
с реальным execution-case, полным graph/class-definitions archive,
калибровочным отчётом и отдельным evaluation-freeze. Проверяются все
получатели, targets, thresholds, Cal states и компоненты fingerprints.
Байтовая согласованность не выдаётся за проверку алгоритма Train/Cal или
за native XML roundtrip: они остаются отдельными обязательными шагами.

Streaming Cal reader читает один целый joint window за раз: все native frames,
физические до/после изображения, монотонный clock и полный журнал.
Сохраняются только компактные экстремумы каждого из17 primary inputs
на получателя и решения по native spike histories. Собственный target и
исходные16 Cal foils не смешиваются с чужими положительными targets.
Порог воспроизводится через точное рациональное усреднение binary64;
полный proposal payload должен совпасть с native evidence. Реальные
threshold edits допускают изменение только LTZone.Threshold. NoGap,
CandidateRejected и ConfirmationFailed сохраняются как отрицательные исходы.
Чтение остальных получателей/окон не пропускается из-за их отрицательного
или пассивного статуса. Никаких моделей, подбора порога на Test или новых
физических предъявлений сам reader не выполняет.

Отдельный квалификатор497 имеет2ГиБ/16процессов/1800с/64МиБ новых выходов.
Он запускает14 новых проверок: codec на настоящем неизменном495 train0,
ошибочные SHA/path/encoding/JSON и сопоставление компактного численного
proposal с прежним независимым verifier на явно аналитических comparator
fixtures. Прежние тестовые классы не повторяются; импортируется только
фабрика fixtures. Эти сериализованные числа не являются Native observations.
Полный post-Cal родитель не синтезируется. Никакие первичные трассы
или полный study ради теста не подделываются.

Source497 проверен AST12 и отдельным заданием на .15:14/14, без skips,
ошибок и повторения прежних тестов. Producer Root188b7f182964cf2d9d361a4e9fa128b278793b68,
Binfc2ebd0130770b72ae91cd74984c6af452d6db1e. Worker16636,
FT134413776507858327–134413776523434924,
JobLocal\\AxoneWorker-6ba810ad-4085-42b6-af45-f34e092016b4:
natural0/valid/allclosed/noforce,1.5710049000335857с. Proof697байт,
SHAe4aa6a8fe4b5b25c0ffc7b58807435a020f10219f4a4ced66329db2cfd3dce14.
Raw receipts сохраняются в Attempts/p8-parent497-accepted.
Эти14/14 не
квалифицируют настоящий Cal stream или actual post-Cal export: нужны реальные
закрытые данные495 и соединяющий полный reader (Train/fresh joint/Cal/
export/provenance), затем native cold import и отдельный Evaluation.
Пока495 рассчитывает следующее окно, его модели не перезапускаются.
Все остальные случаи и сценарии P8, отложенный полный P7, интеграция,
чистая воспроизводимость и научный отчёт сохраняются в общей цели.
