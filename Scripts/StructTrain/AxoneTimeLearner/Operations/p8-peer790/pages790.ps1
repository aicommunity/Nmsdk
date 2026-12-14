param([string]$Folder)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$pdf=Join-Path $Folder 'Report.pdf'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
function Wait-Result($Operation,[type]$ResultType){
 $method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq ('IAsyncOperation'+[char]96+'1')} | Select-Object -First 1
 $task=$method.MakeGenericMethod($ResultType).Invoke($null,@($Operation))
 $task.GetAwaiter().GetResult()
}
$file=Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($pdf)) ([Windows.Storage.StorageFile])
$book=Wait-Result ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
if($book.PageCount -lt 10 -or $book.PageCount -gt 20){throw 'page count'}
for($i=0;$i -lt $book.PageCount;$i++){
$page=$book.GetPage($i)
$stream=[Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
$options=[Windows.Data.Pdf.PdfPageRenderOptions,Windows.Data.Pdf,ContentType=WindowsRuntime]::new()
$options.DestinationWidth=1240
$action=$page.RenderToStreamAsync($stream,$options)
$method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and !$_.IsGenericMethod -and $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'} | Select-Object -First 1
$method.Invoke($null,@($action)).GetAwaiter().GetResult() | Out-Null
$stream.Seek(0)
$output=[IO.File]::Open((Join-Path $Folder ('Page{0:D2}.png' -f ($i+1))),'CreateNew','Write')
try{$read=[IO.WindowsRuntimeStreamExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsStreamForRead' -and $_.GetParameters().Length -eq 1} | Select-Object -First 1
$read.Invoke($null,@($stream)).CopyTo($output)}finally{$output.Dispose();$page.Dispose();$stream.Dispose()}
}
Write-Output $book.PageCount

