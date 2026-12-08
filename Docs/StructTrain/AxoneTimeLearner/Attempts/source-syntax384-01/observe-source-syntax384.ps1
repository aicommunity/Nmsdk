$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$base='C:\Projects\nmsdk-axone-control\source-syntax384-01'
$expected='[{"workspace_path":"Scripts/StructTrain/AxoneTimeLearner/Operations/arbor-native-383/admit-arbor-runtime380.py","name":"admit-arbor-runtime380.py","bytes":16755,"sha256":"ea1ff15136277a16c044546eab09b91c48fdd31db3a0d064f6ba7dda28f1a6da","git_blob":"5a82087071f69d7a0bc8ce8a03ee7a87864fdf55"},{"workspace_path":"Scripts/StructTrain/AxoneTimeLearner/Operations/arbor-native-384/run-arbor-native384.py","name":"run-arbor-native384.py","bytes":23338,"sha256":"2ccee56a5fda99e4e27474c335fa2eef55ddc357f6a3e8590a0e712bd7891a77","git_blob":"bd8d15ffeff857de7b33798d9cd60e78c0d4eed9"}]'|ConvertFrom-Json
foreach($row in $expected){$p=Join-Path $base $row.name;if((Get-Item -LiteralPath $p).Length -ne $row.bytes -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256){throw 'source transport mismatch'}}
if(Test-Path -LiteralPath (Join-Path $base 'verification.json')){throw 'closed syntax result exists'}
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$code='import ast,sys;[ast.parse(open(p,mode=chr(114)+chr(98)).read(),filename=p) for p in sys.argv[1:]];print(len(sys.argv)-1)'
$arguments=@('-B','-c',('"'+$code+'"'))+@($expected|ForEach-Object {Join-Path $base $_.name})
$watch=[Diagnostics.Stopwatch]::StartNew()
$child=Start-Process -FilePath $python -ArgumentList $arguments -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $base 'stdout.log') -RedirectStandardError (Join-Path $base 'stderr.log')
$handle=$child.Handle;$pidObserved=$child.Id;$ft=$child.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
$child.WaitForExit();$exit=$child.ExitCode;$watch.Stop()
foreach($row in $expected){$p=Join-Path $base $row.name;if((Get-Item -LiteralPath $p).Length -ne $row.bytes -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() -ne $row.sha256){throw 'source changed during AST'}}
$stdout=[IO.File]::ReadAllText((Join-Path $base 'stdout.log'))
$records=@(foreach($name in @('stdout.log','stderr.log')){$p=Join-Path $base $name;[pscustomobject]@{name=$name;bytes=(Get-Item -LiteralPath $p).Length;sha256=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}})
$v=[ordered]@{kind='axone_short_server_source_ast_observation';schema_version=1;utc=[DateTime]::UtcNow.ToString('o');computer=$env:COMPUTERNAME;source_root_commit='115d4e713849222c0e22afe990290f1feb2681ed';sources=@($expected);process=[ordered]@{pid=$pidObserved;creation_filetime=$ft;exit_code=$exit;root_process_exited=$child.HasExited;retained_handle=$true;whole_job_ownership_claimed=$false;wall_seconds=$watch.Elapsed.TotalSeconds};python=[ordered]@{path=$python;bytes=(Get-Item -LiteralPath $python).Length;sha256=(Get-FileHash -LiteralPath $python -Algorithm SHA256).Hash.ToLowerInvariant()};command=$code;parsed_files=2;complete=($exit -eq 0 -and $stdout.Trim() -eq '2');logs=$records;target_modules_imported=$false;models_executed=$false;compiler_executed=$false;source_tests_executed=$false;main_dispatch_qualified=$false;full_P8_accepted=$false}
$raw=($v|ConvertTo-Json -Depth 6)+[char]10
[IO.File]::WriteAllText((Join-Path $base 'verification.json'),$raw,[Text.UTF8Encoding]::new($false))
[pscustomobject]@{complete=$v.complete;rootProcess=$v.process;verificationBytes=(Get-Item -LiteralPath (Join-Path $base 'verification.json')).Length;verificationSha256=(Get-FileHash -LiteralPath (Join-Path $base 'verification.json') -Algorithm SHA256).Hash.ToLowerInvariant()}|ConvertTo-Json -Depth 3 -Compress
if(-not $v.complete){exit 1}