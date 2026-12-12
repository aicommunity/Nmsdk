param([Parameter(Mandatory=$true)][string]$Document,[Parameter(Mandatory=$true)][string]$OutputDirectory)
$ErrorActionPreference='Stop'
$priorWordIds=@(Get-Process WINWORD -ErrorAction SilentlyContinue | ForEach-Object {$_.Id})
$wordApp=$null;$ownedWord=$false;$openedReport=$null
try {
 $wordApp=New-Object -ComObject Word.Application
 $newWordProcesses=@(Get-Process WINWORD -ErrorAction SilentlyContinue | Where-Object {$_.Id -notin $priorWordIds})
 if ($newWordProcesses.Count -ne 1) {throw 'Cannot prove a unique new owned Word process; existing sessions will not be changed'}
 $ownedWord=$true
 $wordApp.Visible=$false;$wordApp.DisplayAlerts=0
 $reportPath=(Resolve-Path -LiteralPath $Document).Path
 if (Test-Path -LiteralPath $OutputDirectory) {throw 'Fresh render directory required'}
 $null=New-Item -ItemType Directory -Path $OutputDirectory
 $openedReport=$wordApp.Documents.Open($reportPath,$false,$false,$false)
 $null=$openedReport.Fields.Update()
 foreach ($reportSection in $openedReport.Sections) {foreach ($reportFooter in $reportSection.Footers) {$null=$reportFooter.Range.Fields.Update()}}
 $openedReport.Repaginate();$openedReport.Save()
 $renderPages=$openedReport.ComputeStatistics(2)
 $pdfPath=Join-Path $OutputDirectory 'report.pdf';$openedReport.ExportAsFixedFormat($pdfPath,17)
 $openedReport.Close(0);$null=[Runtime.InteropServices.Marshal]::FinalReleaseComObject($openedReport);$openedReport=$null
 $receipt=[pscustomobject]@{kind='dendr_timelearner2_owned_Word_render';source=$reportPath;source_sha256=(Get-FileHash -LiteralPath $reportPath).Hash;pdf=$pdfPath;pdf_sha256=(Get-FileHash -LiteralPath $pdfPath).Hash;pages=$renderPages;Word_version=$wordApp.Version;owned_process_id=$newWordProcesses[0].Id;preexisting_Word_processes=$priorWordIds;fields_updated=$true;every_page_visually_reviewed=$false;final_report=$false}
 $receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $OutputDirectory 'render.json') -Encoding utf8
 $receipt | ConvertTo-Json -Depth 6
} finally {
 if ($openedReport) {$openedReport.Close(0);$null=[Runtime.InteropServices.Marshal]::FinalReleaseComObject($openedReport)}
 if ($wordApp -and $ownedWord) {$wordApp.Quit(0);$null=[Runtime.InteropServices.Marshal]::FinalReleaseComObject($wordApp)}
}
