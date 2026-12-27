# Adds real Excel PivotTables to outputs/delivery_analysis.xlsx (needs Excel installed).
# Run after run_analysis.py:  powershell -ExecutionPolicy Bypass -File add_pivots.ps1
$file = Join-Path $PSScriptRoot 'outputs\delivery_analysis.xlsx'
$excel = New-Object -ComObject Excel.Application
$excel.DisplayAlerts = $false
try {
    $wb = $excel.Workbooks.Open($file)
    foreach ($s in @($wb.Worksheets)) { if ($s.Name -eq 'pivots') { $s.Delete() } }
    $src = $wb.Worksheets.Item('orders').UsedRange
    $sheet = $wb.Worksheets.Add($wb.Worksheets.Item(1))
    $sheet.Name = 'pivots'
    $cache = $wb.PivotCaches().Create(1, $src)          # 1 = xlDatabase
    function Add-Pivot($cell, $name, $rowField) {
        $pt = $cache.CreatePivotTable($sheet.Range($cell), $name)
        $pt.PivotFields($rowField).Orientation = 1       # 1 = row
        [void]$pt.AddDataField($pt.PivotFields('order_id'), 'Orders', -4112)            # count
        $late = $pt.AddDataField($pt.PivotFields('is_late'), 'Late rate', -4106)        # average
        $late.NumberFormat = '0.0%'
        $score = $pt.AddDataField($pt.PivotFields('review_score'), 'Avg review', -4106)
        $score.NumberFormat = '0.00'
    }
    $sheet.Range('A1').Value2 = 'Pivot tables: drag fields to explore. Source: the orders sheet.'
    Add-Pivot 'A3' 'ByDelivery' 'delivery'
    Add-Pivot 'F3' 'ByState' 'state'
    Add-Pivot 'K3' 'ByMonth' 'month'
    Add-Pivot 'P3' 'ByCategory' 'category'
    [void]$sheet.Columns.AutoFit()
    $sheet.Columns.Item(1).ColumnWidth = 16
    $wb.Save()
    "Pivots added. Late vs on time:"
    4..6 | ForEach-Object { "$($sheet.Cells.Item($_,1).Text) | $($sheet.Cells.Item($_,2).Text) | $($sheet.Cells.Item($_,3).Text) | $($sheet.Cells.Item($_,4).Text)" }
} finally {
    if ($wb) { $wb.Close($false) }
    $excel.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
}
