# Попытка387 и исправление чтения CMake cache388

## Фактический результат387

Попытка387 завершилась до запуска компилятора: worker natural process_error1,
valid/allclosed/no force,64.2891106с. FT134412247780319908/
134412248422131756. Owner1216 bytes SHA
f0980c41aa97a79f172d8c5f60749464e60604dded6f77f53ee7ec4d23ac6ee6;
proof868 bytes SHA
1ef579bbe90f41b6f8ca138ea054332775060d9b1bcd5731fcdb5c453b770c18.

В build380.templates был жёстко задан префикс
CMAKE_MAKE_PROGRAM:FILEPATH=. Фактический неизменённый cache проверенной
Release/Ninja сборки686 содержит CMAKE_MAKE_PROGRAM:UNINITIALIZED=
C:\Qt\Tools\Ninja\ninja.exe. Значение пути корректно; тип возник при явном
задании CMake-параметра и не определяет формат команды Ninja.

В output387 есть только source manifest, progress и отрицательный proof.
Нет compiler-templates, build-plan, obj, compile results/logs, link или EXE.
Успешная машинная компиляция этого снимка ещё не выполнялась.
Прежние380/387 остаются неизменными, их задачи повторно не запускаются.

## Новая попытка388

Контроллер388 сохраняет source9475/Pulse7e24/Bin27ff/base686 и исходный
build380. Заменяются только функция получения Ninja templates и namespace
новой попытки. Допустимы единственная запись FILEPATH/STRING/UNINITIALIZED,
непустой абсолютный путь и имя ninja.exe. Отсутствие, дубли, неизвестный
тип, относительный путь и другой executable отвергаются. Перед компиляцией
проверяются настоящий cache и две настоящие compiler commands, включая
тождество MSVC. Cache и старые каталоги не редактируются.

Новая немодельная проверка охватывает9 положительных/отрицательных
parser cases, чтение реальных двух templates, AST нового controller,
его собственную source declaration и main/worker routing без порождения
реального build. Это проверка изменённого пути исполнения; старые9 source385,
14 source376,400-generation, две/Zs,373 и361 не повторяются.

Первый machine-code job388:6ГиБ/16процессов/7200с, priority BELOW_NORMAL,
compiler auxiliary1800с. Ровно Cal.cpp и полный NativeProbe TU, link и list23,
без test bodies/Calculate/Train/Cal. Собственная новая AST/preflight:
512МиБ/16/600с. Успешные obj сохраняются до любых последующих metadata checks;
при их появлении продолжать с них, не компилировать заново ради оформления.

## Ресурсы и незавершённые работы

17:36UTC .15: доступно26.02ГиБ RAM из31.86, C244.66ГиБ, E1577.43ГиБ.
Внешние процессы не изменялись.17:37 original authority319 и publisher375
имеют прежние FT и увеличивающееся CPU. Все10 Native g19 на.15 сохраняют FT.
P6 main170/260 полных + local50 =220/310; g18/19/20 ещё published.
Это не завершение P6/P7/P8. После новой сборки остаются actual artifact
admission, единственный Native23 и независимое чтение всех результатов,
затем durable store382/383, основные научные Cal/Test, P7/P8 и интеграция.
## Действительная проверка388 и запуск

Новая AST и formatted-wrapper parser прошли на.15. Ограниченный preflight
закрылся natural0/valid/allclosed/no force9.3562592с, FT
134412253315756557/134412253408561958. Все9 parser cases приняты, две реальные
команды из неизменённого build.ninja извлечены и связаны с заданным MSVC.
Proof1022 bytes SHA
64cd23e3e291d00e23b69f8f525956d83e3c0c8109abe9cfc2e8c1b6c8a5ab92.
Отдельный conhost на момент main signal ещё присутствовал, затем Job закрылся
естественно; принудительного закрытия не было. Это не выполнение compiler
или моделей. Повторять пройденный preflight ради упаковки не требуется.

Задача AX388-First-Cal-Machine-Code-n15-01 зарегистрирована один раз после
закрытия preflight и свежей проверки памяти. Факт регистрации сам по себе
не является результатом сборки; проверять kernel/owner/compile results.
При staging две проверки регистратора были отвергнуты до создания задач:
первоначально было унаследовано имя старой AX387; затем source descriptor
компилятора был ошибочно использован для qualifier. Для preflight создан
отдельный exact descriptor. Старые388 production source bytes не изменялись;
последующие оба ValidateOnly дали parser_errors0, настоящий preflight выполнен
только один раз.

Receipts386 (preflight/recovery) и387 (preflight/отрицательный build) сохранены
в Attempts/closed-codegen387-evidence-01:51 исходный файл,67332 bytes;
manifest SHA41f6ad3e92fd5018f11e1d7d05ff4dd04f65d36570d63d11b5eb6bd4990fc7f2.
Транспортные размеры/SHA проверены. Архивы исходников и научные данные
в Git не включаются.