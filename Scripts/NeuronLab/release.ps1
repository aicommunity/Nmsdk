# Run the deployed Release binaries with an isolated project, from Bin/Platform/Win.
param([Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$platform = Join-Path $root 'Bin/Platform/Win'
$exe = Join-Path $platform 'NeuroModeler.exe'
$console = Join-Path $platform 'NeuroModelerConsole.exe'
if (Test-Path -LiteralPath $OutputPath) { throw 'Use an unused output path' }
$dir = (New-Item -ItemType Directory -Path $OutputPath).FullName
Copy-Item -LiteralPath (Join-Path $root 'Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5') -Destination (Join-Path $dir 'model') -Recurse
$model = Join-Path $dir 'model/project.ini'
$oldHome = $env:NMSDK_LAB_HOME
$oldAssets = $env:NMSDK_LAB_ASSETS
try {
    $env:NMSDK_LAB_HOME = Join-Path $dir 'lab'
    $env:NMSDK_LAB_ASSETS = $null
    $app = Start-Process -FilePath $exe -WorkingDirectory $platform -ArgumentList @('--scenario','neuron-lab','-c',('"' + $model + '"')) -PassThru -WindowStyle Hidden
    $deadline = [DateTime]::UtcNow.AddSeconds(35)
    do {
        Start-Sleep -Milliseconds 250
        $app.Refresh()
        if ($app.HasExited) { throw "Early exit $($app.ExitCode)" }
        $title = $app.MainWindowTitle
    } until ($title -like '*NeuroModeler*' -or [DateTime]::UtcNow -gt $deadline)
    if (-not $app.Responding -or $title -notlike '*NeuroModeler*') { throw 'No responsive lab window' }
    Start-Sleep -Milliseconds 1100
    $app.Refresh()
    if (-not $app.Responding) { throw 'Lab stopped responding' }
    $title = $app.MainWindowTitle
    if (-not $app.CloseMainWindow() -or -not $app.WaitForExit(20000)) { throw 'Close failed' }
    $result = [ordered]@{
        title = $title
        exitCode = $app.ExitCode
        gui = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
        console = (Get-FileHash -LiteralPath $console -Algorithm SHA256).Hash
    }
    $result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dir 'startup.json') -Encoding utf8
    $result
} finally {
    $env:NMSDK_LAB_HOME = $oldHome
    $env:NMSDK_LAB_ASSETS = $oldAssets
}
