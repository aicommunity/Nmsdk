[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$initializer='C:\Projects\nmsdk-axone-control\p6-v5-runtime-producers-01\Initialize-Server15-reference-v4.ps1'
$expected='5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
if((Get-FileHash -LiteralPath $initializer -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected){
    throw 'Qualified initializer differs'
}
$sdk='C:\Projects\nmsdk-axone-sdks\e474f3a4-source-01'
$evidence='E:\Nmsdk-AxoneTimeLearner-Data\Setup\prepare-e474f3a4-P7-control-source-01'
if((Test-Path -LiteralPath $sdk) -or (Test-Path -LiteralPath $evidence)){
    throw 'Fresh source SDK and evidence namespaces required'
}
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$vcpkg='C:\Projects\vcpkg-5cad'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
if(!(Test-Path -LiteralPath "$vcpkg\vcpkg.exe") -or !(Test-Path -LiteralPath $python)){
    throw 'Existing qualified tools required; this source preparation must not install tools'
}
$beforeTool=(Get-FileHash -LiteralPath "$vcpkg\vcpkg.exe").Hash
$beforePython=(Get-FileHash -LiteralPath $python).Hash
$beforeBaseline=(& $git -C $vcpkg rev-parse HEAD).Trim()
if($LASTEXITCODE -or $beforeBaseline -ne '5cad485d1ddb649c8fa1022bf0b3908555e6e6ba'){
    throw 'Existing qualified vcpkg baseline required'
}
& $initializer -RootCommit 'e474f3a4c8d6be174198cde08842414fe2dd230c' `
    -RootBranch 'work/axone_timelearner/138-robustness-control-aggregate' `
    -ModuleWorkBranch 'work/axone_timelearner/138-robustness-control-aggregate' `
    -CloneRoot $sdk -ReferenceRoot 'C:\Projects\nmsdk-axone-sdks\950e60e7' `
    -SupplementalReferenceRoot 'C:\Projects\nmsdk-axone-timelearner' `
    -VcpkgRoot $vcpkg -DataRoot 'E:\Nmsdk-AxoneTimeLearner-Data' `
    -EvidenceRoot $evidence -ExpectedVolumeSerial 'CC129017'
if(!$?){throw 'Source SDK initialization failed'}
if((Get-FileHash -LiteralPath "$vcpkg\vcpkg.exe").Hash -ne $beforeTool -or
   (Get-FileHash -LiteralPath $python).Hash -ne $beforePython -or
   (& $git -C $vcpkg rev-parse HEAD).Trim() -ne $beforeBaseline){
    throw 'Shared qualified tool identity changed'
}
if($LASTEXITCODE){throw 'Final tool identity query failed'}
@{kind='axone_P7_source_sdk_wrapper';schema_version=1;source_sdk=$sdk;
    expected_source='e474f3a4c8d6be174198cde08842414fe2dd230c';
    shared_tool_identities_unchanged=$true;models_executed=$false;build_started=$false}|
    ConvertTo-Json -Compress
