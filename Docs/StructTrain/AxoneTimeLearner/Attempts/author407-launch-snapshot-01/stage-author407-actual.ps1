$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
$c='C:\Projects\nmsdk-axone-control';$u=Join-Path $c 'author407-actual-upload-01';$d=Join-Path $c 'bound-p7-author407-source-01'
$p=Join-Path $u 'source.json'
if((Get-Item -LiteralPath $p).Length -ne 4213 -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne '7290cd5a8666df1f7aa3cb3334d0b7581885bfb1832214283037027f97dc0cae'){throw 'descriptor bytes'}
$v=[IO.File]::ReadAllText($p)|ConvertFrom-Json
foreach($row in @($v.files)+@($v.packs)){if([IO.Path]::GetFileName($row.name) -ne $row.name){throw 'scope'};$p=Join-Path $u $row.name;if((Get-Item -LiteralPath $p).Length -ne $row.bytes -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne $row.sha256){throw 'transport bytes'}}
$p=Join-Path $u 'protocol.json';if((Get-Item -LiteralPath $p).Length -ne $v.policy_record.bytes -or (Get-FileHash -LiteralPath $p).Hash.ToLowerInvariant() -ne $v.policy_record.sha256){throw 'policy bytes'}
$env:GIT_NO_LAZY_FETCH='1';$env:GIT_OPTIONAL_LOCKS='0'
$git='C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
$cache='C:\Projects\nmsdk-axone-timelearner'
foreach($pack in $v.packs){
 if($pack.repository_path -notin @('','Bin')){throw 'pack repository'}
 $repo=if($pack.repository_path){Join-Path $cache $pack.repository_path}else{$cache}
 $psi=New-Object Diagnostics.ProcessStartInfo
 $psi.FileName=$git;$psi.Arguments='-C "'+$repo+'" index-pack --stdin'
 $psi.UseShellExecute=$false;$psi.CreateNoWindow=$true
 $psi.RedirectStandardInput=$true;$psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
 $proc=[Diagnostics.Process]::Start($psi);$retainedHandle=$proc.Handle
 $stdout=$proc.StandardOutput.ReadToEndAsync();$stderr=$proc.StandardError.ReadToEndAsync()
 $file=[IO.File]::OpenRead((Join-Path $u $pack.name))
 try{$file.CopyTo($proc.StandardInput.BaseStream)}finally{$file.Dispose();$proc.StandardInput.Close()}
 $proc.WaitForExit();if($proc.ExitCode -ne 0){throw $stderr.Result}
}
$cpp=@('Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp')
foreach($name in @('AxoneRobustnessWindow.inc','AxoneRobustnessWindowPlan.h','AxoneRetainedP7ParentPlan.h','AxoneAccountedParentReference.h','AxoneAccountedParentCatalogPlan.h','AxoneRetainedPostCalImportPlan.h','AxoneRetainedPostCalP7ParentPlan.h','AxoneStudyArtifacts.h')){$cpp+='Tests/Integration/Support/'+$name}
$rootScopes=@('Scripts/StructTrain/AxoneTimeLearner','Scripts/StructTrain/TimeLearner')+$cpp
& $git --no-optional-locks -C $cache diff --exit-code 62958d6cf95685d2c7fe38d64f24dfd1fa516fb0 $v.root_commit -- @rootScopes
if($LASTEXITCODE){throw 'actual root differs from qualified source graph'}
& $git --no-optional-locks -C (Join-Path $cache 'Bin') diff --exit-code 2f09cf6903fb52332e266d990309c97661f5a661 $v.bin_commit -- Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6 Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7
if($LASTEXITCODE){throw 'actual Bin differs from qualified input graph'}
$audit=[ordered]@{kind='axone_author407_full_source_scope_admission';schema_version=1;actual_root=$v.root_commit;actual_bin=$v.bin_commit;qualified_root='62958d6cf95685d2c7fe38d64f24dfd1fa516fb0';qualified_bin='2f09cf6903fb52332e266d990309c97661f5a661';root_scopes=$rootScopes;bin_scopes=@('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6','Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7');all_scopes_equal=$true;models_executed=$false;compiler_executed=$false;utc=[DateTime]::UtcNow.ToString('o')}

if(Test-Path -LiteralPath $d){throw 'fresh source'}
New-Item -ItemType Directory -Path $d|Out-Null
foreach($file in @(Get-ChildItem -LiteralPath $u -File)){[IO.File]::Copy($file.FullName,(Join-Path $d $file.Name),$false)}
[IO.File]::WriteAllText((Join-Path $d 'source-scope-admission.json'),(($audit|ConvertTo-Json -Depth 4)+[char]10),[Text.UTF8Encoding]::new($false))
$entry=Join-Path $c 'author-bound-p7407.py';if(Test-Path -LiteralPath $entry){throw 'fresh entry'};[IO.File]::Copy((Join-Path $d 'author-bound-p7407.py'),$entry,$false)
$python='C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe'
$ast='import ast,sys;ast.parse(open(sys.argv[1],mode=chr(114)+chr(98)).read());print(True)'
foreach($name in @('author-bound-p7407.py','p7_authoring_pipeline.py','native_test_extension.py')){& $python -I -S -B -c $ast (Join-Path $d $name);if($LASTEXITCODE){throw 'new AST'}}
& (Join-Path $d 'Register-AxoneOwnedPipeline.ps1') -SourceDirectory $d -Entry 'author-bound-p7407.py' -TaskName 'AX407-Author-Full-P7-After-Closed375-n15-01' -ValidateOnly
if($LASTEXITCODE){throw 'wrapper'}
& (Join-Path $d 'Register-AxoneOwnedPipeline.ps1') -SourceDirectory $d -Entry 'author-bound-p7407.py' -TaskName 'AX407-Author-Full-P7-After-Closed375-n15-01'
