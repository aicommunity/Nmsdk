[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-f]{40}$')][string]$ReaderCommit,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ReaderSha256
)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ne 'AQUA3060'){throw 'Server .15 required'}
$gitDirectory='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd'
if(!(Test-Path -LiteralPath "$gitDirectory\git.exe")){throw 'Registered Git executable missing'}
$env:PATH=$gitDirectory+';'+$env:PATH
$env:GIT_CONFIG_COUNT='2';$env:GIT_CONFIG_KEY_0='gc.auto';$env:GIT_CONFIG_VALUE_0='0'
$env:GIT_CONFIG_KEY_1='maintenance.auto';$env:GIT_CONFIG_VALUE_1='false'
$control='C:\Projects\nmsdk-axone-control';$data='E:\Nmsdk-AxoneTimeLearner-Data';$sdk='C:\Projects\nmsdk-axone-sdks\0a8795fa'
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe';$archive='7d37d9df-beda-4bdd-9cc2-7068e364f154'
$reader="$control\Analyze-Server15LocalM4Study-history-cache-v1.py";$seal="$control\Seal-Server15Attempt-arbor-transaction-v1.py"
$sealSha='b5f41a387b843851b4a144f7861f35f39b8ac2460c026cc10b1d85348a4a4130'
$helper="$sdk\Scripts\StructTrain\AxoneTimeLearner\Analyze-Server15NativeProbeCost.py"
if((Get-FileHash -LiteralPath $reader).Hash -ne $ReaderSha256 -or (Get-FileHash -LiteralPath $seal).Hash -ne $sealSha){throw 'Registered analysis dependency changed'}
if(Get-CimInstance Win32_Process -Filter "Name='Test_PulseLib_StorageComponents.exe'"|Where-Object {$_.CommandLine -match 'nmsdk-axone'}){throw 'Own native model still active'}
$id='p5-local-span25-full-0a8795fa-01';$analysisId="$id-analysis-03";$output="$data\Experiments\$analysisId"
if(Test-Path -LiteralPath $output){throw 'Fresh corrected-analysis namespace required'}
if((Get-Volume -DriveLetter E).SizeRemaining -lt 20GB){throw 'Reserve 20 GiB for declared temporary projections'}
$helperSha=(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant()
& $python -I -S -B $reader --data-root $data --archive-id $archive --gate-pointer "$data\Seals\$id\pointer.archive.json" `
    --canonical-pointer "$data\Seals\canonical-pilot-full-379222ec-01\pointer.archive.json" `
    --cold-pointer "$data\Seals\p5-all-spans-cold-full-0a8795fa-01-analysis-01\pointer.archive.json" `
    --archive-adapter $seal --archive-adapter-sha256 $sealSha --gate-helper $helper --gate-helper-sha256 $helperSha `
    --output $output --all-spans --temporary-projections --reader-source-commit $ReaderCommit
$analysisExit=$LASTEXITCODE
if(!(Test-Path -LiteralPath "$output\result.json")){throw 'Corrected audit has no terminal record; preserve partial output'}
Copy-Item -LiteralPath $PSCommandPath -Destination "$output\controller-producer.ps1"
@{kind='axone_p5_history_reader_registration';schema_version=1;reader_source_commit=$ReaderCommit;
    reader_sha256=$ReaderSha256.ToLowerInvariant();native_source_commit='0a8795faaffcb0b01921334ae2c899b70ce8da05';
    native_pointer_sha256=(Get-FileHash -LiteralPath "$data\Seals\$id\pointer.archive.json").Hash.ToLowerInvariant();
    model_reexecuted=$false;original_failed_analysis_preserved=$true;source_producer_sha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()}|
    ConvertTo-Json -Depth 7|Set-Content -LiteralPath "$output\reader-registration.json" -Encoding UTF8
& $python -I -S -B $seal --data-root $data --archive-id $archive --attempt $output --role analysis --seal-id $analysisId
if($LASTEXITCODE){throw 'Corrected audit sealing failed'}
& $python -I -S -B $seal --data-root $data --archive-id $archive --verify-pointer "$data\Seals\$analysisId\pointer.archive.json"
if($LASTEXITCODE -or $analysisExit){throw 'Corrected independent audit failed; native data and both audit attempts preserved'}
