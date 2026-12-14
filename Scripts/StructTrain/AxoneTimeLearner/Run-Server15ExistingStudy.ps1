[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [Parameter(Mandatory=$true)][ValidatePattern('^[a-z][a-z0-9-]{1,63}$')][string]$StudyId,
      [Parameter(Mandatory=$true)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9._-]*\.json$')][string]$ProtocolFile,
      [Parameter(Mandatory=$true)][string]$SmokeCase,
      [ValidateRange(1,10800)][int]$WallSeconds=10800)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
$data='E:\Nmsdk-AxoneTimeLearner-Data';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$short=$RootCommit.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$short";$build="C:\Projects\nmsdk-axone-builds\$short-release-01";$runtime="$data\Runtime\$short-release-01"
$seal='C:\Projects\nmsdk-axone-control\Seal-Server15Attempt-profile-v8.py'
if((Get-FileHash -LiteralPath $seal).Hash -ne 'C9142DC754F7F54B7A17B8A631AEC5DAE7FDC50519D5F322F48C4E144D7952CB'){throw 'Archive adapter changed'}
$buildPointer="$data\Seals\build-$short-01\pointer.archive.json"
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer $buildPointer
if($LASTEXITCODE){throw 'Built SDK readback failed'}
$built=Get-Content -LiteralPath $buildPointer -Raw | ConvertFrom-Json
if(!$built.status.entrypoint_completed -or $built.status.build_exit -ne 0 -or $built.status.deployment_exit -ne 0){throw 'A complete successful build is required'}
$busy=Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('cl.exe','ninja.exe','Test_PulseLib_StorageComponents.exe','NeuroModelerConsole.exe')}
if($busy){throw 'An existing build or model process must close before this standalone study'}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
foreach($scope in @('smoke','full')){
    $id="$StudyId-$scope-$short-01";$output="$data\NativeChecks\$id"
    if(Test-Path -LiteralPath $output){throw 'A study attempt already exists; preserve it and use a new declared identity'}
    $arguments=@('-I','-S','-B',"$sdk\Scripts\StructTrain\AxoneTimeLearner\Run-Server15NativeGate.py",
      '--source-root',$sdk,'--runtime',$runtime,'--cache',"$build\CMakeCache.txt",'--protocol',
      "$sdk\Bin\Configs\SpikeSamples\StructTrain\AxoneTimeLearner\protocols\$ProtocolFile",
      '--data-root',$data,'--output',$output,'--archive-id',$archive,'--expected-root-commit',$RootCommit,
      '--partition','all','--wall-seconds',"$WallSeconds",'--memory-bytes','2147483648')
    if($scope -eq 'smoke'){$arguments+=@('--case-id',$SmokeCase)}
    & $python @arguments;$gateExit=$LASTEXITCODE
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    @{kind='axone_existing_sdk_study_invocation';schema_version=1;root_commit=$RootCommit;study=$StudyId;
      protocol_file=$ProtocolFile;smoke_case=$SmokeCase;wall_seconds=$WallSeconds;scope=$scope;
      producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash} |
      ConvertTo-Json | Set-Content -LiteralPath "$output\controller-invocation.json" -Encoding UTF8
    & $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role native --seal-id $id
    if($LASTEXITCODE){throw 'Native study sealing failed'}
    & $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Native study readback failed'}
    if($gateExit){throw 'Failed physical study preserved; later scope was not started'}
}
