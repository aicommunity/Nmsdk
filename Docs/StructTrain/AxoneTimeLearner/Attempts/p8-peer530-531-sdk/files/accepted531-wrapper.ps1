$ErrorActionPreference='Stop'
$process=Start-Process -FilePath 'C:\Projects\nmsdk-axone-tools\python313-3.13.17\python.exe' -ArgumentList @('-I','-S','-B','C:\Projects\nmsdk-axone-control\prepare-peer-retained-sdk531.py') -WorkingDirectory 'C:\Projects\nmsdk-axone-control' -WindowStyle Hidden -PassThru -RedirectStandardOutput 'C:\Projects\nmsdk-axone-control\AX531-P8-Peer-Retained-SDK-n14-01.stdout.log' -RedirectStandardError 'C:\Projects\nmsdk-axone-control\AX531-P8-Peer-Retained-SDK-n14-01.stderr.log'
$retainedHandle=$process.Handle
$process.WaitForExit()
$code=$process.ExitCode
if($null -eq $code){throw 'pipeline_wrapper_exit_unknown'}
exit $code