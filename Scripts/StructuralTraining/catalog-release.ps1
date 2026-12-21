# Windows smoke test of the deployed pair. Never open a user's project.
param([Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$platform = Join-Path $root 'Bin/Platform/Win'
$exe = Join-Path $platform 'NeuroModeler.exe'
$console = Join-Path $platform 'NeuroModelerConsole.exe'
if (Test-Path -LiteralPath $OutputPath) { throw 'Choose a new test directory' }
$dir = (New-Item -ItemType Directory -Path $OutputPath).FullName
Copy-Item -LiteralPath (Join-Path $root 'Bin/Configs/StructTrainAutoPreset/epoch-51-61') -Destination (Join-Path $dir 'input') -Recurse
$prior = $env:NMSDK_LAB_HOME
try {
    $env:NMSDK_LAB_HOME = Join-Path $dir 'neuron'
    $result = [ordered]@{
        gui = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
        console = (Get-FileHash -LiteralPath $console -Algorithm SHA256).Hash
    }
    foreach ($scenario in @('structural-training','neuron-lab')) {
        $app = Start-Process -FilePath $exe -WorkingDirectory $platform -ArgumentList @('--scenario',$scenario) -PassThru -WindowStyle Hidden
        $deadline = [DateTime]::UtcNow.AddSeconds(55)
        do {
            Start-Sleep -Milliseconds 400
            $app.Refresh()
            if ($app.HasExited) { throw "Early exit in $scenario ($($app.ExitCode))" }
            $title = $app.MainWindowTitle
        } until (($title -like '*NeuroModeler*' -and $app.Responding) -or [DateTime]::UtcNow -gt $deadline)
        Start-Sleep -Milliseconds 1500
        $app.Refresh()
        $title = $app.MainWindowTitle
        if (-not $app.Responding -or $title -notlike '*NeuroModeler*') { throw "No responsive window in $scenario" }
        if (-not $app.CloseMainWindow() -or -not $app.WaitForExit(20000) -or $app.ExitCode -ne 0) { throw "Failed to close $scenario" }
        $result[$scenario] = [ordered]@{title=$title; exitCode=$app.ExitCode}
    }
    Copy-Item -LiteralPath (Join-Path $dir 'input') -Destination (Join-Path $dir 'empty') -Recurse
    foreach ($name in @('Model_00.xml','Parameters_00.xml')) {
        $path = Join-Path $dir ('empty/' + $name)
        $xml = New-Object System.Xml.XmlDocument
        $xml.Load($path)
        $xml.SelectSingleNode('/*/Model/Components').RemoveAll()
        $links = $xml.SelectSingleNode('/*/Model/Links')
        if ($links) {
            $links.RemoveAll()
            $links.SetAttribute('Type','ULinksList')
            $links.SetAttribute('Size','0')
        }
        [System.IO.File]::WriteAllText($path, $xml.OuterXml, [System.Text.UTF8Encoding]::new($false))
    }
    foreach ($variant in @('input','empty')) {
        $config = Join-Path $dir ($variant + '/project.ini')
        $log = Join-Path $dir ($variant + '.log')
        $check = Start-Process -FilePath $console -ArgumentList @('--check-config',('"' + $config + '"')) -WorkingDirectory $dir -PassThru -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError (Join-Path $dir ($variant + '.err'))
        if (-not $check.WaitForExit(60000)) { throw "Timeout for $variant" }
        $expectedCode = if ($variant -eq 'empty') { 1 } else { 0 }
        $flag = if ($variant -eq 'empty') { 'Yes' } else { 'No' }
        $text = Get-Content -Raw -LiteralPath $log
        if ($check.ExitCode -ne $expectedCode -or $text -notmatch "Model empty: $flag" -or $text -notmatch 'Errors: 0') {
            throw "Unexpected console result for $variant. See $log"
        }
        $result[$variant] = [ordered]@{exitCode=$check.ExitCode; empty=$flag}
    }
    $result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $dir 'release.json') -Encoding utf8
    $result
} finally {
    $env:NMSDK_LAB_HOME = $prior
}
