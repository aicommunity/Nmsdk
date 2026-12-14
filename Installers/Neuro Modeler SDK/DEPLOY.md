# Развёртывание Neuro Modeler на Windows

## RU

## Требование: Visual C++ Redistributable

Для запуска Neuro Modeler на целевой машине Windows необходим **Microsoft Visual C++ 2015–2022 Redistributable (x64)**.

- Сборка с пресетом **localqt** (Qt 5.15.2 из `C:\Qt\5.15.2\msvc2019_64`) соответствует инструменту **VS2019**; на целевой машине должен быть установлен пакет, содержащий runtime 14.28.x.
- Рекомендуется установить официальный пакет «Visual C++ 2015–2022 Redistributable (x64)» с сайта Microsoft.
- Ссылка на загрузку: https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

**Важно:** для сборки под развёртывание с локальным Qt 5.15.2 (msvc2019_64) используйте **только** пресеты **win-vs2019-release-localqt** / **win-vs2019-debug-localqt**. Пресеты «VS2022 + локальный Qt 5.x» удалены: Qt 5.15.2 msvc2019_64 собран под VS2019 (v142), а проект под VS2022 — под v143; смешение CRT в одном процессе ведёт к падению на чистой Windows (APPCRASH в MSVCP140.dll). Исправление невозможно без перехода на VS2019 для всей сборки.

Для пресетов win-vs2019-*-localqt зависимости vcpkg (curl, boost, glog и т.д.) собираются с **триплетом x64-windows-v142** (инструмент VS2019, v142), так что все DLL в `Bin\Platform\Win` используют один и тот же CRT (v142), как и Qt из C:\Qt.

---

## EN

## Requirement: Visual C++ Redistributable

Для runtime Neuro Modeler на target machine Windows is required **Microsoft Visual C++ 2015–2022 Redistributable (x64)**.

- Build с preset **localqt** (Qt 5.15.2 из `C:\Qt\5.15.2\msvc2019_64`) matches tool **VS2019**; на target machine must be installed package, containing runtime 14.28.x.
- Recommended set official package «Visual C++ 2015–2022 Redistributable (x64)» с site Microsoft.
- Link на download: https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist

**Important:** для build под deployment с local Qt 5.15.2 (msvc2019_64) use **only** presets **win-vs2019-release-localqt** / **win-vs2019-debug-localqt**. Presets «VS2022 + local Qt 5.x» removed: Qt 5.15.2 msvc2019_64 built под VS2019 (v142), а project под VS2022 — под v143; mixing CRT в one process leads к crash на clean Windows (APPCRASH в MSVCP140.dll). Fix impossible без transition на VS2019 для entire build.

Для presets win-vs2019-*-localqt dependencies vcpkg (curl, boost, glog и т.д.) are built с **triplet x64-windows-v142** (tool VS2019, v142), так what все DLL в `Bin\Platform\Win` use one и тот же CRT (v142), как и Qt из C:\Qt.

---

## NeuroModeler 1.2.3.0 x64

Для выпуска использован комплект Release MSVC 14.52 с Qt и зависимостями из исследовательской сборки. Сборка выполняется при NMSDK_EDUCATION_TEST=OFF и NMSDK_RELEASE_VERSION=1.2.3.0 в окружении процесса. После создания тега явное указание версии не нужно.

В PowerShell из каталога установщика укажите в $runtime каталог Release после развёртывания Qt, в $crt каталог Microsoft.VC145.CRT x64, в $stage полный путь к новому каталогу.

```powershell
python stage_release.py $runtime $crt $stage
if ($LASTEXITCODE) { throw 'Staging failed' }
$check = (Resolve-Path verify_release.py).Path
Push-Location $stage
try {
    $proc = Start-Process 'C:\Program Files (x86)\Actual Installer\actinst.exe' -ArgumentList "/S `"$stage\release.aip`"" -WindowStyle Hidden -Wait -PassThru
    if ($proc.ExitCode) { throw 'Build failed' }
    python $check
    if ($LASTEXITCODE) { throw 'Verification failed' }
} finally { Pop-Location }
```

Actual Installer Free 5.6 требует SourceFolder. Для этой версии используйте созданный release.aip. Исходный проект формата 6.5 служит шаблоном. Проверка рассчитана на собственную сборку 5.6 с архивами MSZIP. Она сверяет распакованные файлы с InstallSourcesQt. В поставке 109 проектов из NM-Neurons, MC0-RCN и MC-Muscles. Справка открывается из Bin/Help/ru/index.html. Перед обновлением сохраните копию пользовательских проектов, поскольку установщик заменяет одноимённые файлы.

### Итоговая сборка Actual Installer 6.5

Для 1.2.3.0 использована версия 6.5. Предыдущий пример с release.aip относится только к пробной сборке 5.6. Для 6.5 задайте те же переменные и новый пустой путь $stage. Используйте шаблон NeuroModelerQt.aip с абсолютными путями в рабочей копии.

```powershell
python stage_release.py $runtime $crt $stage
if ($LASTEXITCODE) { throw 'Staging failed' }
$check = (Resolve-Path verify_release65.py).Path
Push-Location $stage
try {
    $f = "$pwd\NeuroModelerQt.aip"
    $s = [IO.File]::ReadAllText($f).Replace('=.\InstallSourcesQt',"=$pwd\InstallSourcesQt").Replace('SetupFolder=.','SetupFolder='+$pwd).Replace('SetupFile=.\','SetupFile='+$pwd+'\')
    [IO.File]::WriteAllText($f,$s,[Text.UTF8Encoding]::new($true))
    $proc = Start-Process 'C:\Program Files (x86)\Actual Installer\actinst.exe' -ArgumentList "/S `"$f`"" -WorkingDirectory $pwd -WindowStyle Hidden -Wait -PassThru
    if ($proc.ExitCode) { throw 'Build failed' }
    python $check
    if ($LASTEXITCODE) { throw 'Verification failed' }
} finally { Pop-Location }
```

Проверены оба раздела ZIP, 1139 файлов приложения и Uninstall3.exe. Из каталога verified выполнен запуск NeuroModelerConsole и NeuroModeler на Article2022/Fig5 с параметрами `-s -t 0.4 -x`. Для GUI использован внешний модуль Qt offscreen. Интерактивная установка и удаление в Windows не проверялись.

SHA-256 файла NeuroModelerQt-1.2.3.0.exe для публикации равен `18801b8749a39ae6ed5a754280dd7d1c615b8b855f80ffded726bdc43b79899e`.
