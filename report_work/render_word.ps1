$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskFile = Join-Path $taskRoot 'DeCuong_V4_BanThamKhao_ChinhSua.docx'
$taskPdf = Join-Path $PSScriptRoot 'reference.pdf'
$taskWord = $null
$taskDoc = $null
try {
    $taskWord = New-Object -ComObject Word.Application
    $taskWord.Visible = $false
    $taskWord.DisplayAlerts = 0
    $taskWord.Options.UpdateLinksAtOpen = $false
    $taskDoc = $taskWord.Documents.Open($taskFile, $false, $false, $false)
    foreach ($taskToc in $taskDoc.TablesOfContents) { $taskToc.Update() }
    foreach ($taskFigureList in $taskDoc.TablesOfFigures) { $taskFigureList.Update() }
    $null = $taskDoc.Fields.Update()
    $taskDoc.Repaginate()
    $taskDoc.Save()
    $taskDoc.ExportAsFixedFormat($taskPdf,17)
    Write-Output ('Pages: ' + $taskDoc.ComputeStatistics(2))
    Write-Output $taskPdf
} finally {
    if ($null -ne $taskDoc) { $taskDoc.Close(0) }
    if ($null -ne $taskWord) { $taskWord.Quit() }
}
