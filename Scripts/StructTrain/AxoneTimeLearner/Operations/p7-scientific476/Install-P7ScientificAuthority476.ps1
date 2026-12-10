$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$s='C:\Projects\nmsdk-axone-control\p7-scientific-authority476-publication-01'
$cache='C:\Projects\nmsdk-axone-timelearner'
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$p=Join-Path $s 'source.json';if((Get-Item -LiteralPath $p).Length -gt 1MB){throw 'bound'}
$v=[IO.File]::ReadAllText($p)|ConvertFrom-Json
foreach($r in $v.files){$p=Join-Path $s $r.name;if((Get-Item -LiteralPath $p).Length -ne $r.bytes -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne $r.sha256){throw 'source bytes'}}
foreach($r in $v.packs){
$p=Join-Path $s $r.name;if((Get-Item -LiteralPath $p).Length -ne $r.bytes -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne $r.sha256){throw 'pack bytes'}
$repo=(Join-Path $cache $r.repository_path).TrimEnd([char]92)
$i=[Diagnostics.ProcessStartInfo]::new();$i.FileName=$git;$i.Arguments='-C "'+$repo+'" index-pack --stdin'
$i.UseShellExecute=$false;$i.CreateNoWindow=$true;$i.RedirectStandardInput=$true;$i.RedirectStandardOutput=$true;$i.RedirectStandardError=$true
$q=[Diagnostics.Process]::Start($i);$o=$q.StandardOutput.ReadToEndAsync();$e=$q.StandardError.ReadToEndAsync()
$f=[IO.File]::OpenRead($p);$copyError=$null
try{$f.CopyTo($q.StandardInput.BaseStream)}catch{$copyError=$_.Exception.Message}finally{$f.Dispose()}
$q.StandardInput.Close();$q.WaitForExit();if($q.ExitCode -or $copyError){throw ('import '+$e.Result+' copy='+$copyError)}
}
@{files=@($v.files).Count;packets_imported=@($v.packs).Count}|ConvertTo-Json -Compress
$c='C:\Projects\nmsdk-axone-control';$publication=Join-Path $c 'p7-scientific-authority476-publication-01';$source=Join-Path $c 'p7-scientific-publication476-source-01'
$authority=Join-Path $c 'p7-scientific-runtime-authority-v2.json';$reference=Join-Path $c 'p7-scientific-runtime-authority-v2.publication.json'
if((Test-Path -LiteralPath $authority) -or (Test-Path -LiteralPath $reference)){throw 'fresh complete authority installation'}
$p=Join-Path $publication 'runtime-authority-v2.json';if((Get-Item -LiteralPath $p).Length -ne 3063 -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -cne 'b63cc6717321baf57f9dc0c75f4dff7e0443e45014e39afccf837e627b12c96b'){throw 'exact authority bytes'}
[IO.File]::Copy($p,$authority,$false);[IO.File]::Copy((Join-Path $publication 'publication-reference.json'),$reference,$false)
$registration=Join-Path $c 'p7-scientific476-matrix-registration-01'
if(Test-Path -LiteralPath $registration){throw 'fresh matrix registration source'}
[IO.Directory]::CreateDirectory($registration)|Out-Null
if((Get-Item -LiteralPath (Join-Path $source 'source.json')).Length -gt 1MB){throw 'source bound'}
$v=[IO.File]::ReadAllText((Join-Path $source 'source.json'))|ConvertFrom-Json
foreach($r in $v.files){$p=Join-Path $source $r.name;if((Get-Item -LiteralPath $p).Length -ne $r.bytes -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -cne $r.sha256){throw 'actual474 source'};[IO.File]::Copy($p,(Join-Path $registration $r.name),$false)}
$row=@($v.files|Where-Object name -CEQ 'run-p7-scientific476.py');if($row.Count -ne 1){throw 'one actual run entry'}
$entry=@{path=(Join-Path $c 'run-p7-scientific476.py');bytes=$row[0].bytes;sha256=$row[0].sha256}
$r=@{kind='axone_P7_scientific476_matrix_registration_source';schema_version=1;root_commit=$v.root_commit;bin_commit=$v.bin_commit;files=$v.files;entry_record=$entry;canonical_source_directory=$source;published_authority=@{path=$authority;bytes=3063;sha256='b63cc6717321baf57f9dc0c75f4dff7e0443e45014e39afccf837e627b12c96b'}}
[IO.File]::WriteAllText((Join-Path $registration 'source.json'),(($r|ConvertTo-Json -Depth 6)+[char]10),[Text.UTF8Encoding]::new($false))
& (Join-Path $source 'Register-AxoneOwnedPipeline.ps1') -SourceDirectory $registration -Entry 'run-p7-scientific476.py' -TaskName 'AX476-P7-Full-Scientific-MatrixV2-n15-01' -ValidateOnly
if($LASTEXITCODE){throw '474 actual matrix registrar validation'}
@{authority_installed=$true;matrix_registered=$false}|ConvertTo-Json -Compress
