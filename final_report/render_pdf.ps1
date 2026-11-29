Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' }[0]
$asActionGeneric = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' }[0]

function AwaitOp($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}

function AwaitAct($WinRtAction) {
    $netTask = $asActionGeneric.Invoke($null, @($WinRtAction))
    $netTask.Wait(-1) | Out-Null
}

[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime] | Out-Null

$pdfPath = (Resolve-Path 'final_report\latex\main.pdf').Path
$file = AwaitOp ([Windows.Storage.StorageFile]::GetFileFromPathAsync($pdfPath)) ([Windows.Storage.StorageFile])
$pdf = AwaitOp ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])

Write-Host "Loaded PDF with $($pdf.PageCount) pages."

$outDir = 'C:\Users\tejas\.gemini\antigravity\brain\8ae16367-ceb4-49c2-b924-e805040dcb97'
$pagesToRender = @(56)

$folder = AwaitOp ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync($outDir)) ([Windows.Storage.StorageFolder])

foreach ($pageNum in $pagesToRender) {
    if ($pageNum -le $pdf.PageCount) {
        $idx = $pageNum - 1
        $page = $pdf.GetPage($idx)
        $outPath = "$outDir\page_$pageNum.png"
        
        $renderFile = AwaitOp ($folder.CreateFileAsync("page_$pageNum.png", [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
        $stream = AwaitOp ($renderFile.OpenAsync([Windows.Storage.FileAccessMode]::ReadWrite)) ([Windows.Storage.Streams.IRandomAccessStream])
        
        AwaitAct ($page.RenderToStreamAsync($stream))
        AwaitOp ($stream.FlushAsync()) ([System.Boolean])
        $stream.Dispose()
        Write-Host "Rendered page $pageNum successfully."
    }
}
