[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$RootCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{64}$')][string]$SealSha256
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 is required'}
if(Get-Process -ErrorAction SilentlyContinue | Where-Object {
    $_.ProcessName -in @('Test_PulseLib_StorageComponents','NeuroModelerConsole','cl','link','ninja')
}){throw 'A native calculation or build is active; this controller must wait'}
$data='E:\Nmsdk-AxoneTimeLearner-Data'
$short=$RootCommit.Substring(0,8)
$sdk="C:\Projects\nmsdk-axone-sdks\$short"
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$seal='C:\Projects\nmsdk-axone-control\Seal-Server15Attempt-binding-identity-v1.py'
$bounded='C:\Projects\nmsdk-axone-control\Validate-Server15BoundedStudy-v1.ps1'
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
if((Get-FileHash -LiteralPath $seal -Algorithm SHA256).Hash.ToLowerInvariant() -ne $SealSha256){throw 'Binding archive adapter changed'}
if((Get-FileHash -LiteralPath $bounded -Algorithm SHA256).Hash -ne '8E192288ACF07625D287125BD587AE2D3269FE71740574F0A103AE72B705E443'){throw 'Bounded controller changed'}
if((Get-PSDrive -Name E).Free -lt 8GB){throw 'Insufficient free data space'}
& $bounded -RootCommit $RootCommit -StudyId 'binding-identity' -ProtocolFile 'P8-binding-identity-v1.json' `
    -SmokeCase 'UModuleIdentityObservation.PreservesIdentityAcrossDynamicsAndCoefficientRebuild' `
    -PreflightTargets @('Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneTimeLearner.cpp.obj') `
    -WallSeconds 7200 -MemoryBytes 4294967296 `
    -PrerequisiteAnalysisId 'canonical-metadata-full-34e5817d-01-analysis-01' `
    -RootBranch 'work/axone_timelearner/15-binding-identity' -ModuleWorkBranch 'work/axone_timelearner/15-binding-identity' `
    -InitializerFile 'Initialize-Server15-managed-v3.ps1' `
    -InitializerSha256 'd2f3065bea185b28dc1a42bf6bbc4b46dd28e18e414dc5a691719cd8069dbd26'
if($LASTEXITCODE){throw 'Binding native checks failed; preserve this attempt'}
$id="binding-identity-full-$short-01"
& $python -I -S -B "$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15BindingIdentity.py" `
    --data-root $data --gate-pointer "$data\Seals\$id\pointer.archive.json" --archive-adapter $seal `
    --archive-adapter-sha256 $SealSha256 --archive-id $archive --output "$data\Experiments\$id-analysis-01"
$passed=($LASTEXITCODE -eq 0)
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt "$data\Experiments\$id-analysis-01" --role analysis --seal-id "$id-analysis-01"
if($LASTEXITCODE){throw 'Binding analysis sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$id-analysis-01\pointer.archive.json"
if($LASTEXITCODE){throw 'Binding analysis readback failed'}
if(!$passed){throw 'Binding analysis failed; inspect preserved result'}
