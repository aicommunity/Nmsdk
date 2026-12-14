# Отдельная сборка последовательного координатора P8

На .15 запущен владелец `AX210-Arbor-Sequence-Build-01` для точного root
`acff4e4800039d55c23d78b4ec59448f867c5920`, Bin
`b5087cd026b391367961f63cec60336a047e2c73`, PulseLib
`011c464824cbd4a7b6f0b04fbbcb082c31f98547`, Rdk
`d59225a760d62de3ebb5843a0355e8130d6d0dc0`.
Сначала подготавливается отдельный чистый SDK, затем сверяются источник
и оба опубликованных протокола10/24. Сборка использует проверенный
профиль .15 MSVC14.40/Qt5.15.2/vcpkg5cad и один процесс компилятора.
Три object preflight проверяют новый координатор, привязку тренера
и настоящий translation unit NativeProbe с включёнными fixtures.

SDK: `C:\Projects\nmsdk-axone-sdks\acff4e48`.
Build: `C:\Projects\nmsdk-axone-builds\acff4e48-arbor-sequence-release-01`.
Runtime: `E:\Nmsdk-AxoneTimeLearner-Data\Runtime\acff4e48-arbor-sequence-release-01`.
Результат владельца:
`C:\Projects\nmsdk-axone-control\arbor-sequence-build-210-owner-01\result.json`.
Реальные команды и их выходы сохраняются во внешних Build/Reviews наE:.
Точные оператор и описание транспорта включены в
`Scripts/StructTrain/AxoneTimeLearner/Operations/arbor-managed-sequence-210`.

Срез фиксирует запуск подготовки; компиляция и тесты ещё не приняты.
Владелец не запускает моделей. После успешной сборки нужны фактическая
24-case приёмка и отдельное научное применение к пяти корпусам M=4.
Инженерный источник M=2 не заменяет эти серии. Полный P8 по-прежнему
включает локальные сессии, чередование закрытых предъявлений и общую
пластичность. Действующая основная P6 на SDK0af остаётся отдельной.
