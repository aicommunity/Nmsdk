$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$OutputEncoding=[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new()
$base='C:\Projects\TimeLearnerWorker';$source=$base+'\source-4b4f32262-a4';$build=$base+'\build-a4';$runtime=$base+'\runtime-a6';$out=$base+'\jobs\windows-bootstrap-a6';$vs='C:\Program Files\Microsoft Visual Studio\18\Community';$cmake=$vs+'\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe';$ninja=$vs+'\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe';$vcvars=$vs+'\VC\Auxiliary\Build\vcvars64.bat';$dependencyProfile=$source+'\Scripts\StructTrain\TimeLearner\workers\windows-vs2026'
if(Test-Path -LiteralPath $out){throw 'existing_attempt_must_not_restart'}
[IO.Directory]::CreateDirectory($out)|Out-Null
function Write-Record($name,$value) {[IO.File]::WriteAllText(($out+'\'+$name),($value | ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))}
function Read-NmsdkGit($r,[string[]]$a) {$v=@(& git.exe -C $r @a);if($LASTEXITCODE){throw ('git_failed:'+($a -join ' '))};return ,$v}
$owner=Get-Process -Id $PID;Write-Record 'owner.json' @{pid=$PID;start_utc=$owner.StartTime.ToUniversalTime().ToString('o');host=$env:COMPUTERNAME;user=[Security.Principal.WindowsIdentity]::GetCurrent().Name;kind='initial_windows_build_bootstrap';scientific_worker_admitted=$false;os_memory_quota_enforced=$false}
$passed=$false;$child=$null
try {
 $memory=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory*1024;$disk=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'").FreeSpace
 Write-Record 'resource-preflight.json' @{available_memory_bytes=$memory;disk_free_bytes=$disk;minimum_memory_bytes=3GB;minimum_disk_bytes=100GB;parallelism=1}
 if($memory -lt 3GB -or $disk -lt 100GB){throw 'insufficient_bootstrap_resources'}
 if(-not(Test-Path -LiteralPath $build)){throw 'prior_build_cache_missing'};if(Test-Path -LiteralPath $runtime){throw 'runtime_output_exists'};if(-not(Test-Path -LiteralPath ($base+'\jobs\windows-bootstrap-a5\closed-before-cache-reuse.json'))){throw 'prior_closure_snapshot_missing'}
 $closure=[ordered]@{};$original=[ordered]@{}
 foreach($n in @('','Rdk','Bin','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib')) {
  $p=if($n){$source+'/'+$n}else{$source};$status=Read-NmsdkGit $p @('status','--porcelain','--untracked-files=no');if($status.Count){throw ('dirty_source:'+$n)};$head=(Read-NmsdkGit $p @('rev-parse','HEAD'))[0]
  if($n){$record=(Read-NmsdkGit $source @('ls-tree','HEAD','--',$n))[0];if(-not $record.Contains($head)){throw ('gitlink_mismatch:'+$n)}}
  $closure[$n]=@{head=$head;clean=$true;directory=$p}
  $userPath='C:/Projects/Nmsdk'+$(if($n){'/'+$n}else{''});$original[$n]=@{head=(Read-NmsdkGit $userPath @('rev-parse','HEAD'))[0];status=@(Read-NmsdkGit $userPath @('status','--porcelain'))}
 }
 Write-Record 'source-closure.json' $closure;Write-Record 'user-copy-before.json' $original
 if($closure[''].head -ne 'a1d722259a6fe89a91a289080aa546168be5966a'){throw 'source_revision_mismatch'}
 if((Read-NmsdkGit C:/vcpkg @('rev-parse','HEAD'))[0] -ne '1577f17ee57f42a0ef6d75bbb82cb37d0b76d7e8'){throw 'vcpkg_registry_mismatch'}
 $configureArguments=@('-S',$source,'-B',$build,'-G','Ninja',('-DCMAKE_MAKE_PROGRAM='+$ninja),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_TOOLCHAIN_FILE=C:/vcpkg/scripts/buildsystems/vcpkg.cmake',('-DVCPKG_MANIFEST_DIR='+$dependencyProfile),('-DVCPKG_OVERLAY_TRIPLETS='+$dependencyProfile+'/triplets'),'-DVCPKG_TARGET_TRIPLET=x64-windows-tl',('-DVCPKG_INSTALLED_DIR='+$build+'/vcpkg_installed'),('-DVCPKG_INSTALL_OPTIONS=--x-buildtrees-root='+$base+'/bt-a4;--x-packages-root='+$base+'/pkg-a4'),'-DQT_MAJOR=5','-DRDK_USE_LLM=OFF','-DRDK_USE_OPENCV=OFF','-DRDK_USE_PYTHON=OFF','-DRDK_USE_ODESOLVER=OFF','-DBUILD_TESTING=ON','-DRDK_BUILD_LEGACY_ENGINE_UNIT_TESTS=OFF','-DNMSDK_BUILD_PARALLEL_JOBS=1',('-DNMSDK_DEPLOY_ROOT='+$runtime),('-DNMSDK_RESOURCE_ROOT='+$source+'/Bin'))
 $buildArgs=@('--build',$build,'--target','NeuroModelerConsole','Test_PulseLib_ProbeAlgorithms','Test_PulseLib_StorageComponents','--parallel','1')
 Write-Record 'commands.json' @{configure=@($cmake)+$configureArguments;build=@($cmake)+$buildArgs;vs_root=$vs;vcpkg_registry='1577f17ee57f42a0ef6d75bbb82cb37d0b76d7e8';parallelism=1;scope='build only; no scientific execution or worker admission'}
 function Quote-Cmd([string]$v){if($v -match '["&|<>^%!\r\n]'){throw 'unsafe_command_argument'};return '"'+$v+'"'}
 $configure=((@($cmake)+$configureArguments)|ForEach-Object{Quote-Cmd $_}) -join ' ';$compile=((@($cmake)+$buildArgs)|ForEach-Object{Quote-Cmd $_}) -join ' '
 $batch=@('@echo off','setlocal',('call "'+$vcvars+'" > "'+$out+'\vcvars.log" 2>&1'),'if errorlevel 1 exit /b 11','set VCPKG_ROOT=C:\vcpkg','set VCPKG_MAX_CONCURRENCY=1','set CMAKE_BUILD_PARALLEL_LEVEL=1',('set VCPKG_DOWNLOADS='+$base+'\downloads'),$configure,'set TL_CONFIGURE_EXIT=%ERRORLEVEL%',('echo(%TL_CONFIGURE_EXIT% >"'+$out+'\configure-exit-code.txt"'),'if not "%TL_CONFIGURE_EXIT%"=="0" exit /b 12',('echo configured>"'+$out+'\configure-completed.txt"'),$compile,'set TL_BUILD_EXIT=%ERRORLEVEL%',('echo(%TL_BUILD_EXIT% >"'+$out+'\build-exit-code.txt"'),'if not "%TL_BUILD_EXIT%"=="0" exit /b 13',('echo built>"'+$out+'\build-completed.txt"'),'exit /b 0')
 $batchPath=$out+'\build.cmd';[IO.File]::WriteAllText($batchPath,($batch -join "`r`n")+"`r`n",[Text.ASCIIEncoding]::new())
 $child=Start-Process -FilePath $env:ComSpec -ArgumentList @('/d','/c',$batchPath) -WorkingDirectory $base -WindowStyle Hidden -PassThru -RedirectStandardOutput ($out+'\stdout.log') -RedirectStandardError ($out+'\stderr.log')
 $cachedHandle=$child.Handle;Write-Record 'owned-child.json' @{pid=$child.Id;start_utc=$child.StartTime.ToUniversalTime().ToString('o');executable=$env:ComSpec;batch=$batchPath}
 'STARTED build bootstrap PID='+$child.Id
 while(-not $child.WaitForExit(1000)) {Write-Record 'heartbeat.json' @{time_utc=[DateTime]::UtcNow.ToString('o');owner_pid=$PID;child_pid=$child.Id;configured=(Test-Path -LiteralPath ($out+'\configure-completed.txt'))}}
 $child.WaitForExit();$rawExitCode=$child.ExitCode;$code=$rawExitCode;$phaseCodes=@{};foreach($phase in @('configure','build')){$path=$out+'\'+$phase+'-exit-code.txt';if(Test-Path -LiteralPath $path){$text=[IO.File]::ReadAllText($path).Trim();if($text -notmatch '^\d+$'){throw 'invalid_phase_exit_code_artifact'};$phaseCodes[$phase]=[int]$text}};Write-Record 'process-result.json' @{exit_code=$code;raw_process_exit_code=$rawExitCode;exit_code_source='cached native process handle';phase_exit_codes=$phaseCodes;closed=$child.HasExited;configuration_completed=(Test-Path -LiteralPath ($out+'\configure-completed.txt'));build_completed=(Test-Path -LiteralPath ($out+'\build-completed.txt'))}
 if($null -eq $code -or $code -ne 0 -or $phaseCodes['configure'] -ne 0 -or $phaseCodes['build'] -ne 0 -or -not(Test-Path -LiteralPath ($out+'\build-completed.txt'))){throw ('bootstrap_build_failed:'+ $code)}
 $binaries=@();foreach($name in @('NeuroModelerConsole.exe','Test_PulseLib_ProbeAlgorithms.exe','Test_PulseLib_StorageComponents.exe')) {$p=$runtime+'\'+$name;if(-not(Test-Path -LiteralPath $p)){throw ('missing_target:'+ $name)};$binaries+=@{path=$p;bytes=(Get-Item -LiteralPath $p).Length;sha256=(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant()}}
 Write-Record 'built-targets.json' $binaries;$passed=$true
} catch {Write-Record 'exception.json' @{message=$_.Exception.Message;stack=$_.ScriptStackTrace};Write-Output $_.Exception.Message} finally {
 Write-Record 'terminal.json' @{build_passed=$passed;configured=(Test-Path -LiteralPath ($out+'\configure-completed.txt'));scientific_worker_admitted=$false;scientific_experiments_executed=$false;scientific_verdict=$null;whole_plan_complete=$false}
 Write-Output ('CLOSED build_passed='+$passed)
}
