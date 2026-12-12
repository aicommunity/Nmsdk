$ErrorActionPreference='Stop'
$process=Start-Process -FilePath 'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe' -ArgumentList @('-I','-S','-B','C:\Projects\nmsdk-axone-control\qualify-peer-activity715.py') -WorkingDirectory 'C:\Projects\nmsdk-axone-control' -WindowStyle Hidden -PassThru -RedirectStandardOutput 'C:\Projects\nmsdk-axone-control\AX715-QualifyPeerActivity.stdout.log' -RedirectStandardError 'C:\Projects\nmsdk-axone-control\AX715-QualifyPeerActivity.stderr.log'
$retainedHandle=$process.Handle
$process.WaitForExit()
$code=$process.ExitCode
if($null -eq $code){throw 'pipeline_wrapper_exit_unknown'}
exit $code