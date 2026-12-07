$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$s='C:\Projects\nmsdk-axone-control\readiness21-node349-source-01';$out='C:\Projects\nmsdk-axone-control\readiness21-node349-transport351-01'
if(Test-Path -LiteralPath $out){throw 'fresh_transport_check'}
$rows=[IO.File]::ReadAllText($s+'\transport-files.json')|ConvertFrom-Json
foreach($r in $rows){$p=Join-Path $s $r.name;$f=Get-Item -LiteralPath $p;if($f.PSIsContainer -or $f.Length -gt 1MB -or $f.Length -ne $r.bytes -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne $r.sha256){throw 'transport_bytes'}}
$scope=[IO.File]::ReadAllText($s+'\metadata-scope.json')|ConvertFrom-Json
$git='C:\Program Files\Git\cmd\git.exe';$bare=$out+'\objects.git'
$null=New-Item -ItemType Directory -Path $out
& $git init --bare --object-format=sha1 --initial-branch=axone_metadata $bare|Out-Null
if($LASTEXITCODE){throw 'init'}
$info=New-Object Diagnostics.ProcessStartInfo;$info.FileName=$git;$info.Arguments='-C '+$bare+' index-pack --stdin';$info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardInput=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
$p=[Diagnostics.Process]::Start($info);$a=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
$b=[IO.File]::ReadAllBytes($s+'\readiness21-node349-metadata.pack');$p.StandardInput.BaseStream.Write($b,0,$b.Length);$p.StandardInput.Close();$p.WaitForExit()
if($p.ExitCode){throw $e.Result}
foreach($v in @([pscustomobject]@{commit=$scope.root_commit;files=$scope.root_files},[pscustomobject]@{commit=$scope.bin_commit;files=$scope.bin_files})){foreach($r in $v.files){$oid=& $git -C $bare rev-parse ($v.commit+':'+$r.path);if($LASTEXITCODE -or $oid -ne $r.blob){throw 'blob_path'};& $git -C $bare cat-file -e $oid;if($LASTEXITCODE){throw 'blob_absent'}}}
$objects=@(& $git -C $bare cat-file --batch-all-objects '--batch-check=%(objectname)')
if($LASTEXITCODE -or $objects.Count -ne 20){throw 'scope_count'}
$p=Get-Process -Id 19784 -ErrorAction Stop
$o=[ordered]@{kind='axone_node349_transport351_verification';utc=[DateTime]::UtcNow.ToString('o');complete=$true;transport_files_verified=@($rows).Count;git_objects=$objects.Count;root_commit=$scope.root_commit;bin_commit=$scope.bin_commit;source_json_published=(Test-Path -LiteralPath ($s+'\source.json'));sdk686_created=(Test-Path -LiteralPath 'C:\Projects\nmsdk-axone-sdks\686dbaf1');staging_owner_created=(Test-Path -LiteralPath 'C:\Projects\nmsdk-axone-control\readiness21-node349-owner-01');g14_parent_live=$true;g14_parent_identity=($p.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -eq '134411470975954634');g14_cpu=$p.CPU;models_executed_by_verifier=$false}
[IO.File]::WriteAllText($out+'\verification.json',($o|ConvertTo-Json -Depth 4)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
$o|ConvertTo-Json -Compress
