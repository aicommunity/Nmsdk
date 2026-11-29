[CmdletBinding()]
param([Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ProducerSha256,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$SealSha256,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ProtocolSha256)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$SealSha256=$SealSha256.ToLowerInvariant()
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data';$id='canonical-pilot-full-379222ec-01'
$python='C:\Projects\nmsdk-axone-analysis\py313-mpl3107\Scripts\python.exe';$stdlib='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$producer="$control\Analyze-Server15CanonicalTargetClock-v2.py";$seal="$control\Seal-Server15Attempt-target-clock-v1.py"
$reader="$control\Analyze-Server15CanonicalStudy-v2.py";$readerSha='6a0c5fb174e504c22d9d8f0976197e7c5dd0c2c99e0bee95d955192dcb92a93e'
$protocol="$control\canonical-target-clock-v2.json"
$analysisProducer='6d949508c96569f1c724e9ac5c9e276c6660e61511c7be69d8402a759d2f6150'
foreach($dependency in @(@{path=$producer;sha=$ProducerSha256},@{path=$seal;sha=$SealSha256},
    @{path=$reader;sha=$readerSha},@{path=$protocol;sha=$ProtocolSha256})){
    if((Get-FileHash -LiteralPath $dependency.path).Hash -ne $dependency.sha){throw 'Declared target-clock dependency changed'}
}
$env:PATH='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows'
foreach($previous in @($id,"$id-analysis-03")){
    & $stdlib -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$previous\pointer.archive.json"
    if($LASTEXITCODE){throw 'Target-clock prerequisite readback failed'}
}
$lock=[IO.File]::Open("$data\Locks\native-worker.lock",[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::ReadWrite)
$locked=$false
try{
    $lock.Lock(0,1);$locked=$true;$analysisId="$id-target-clock-analysis-01";$output="$data\Experiments\$analysisId"
    if(Test-Path -LiteralPath $output){throw 'Fresh target-clock analysis required'}
    & $python -I -B $producer --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' `
        --gate-pointer "$data\Seals\$id\pointer.archive.json" --analysis-pointer "$data\Seals\$id-analysis-03\pointer.archive.json" `
        --archive-adapter $seal --archive-adapter-sha256 $SealSha256 `
        --canonical-reader $reader --canonical-reader-sha256 $readerSha --analysis-producer-sha256 $analysisProducer --protocol $protocol --output $output
    $analysisExit=$LASTEXITCODE
    if(!(Test-Path "$output\result.json")){throw 'Target-clock analysis has no terminal record'}
    Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
    Copy-Item -LiteralPath $producer -Destination "$output\analysis-producer.py"
    Copy-Item -LiteralPath $protocol -Destination "$output\protocol.json"
    & $stdlib -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --attempt $output --role analysis --seal-id $analysisId
    if($LASTEXITCODE){throw 'Target-clock analysis sealing failed'}
    & $stdlib -I -S -B $seal --data-root $data --archive-id '7d37d9df-beda-4bdd-9cc2-7068e364f154' --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
    if($LASTEXITCODE){throw 'Target-clock analysis readback failed'}
    if($analysisExit){throw 'Target-clock analysis failed; original model data preserved'}
}finally{if($locked){$lock.Unlock(0,1)};$lock.Dispose()}
