$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$b='C:/Projects/TimeLearnerWorker'
$s=$b+'/source-timing-neighbourhood-win-a1'
$c=$b+'/controls/timing-neighbourhood-win-a1'
$root='ddb2dcadd33ddd683cf73662f306c2bc6383e325'
$spec=Get-Content -LiteralPath ($c+'/build-specification.json') -Raw | ConvertFrom-Json
if($spec.source_commit -ne $root -or $spec.expected_source_files -ne 4635){throw 'prepared source specification differs'}
if(Test-Path -LiteralPath $spec.output_root){throw 'build output already exists'}
Import-Module ($s+'/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/GitPreparation.psm1') -Force -DisableNameChecking
$prior=(Invoke-CheckedGit @('-C',$c,'rev-parse','HEAD')) -join ''
$proof=Test-PreparedSdk -SourceRoot $s -RootCommit $root -NamespaceBlob $spec.namespace_git_blob -ExpectedFiles 4635 -ExpectedRepositories 8
$specBlob=(Invoke-CheckedGit @('-C',$c,'rev-parse','HEAD:build-specification.json')) -join ''
$utf8=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText($c+'/verified-sdk.json',($proof|ConvertTo-Json -Depth 9)+"`n",$utf8)
Copy-Item -LiteralPath $PSCommandPath -Destination ($c+'/preparation-resume.ps1')
$resume=@{prior_controls_commit=$prior;initial_preparation_failure='unsigned-module process policy; before any build';verification_policy='Bypass for this process only and exact verified Git module';machine_settings_changed=$false;source_changed=$false}
[IO.File]::WriteAllText($c+'/preparation-resume.json',($resume|ConvertTo-Json -Depth 5)+"`n",$utf8)
$null=Invoke-CheckedGit @('-C',$c,'add','verified-sdk.json','preparation-resume.json','preparation-resume.ps1')
$null=Invoke-CheckedGit @('-C',$c,'commit','-qm','Verify complete source namespace with a process-scoped script policy')
$head=(Invoke-CheckedGit @('-C',$c,'rev-parse','HEAD')) -join ''
$result=@{prepared=$true;started=$false;source=$s;root=$root;pulse='eb5c07b0bd56897e4b67d2e644d066ee6340fe11';namespace_files=4635;namespace_blob=$spec.namespace_git_blob;specification_blob=$specBlob;controls_commit=$head;controls=$c;launch_script=($s+'/Scripts/StructTrain/TimeLearner/workers/windows-vs2026/launch-sdk-build.ps1');attempt='windows-timing-neighbourhood-sdk-build-a1';expected_cpp_tests=217;verification=$proof;build_specification=$spec;scientific_worker_admitted=$false;preparation_resume=$resume}
[IO.File]::WriteAllText($b+'/git-transfers/timing-neighbourhood-win-a1/preparation.json',($result|ConvertTo-Json -Depth 12)+"`n",$utf8)
$result | ConvertTo-Json -Depth 12 -Compress
