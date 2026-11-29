[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
      [ValidateRange(1,1000)][int]$ProtocolVersion=1)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$SealSha256=$SealSha256.ToLowerInvariant()
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$native="$control\Validate-Server15BoundedStudy-v1.ps1";$seal="$control\Seal-Server15Attempt-tree-physical-v1.py"
if((Get-FileHash $native).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443' -or
   (Get-FileHash $seal).Hash -ne $SealSha256){throw 'Tree physical verification dependency changed'}
# A source/build continuation is not a second native worker. Wait for the
# current owned task to finish; keep the production byte-range lock intact.
$active=@(Get-CimInstance Win32_Process | Where-Object {
    $_.Name -in @('cmake.exe','ninja.exe','cl.exe','vcpkg.exe','NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe') -and
    $_.CommandLine -like '*nmsdk-axone*'
})
if($active.Count){throw 'An owned axonal build or model is still active; preserve it and wait'}
if((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024 -lt 8GB){throw 'Reserve at least 8 GiB before the 4 GiB native job'}
foreach($id in @('uniform-node-profile-full-ec479435-01-analysis-01','canonical-metadata-full-34e5817d-01-analysis-01')){
    & $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$id\pointer.archive.json"
    if($LASTEXITCODE){throw 'Tree physical prerequisite integrity failed'}
    if((Get-Content "$data\Seals\$id\pointer.archive.json" -Raw | ConvertFrom-Json).status.analysis_complete -ne $true){throw 'Tree physical prerequisite audit failed'}
}
& $native -RootCommit $RootCommit -StudyId 'tree-physical' -ProtocolFile "P2-tree-physical-equivalence-v$ProtocolVersion.json" `
    -SmokeCase 'A2Physical/AxoneTreePhysicalStudy.ComparesEveryNodeAndPreservesQuietGrowth/chain_span25_f20000' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneTreePhysicalStudy.cpp.obj') `
    -WallSeconds 7200 -MemoryBytes 4294967296 -PrerequisiteAnalysisId 'uniform-node-profile-full-ec479435-01-analysis-01' `
    -PrerequisiteNativeGateId 'uniform-node-profile-full-ec479435-01' `
    -RootBranch 'work/axone_timelearner/11-tree-physical-equivalence' -ModuleWorkBranch 'work/axone_timelearner/11-tree-physical-equivalence' `
    -InitializerFile 'Initialize-Server15-managed-v2.ps1' -InitializerSha256 '511682B5643FCC2CDB28AB17A5B8C0682C4D8572BA0AB292238DDF04DEA179B5'
if(!$?){throw 'Tree physical native execution failed'}
$short=$RootCommit.Substring(0,8);$sdk="C:\Projects\nmsdk-axone-sdks\$short";$id="tree-physical-full-$short-01"
$output="$data\Experiments\$id-analysis-01";$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15TreePhysicalStudy.py" `
    --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $SealSha256 --gate-helper $helper `
    --gate-helper-sha256 (Get-FileHash $helper).Hash.ToLowerInvariant() --output $output
$analysisExit=$LASTEXITCODE
if(!(Test-Path "$output\result.json")){throw 'Tree physical independent audit has no terminal record'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id "$id-analysis-01"
if($LASTEXITCODE){throw 'Tree physical audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Tree physical audit readback failed'}
if($analysisExit){throw 'Tree physical audit failed; original model observations preserved'}
