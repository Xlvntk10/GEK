# Windows fallback when the packaged render_docx.py cannot find LibreOffice.
# Exports only the generated lab reports through a new hidden Word instance.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$wordApp = New-Object -ComObject Word.Application
$wordApp.Visible = $false
$wordApp.DisplayAlerts = 0
$wordApp.AutomationSecurity = 3
try {
    foreach ($labNumber in @(9, 10, 11)) {
        $inputFile = Join-Path $projectRoot "docs\lab$labNumber\Lab_$labNumber.docx"
        $qaDirectory = Join-Path $projectRoot ".test-artifacts\docx-qa\lab$labNumber"
        New-Item -ItemType Directory -Force -Path $qaDirectory | Out-Null
        $pdfFile = Join-Path $qaDirectory "Lab_$labNumber.pdf"
        $document = $wordApp.Documents.Open($inputFile, $false, $true)
        try {
            $document.Repaginate()
            $document.ExportAsFixedFormat($pdfFile, 17)
            Write-Output "Lab $labNumber rendered: $($document.ComputeStatistics(2)) pages"
        } finally {
            $document.Close(0)
            [void][Runtime.InteropServices.Marshal]::ReleaseComObject($document)
        }
    }
} finally {
    $wordApp.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($wordApp)
}
