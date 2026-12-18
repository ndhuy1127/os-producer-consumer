# Export Office documents with the locally installed Microsoft Office (Windows only).
#   office_export.ps1 pptx-png <file.pptx> <out-dir> [width]   one PNG per slide
#   office_export.ps1 pptx-pdf <file.pptx> <out.pdf>
#   office_export.ps1 docx-pdf <file.docx> <out.pdf>            updates TOC/fields, saves docx, exports PDF
param(
    [Parameter(Mandatory = $true)][ValidateSet("pptx-png", "pptx-pdf", "docx-pdf")][string]$Mode,
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Target,
    [int]$Width = 2400
)
$ErrorActionPreference = "Stop"
$Source = (Resolve-Path $Source).Path

if ($Mode -like "pptx-*") {
    $app = New-Object -ComObject PowerPoint.Application
    try {
        # ReadOnly, Untitled=false, WithWindow=false
        $pres = $app.Presentations.Open($Source, $true, $false, $false)
        if ($Mode -eq "pptx-png") {
            New-Item -ItemType Directory -Force -Path $Target | Out-Null
            $ratio = $pres.PageSetup.SlideHeight / $pres.PageSetup.SlideWidth
            for ($i = 1; $i -le $pres.Slides.Count; $i++) {
                $name = Join-Path $Target ("slide{0:D2}.png" -f $i)
                $pres.Slides.Item($i).Export($name, "PNG", $Width, [int]($Width * $ratio))
            }
            "exported $($pres.Slides.Count) slides"
        } else {
            $pres.SaveAs($Target, 32)  # ppSaveAsPDF
            "saved $Target"
        }
        $pres.Close()
    } finally {
        $app.Quit()
    }
} else {
    $app = New-Object -ComObject Word.Application
    $app.Visible = $false
    $app.DisplayAlerts = 0
    try {
        $doc = $app.Documents.Open($Source, $false, $false)
        # Twice: page numbers in the TOC settle after the TOC itself is filled.
        for ($pass = 0; $pass -lt 2; $pass++) {
            foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
            $doc.Fields.Update() | Out-Null
            $doc.Repaginate()
        }
        $doc.Save()
        $doc.ExportAsFixedFormat($Target, 17)  # wdExportFormatPDF
        "pages=" + $doc.ComputeStatistics(2)
        $doc.Close()
    } finally {
        $app.Quit()
    }
}
