$ErrorActionPreference='Stop'
$process=Start-Process -FilePath 'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe' -ArgumentList @('-I','-S','-B','C:\Projects\nmsdk-axone-control\author-bound-p7407.py') -WorkingDirectory 'C:\Projects\nmsdk-axone-control' -WindowStyle Hidden -PassThru -RedirectStandardOutput 'C:\Projects\nmsdk-axone-control\AX407-Author-Full-P7-After-Closed375-n15-01.stdout.log' -RedirectStandardError 'C:\Projects\nmsdk-axone-control\AX407-Author-Full-P7-After-Closed375-n15-01.stderr.log'
$retainedHandle=$process.Handle
$process.WaitForExit()
$code=$process.ExitCode
if($null -eq $code){throw 'pipeline_wrapper_exit_unknown'}
exit $code