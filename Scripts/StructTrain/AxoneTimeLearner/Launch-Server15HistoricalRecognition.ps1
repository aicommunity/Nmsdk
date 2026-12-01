[CmdletBinding()]
param()
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$control='C:\Projects\nmsdk-axone-control'
$controller="$control\Run-Server15HistoricalRecognition-f6c926e6-v1.py"
$protocol="$control\historical-recognition-reference-preparation-01\generated\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\P2-historical-recognition-reference-v1.json"
if((Get-FileHash -LiteralPath $controller).Hash -ne '6BA43A632F65AD39AF8AD4BB0C00A97BACFE02D1E5E965C1545F71CF32A8E56F' -or
   (Get-FileHash -LiteralPath $protocol).Hash -ne '33B3F4DDB88930E3B94A71DBF5D50AF683F7A88416AEA49E921F3052A01B19DC'){
    throw 'Published reference producer/protocol changed'
}
$active=Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe' OR Name='ninja.exe' OR Name='cl.exe' OR Name='link.exe' OR Name='cmake.exe'" |
    Where-Object {$_.CommandLine -and $_.CommandLine -match 'nmsdk-axone'}
if($active){throw 'Another axon native/build process is active'}
if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve 8 GiB before historical reference'}
$id='historical-recognition-reference-full-9db86b41-01';$output="$data\NativeChecks\$id"
$stem="$control\historical-recognition-reference-execution-01"
foreach($p in @($output,$stem+'.log',$stem+'.launch.json')){if(Test-Path -LiteralPath $p){throw 'Historical execution namespace exists'}}
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$sdk='C:\Projects\nmsdk-axone-sdks\9db86b41';$runtime="$data\Runtime\9db86b41-release-01"
$cache='C:\Projects\nmsdk-axone-builds\9db86b41-release-01\CMakeCache.txt'
$body="`$ErrorActionPreference='Stop';`$ProgressPreference='SilentlyContinue';`$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows';`$env:GIT_CONFIG_COUNT='2';`$env:GIT_CONFIG_KEY_0='gc.auto';`$env:GIT_CONFIG_VALUE_0='0';`$env:GIT_CONFIG_KEY_1='maintenance.auto';`$env:GIT_CONFIG_VALUE_1='false'; & '$python' -I -S -B '$controller' --source-root '$sdk' --runtime '$runtime' --cache '$cache' --protocol '$protocol' --data-root '$data' --output '$output' --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --expected-root-commit '9db86b414e900878efb9d8de376d986e8d8aedd5' --partition all --wall-seconds 900 --memory-bytes 2147483648 *> '$stem.log'; exit `$LASTEXITCODE"
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($body))
$p=Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
    CommandLine="C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -EncodedCommand $encoded"
}
if($p.ReturnValue -ne 0){throw 'Historical reference controller creation failed'}
$r=[ordered]@{kind='historical_recognition_reference_launch';process_id=$p.ProcessId;launch_method='Win32_Process.Create';
    started_utc=[DateTime]::UtcNow.ToString('o');published_declaration_root='c92da9bc10c0e3518084c65afa76a7897ef390c6';
    launcher_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant();
    reference_source_commit='9db86b414e900878efb9d8de376d986e8d8aedd5';expected_cases=2;
    controller_sha256=(Get-FileHash -LiteralPath $controller).Hash.ToLowerInvariant();
    protocol_sha256=(Get-FileHash -LiteralPath $protocol).Hash.ToLowerInvariant();output=$output;wrapper=$body;
    new_build_allowed=$false;full_passive_reexecution_allowed=$false}
$r|ConvertTo-Json -Depth 5|Set-Content -LiteralPath ($stem+'.launch.json') -Encoding UTF8
$r|Select-Object process_id,started_utc,expected_cases,output|ConvertTo-Json -Compress
