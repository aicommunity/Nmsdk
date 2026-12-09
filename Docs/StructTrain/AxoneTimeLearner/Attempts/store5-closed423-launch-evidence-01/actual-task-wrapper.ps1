$ErrorActionPreference='Stop'
$process=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','C:\Projects\nmsdk-axone-control\read-store5-closed423.py') -WorkingDirectory 'C:\Projects\nmsdk-axone-control' -WindowStyle Hidden -PassThru -RedirectStandardOutput 'C:\Projects\nmsdk-axone-control\AX423-Read-Original-Closed-Store5-n15-01.stdout.log' -RedirectStandardError 'C:\Projects\nmsdk-axone-control\AX423-Read-Original-Closed-Store5-n15-01.stderr.log'
$retainedHandle=$process.Handle
$process.WaitForExit()
$code=$process.ExitCode
if($null -eq $code){throw 'pipeline_wrapper_exit_unknown'}
exit $code