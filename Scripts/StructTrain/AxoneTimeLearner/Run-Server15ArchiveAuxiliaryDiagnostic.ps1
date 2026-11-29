$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$vcvars='C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvarsall.bat'
$developerEnvironment=& $env:ComSpec /d /c ('call "'+$vcvars+'" x64 -vcvars_ver=14.40.33807 >nul && set')
if($LASTEXITCODE){throw 'Native compiler environment failed'}
foreach($line in $developerEnvironment){if($line -match '^([^=]+)=(.*)$'){[Environment]::SetEnvironmentVariable($Matches[1],$Matches[2],'Process')}}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+$env:PATH
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
& $python -I -S -B "$control\Relink-Server15ArchiveAuxiliaryDiagnostic-v1.py" --spec "$control\archive-auxiliary-stdout-v1.json"
if($LASTEXITCODE){throw 'Auxiliary relink/diagnostic failed; preserve its output'}
& $python -I -S -B "$control\Seal-Server15Attempt-profile-v8.py" --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' `
    --attempt "$data\NativeChecks\archive-aux-stdout-9be7e8ba-01" --role native --seal-id 'archive-aux-stdout-9be7e8ba-01'
if($LASTEXITCODE){throw 'Auxiliary diagnostic sealing failed'}
