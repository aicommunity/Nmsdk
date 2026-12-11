# Отдельный frozen context полного managed interleaved reader /646

На .15 создан новый C:\Projects\nmsdk-axone-control\
p8-reader646-context-frozen-01, modules25. Старый607 и работающие consumers
не менялись. В новый контекст вошли18неизменных модулей из квалифицированного
607, новый общий parent и6interleaved модулей: schedule, peer ledger,
numeric journal, receipts, physical Train и полный parent. Все7обновлённых
production files побайтово совпадают с прошедшими643 полной положительной/
отрицательной retained регрессией и49tests; повторного чтения архивов нет.

Новый p8_interleaved_reader_context.load_reader_context требует ровно25
объявленных модулей и точное соответствие namespace. Все source bytes
проверяются до любого изменения canonical module bindings. Проверяется
отсутствие directory redirect и один общий PhysicalTrainStream для local/
sequential/interleaved кода. Полный reader должен использовать именно
квалифицированные physical и Cal функции, без fallback на SDK/старый контекст.
Запись __pycache__ отключена; после tests повторно проверены все25файлов,
весь namespace, старые19модулей и неизменность SDK source closure.

## Реальная серверная квалификация

Source Root5b5c9a3d0cfc14ba32e29202b3de44edd6d7dd6e /
Binbcf4aa9db80b46fb5641f9e4fb4a31b777276a07,
22source files, packs95380/25339B, server AST/ValidateOnly0errors.
AX646-FrozenFullReaderContext зарегистрирован единожды.

Все55test methods прошли:49предыдущих component/API controls и6проверок
целостности контекста. Новые fault controls отвергают отсутствующий inventory
member, неверный code hash, лишний файл, потерю настоящего файла, подмену
source bytes и path escape. При каждом отказе canonical parent module должен
остаться прежним объектом. Это проверки source closure, не Native/научный опыт.
Подлинные модели, Train/Cal/Test, claims и reserves не запускались.

Job Local\AxoneWorker-d4fcddbd-c50e-4f6c-86f2-2f8fe4a6a426,
PID9228/creation134414926650762451/exit134414926807483016,
2GiB/16/1800с, natural0/valid/allclosed/noforce за15.689с.

Точный module inventory10009B /
3d55af344f264feb1d2f8d0eb3ec6543f7f443941c36f3b80ea29dc509ef91a6
сохранён без EOL normalization в Bin/Configs/SpikeSamples/StructTrain/
AxoneTimeLearner/P8/interleaved-reader-context-v1/context646.json.
Манифест содержит все25SHA/размеры и происхождение каждого файла;
новые7модулей привязаны к текущим Git blobs, остальные18 — к exact607proof.
Для будущего допуска caller обязан связать этот Git inventory с настоящими
closed646 proof/owner и повторно проверить source bytes перед импортом.

15compact metadata receipts+inventory/attrs сохранены на .15E Reviews/
p8-context646-qualification-01 и Root/Bin Attempts/p8-context646.
Production source modules остаются в отдельном frozen каталогеC:;
научные данные и heavy projections по-прежнему .15E, в Git их нет.

## Следующее

Ресурсный допуск и фактическое первое исполнение исходной R2seq/roundrobin
пары488 с теми же M4/25мс/matrix0-1. Полный assembled interleaved Native
путь ещё не принят: actual_M4_interleaved_Native_read=false,
actual_full_R2_scientific_acceptance=false. После закрытия нужны весь архив/
quantity/полное независимое чтение и отдельные Test/cold imports. Local
interleaved methods, остальные условия P8, основная P7 и10partial P6 остаются.
Итоговая цель не завершена.