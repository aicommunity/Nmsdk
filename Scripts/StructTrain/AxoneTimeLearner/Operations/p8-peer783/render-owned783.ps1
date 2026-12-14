param([int]$WordId,[long]$Created,[long]$Frame,[string]$Folder)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
function Mark([string]$Text){[IO.File]::AppendAllText((Join-Path $Folder 'phase.log'),[datetime]::UtcNow.ToString('o')+' '+$Text+[Environment]::NewLine)}
Mark 'started'
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class OwnWindow {
 delegate bool Callback(IntPtr h,IntPtr l);
 [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr h,Callback cb,IntPtr l);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
 [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr h,StringBuilder name,int n);
 [DllImport("oleacc.dll")] static extern int AccessibleObjectFromWindow(IntPtr h,uint id,ref Guid iid,[MarshalAs(UnmanagedType.IDispatch)] out object value);
 public static bool IsOwn(IntPtr h,uint expected) {uint p;return GetWindowThreadProcessId(h,out p)!=0 && p==expected;}
 public static object Find(IntPtr frame,uint expected) {
  if(!IsOwn(frame,expected))throw new Exception("changed frame");
  IntPtr pane=IntPtr.Zero;
  EnumChildWindows(frame,delegate(IntPtr h,IntPtr l){
   var name=new StringBuilder(128);
   if(IsOwn(h,expected) && GetClassName(h,name,128)>0 && name.ToString()=="_WwG"){pane=h;return false;}
   return true;
  },IntPtr.Zero);
  if(pane==IntPtr.Zero || !IsOwn(pane,expected))return null;
  Guid iid=new Guid("00020400-0000-0000-C000-000000000046");
  object value;
  return AccessibleObjectFromWindow(pane,0xfffffff0,ref iid,out value)==0?value:null;
 }
}
'@
function Confirm-WordOwner {
 if((Get-Process -Id $WordId).StartTime.ToFileTimeUtc() -ne $Created -or ![OwnWindow]::IsOwn([IntPtr]$Frame,$WordId)){throw 'changed Word owner'}
}
Mark '$limit='
$limit=[datetime]::UtcNow.AddSeconds(40)
do {
 Confirm-WordOwner
 Mark '$window=[OwnWindow]::Find'
$window=[OwnWindow]::Find([IntPtr]$Frame,$WordId)
 if($null -ne $window){break}
 Start-Sleep -Milliseconds 250
}while([datetime]::UtcNow -lt $limit)
Mark 'if(!$window'
if(!$window -or [long]$window.Hwnd -ne $Frame){throw 'owned document window unavailable'}
Mark '$doc=$window.Document'
$doc=$window.Document
if($null -eq $doc){throw 'no document object'}
Mark ('matches path '+($doc.FullName -eq (Join-Path $Folder 'Sample.docx')))
Mark ('document count '+$doc.Application.Documents.Count)
if($doc.FullName -ne (Join-Path $Folder 'Sample.docx') -or $doc.Application.Documents.Count -ne 1){throw 'wrong document'}
Mark 'if($doc.OMaths'
if($doc.OMaths.Count -ne 1 -or $doc.Tables.Count -ne 1 -or $doc.Tables.Item(1).Rows.Count -ne 2){throw 'structure'}
Confirm-WordOwner
$pdf=Join-Path $Folder 'Sample.pdf'
if(Test-Path -LiteralPath $pdf){throw 'fresh PDF required'}
Mark '$doc.ExportAsFixedFormat'
$doc.ExportAsFixedFormat($pdf,17)
Confirm-WordOwner
Mark 'if(!$doc.Saved)'
if(!$doc.Saved){throw 'unexpected document changes'}
Write-Output 'verified owned document, one native equation, one two-row table'
Mark 'Add-Type -AssemblyName'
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
Mark '$book=Wait-Result'
$book=Wait-Result ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
if($book.PageCount -ne 1){throw 'page count'}
$page=$book.GetPage(0)
$stream=[Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
$options=[Windows.Data.Pdf.PdfPageRenderOptions,Windows.Data.Pdf,ContentType=WindowsRuntime]::new()
$options.DestinationWidth=1240
Mark '$action=$page.RenderToStreamAsync'
$action=$page.RenderToStreamAsync($stream,$options)
[System.WindowsRuntimeSystemExtensions]::AsTask($action).GetAwaiter().GetResult() | Out-Null
$stream.Seek(0)
$output=[IO.File]::Open((Join-Path $Folder 'Page1.png'),'CreateNew','Write')
try{[IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream).CopyTo($output)}finally{$output.Dispose();$page.Dispose();$stream.Dispose()}
Write-Output 'one page rendered'

