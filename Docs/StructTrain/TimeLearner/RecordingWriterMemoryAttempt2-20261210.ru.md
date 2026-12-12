# Поправка измерения памяти writer: attempt2

Recording-WriterMemory-20261210-a1 завершился отказом fixture, cgroup закрыта,
Main lease released. Исходные outputs не удалены. У256 потоков по17 отдельных
каналов суммарная schema metadata превысила128KiB; runtime корректно отказал,
и этот отказ не является доказательством роста памяти writer.

Также getrusage.ru_maxrss сохранил прежний пик Python до exec: для memory-1
он уже до writer равнялся33832960 bytes при текущем RSS8933376. Для memory-4
прежний пик37502976 при RSS8798208. Эти разности **не принимаются** как
дополнительная память writer. Научные verdict и memory gate по ним не выдаются.

Recording-WriterMemory-20261210-a2 использует Rdk
474d6607b30dd996f919300a1aa65176ada7c667, прежние toolchain и ограничения
из RecordingPerformanceDeclaration. Изменён только measurement fixture:

- baseline — фактический VmRSS текущего exec image, peak — VmHWM того же image;
  прежние getrusage peaks сохраняются отдельными диагностическими полями;
- memory-1 и memory-4 используют matrices2×131067: две полные wire tiles по1MiB,
  чтобы одновременно удерживать заполненные buffers четырёх потоков;
- memory-256 использует256 matrices1×17, а не17 отдельных metadata channels
  каждого потока. Требования writer, chunk, buffer и schema budget не ослаблены.

IDs memory-1/4/256, permission-denied и file-limit, fresh directories/source,
полная closure/readback и Source/SHA guards сохраняются. Истинный ENOSPC и
разрыв общего SMB mount по-прежнему не заявляются. Предел8MiB не изменён;
из RSS не вычитается предполагаемый размер codec или allocator.
