param([Parameter(Mandatory)] [string]$SourceRoot, [ValidateSet('I','II','III')] [string]$Label)
# Run from validation root in a VS 2022 x64 developer shell.
$ErrorActionPreference='Stop'
$core=Join-Path (Resolve-Path $SourceRoot) 'Libraries/Nmsdk-PulseLib/Core'
$out=New-Item -ItemType Directory -Force "Reports/StructTrainAutoPreset/Validation/$Label"
$build=New-Item -ItemType Directory -Force "Reports/StructTrainAutoPreset/_work/validation/tests$Label"
$py="import sys;sys.path.insert(0,'Scripts/StructTrainAutoPreset/Validation');from configs import *;[print(k,*inputs[k]) for k in keys]"
$data=python -X utf8 -c $py
if($LASTEXITCODE){throw 'patterns'}
Push-Location $build
try {
    cl /nologo /EHsc /std:c++20 /utf-8 /O2 /I"$core" "$PSScriptRoot/boundaries.cpp" "$core/AutoPreset.cpp" "$core/Normalization.cpp" /Fe:boundaries.exe
    if($LASTEXITCODE){throw 'compile boundary tests'}
    $options=if($Label -eq 'III'){'strict'}
    if($options){./boundaries.exe strict | Set-Content "$out/boundaries.csv"}else{./boundaries.exe | Set-Content "$out/boundaries.csv"}
    Get-Content "$out/boundaries.csv"
    if($LASTEXITCODE -and $options){throw 'boundary tests'}
    cl /nologo /EHsc /std:c++20 /utf-8 /O2 /I"$core" "$PSScriptRoot/nominal.cpp" AutoPreset.obj Normalization.obj /Fe:nominal.exe
    if($LASTEXITCODE){throw 'compile nominal'}
    $data | ./nominal.exe | Set-Content "$out/nominal.csv"
    if($LASTEXITCODE -or (Get-Content "$out/nominal.csv").Count -ne 65){throw 'nominal'}
} finally {Pop-Location}
