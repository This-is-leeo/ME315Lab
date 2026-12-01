$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$previewRoot = Join-Path $PSScriptRoot '..\results\ME315_RevG'
$config = Get-Content -Raw -LiteralPath (Join-Path $previewRoot 'preview_shapes.json') | ConvertFrom-Json
$bmp = New-Object System.Drawing.Bitmap 1800,1080
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.Clear([System.Drawing.Color]::FromArgb(248,250,252))
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(24,36,50))
$muted = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(78,93,111))
$metal = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(184,206,218))
$pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(40,67,83)),1.5
$green = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(12,143,110)),3
$font = New-Object System.Drawing.Font 'Arial',14
$large = New-Object System.Drawing.Font 'Arial',26,([System.Drawing.FontStyle]::Bold)
$small = New-Object System.Drawing.Font 'Arial',12
$g.DrawString('ME315  /  REV G - revised sheet parts',$large,$ink,50,25)
$g.DrawString('Exact profile layout. STEP and inch DXFs included. Full Fusion solid-interference check is pending.',$font,$muted,52,76)
foreach ($item in $config) {
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $path.FillMode = [System.Drawing.Drawing2D.FillMode]::Alternate
    foreach ($loop in $item.loops) {
        $points = New-Object 'System.Collections.Generic.List[System.Drawing.PointF]'
        foreach ($p in $loop) {
            $points.Add([System.Drawing.PointF]::new([single]($item.x + $p[0]*$item.scale),[single]($item.y - $p[1]*$item.scale)))
        }
        $path.AddPolygon($points.ToArray())
    }
    $g.FillPath($metal,$path)
    $g.DrawPath($pen,$path)
    $g.DrawString([string]$item.label,$font,$ink,[single]$item.label_x,[single]$item.label_y)
    $path.Dispose()
}
$g.DrawString('Upper tabs + matching slots',$font,$ink,45,930)
$g.DrawString('Two locating points on every side-to-front/rear edge.',$small,$muted,45,960)
$g.DrawString('Plate guides: 0.20 mm total lateral play; 4 mm opening travel.',$small,$muted,45,988)
$g.DrawString('Cage inside: X 25.40 mm / Y 25.80 mm',$font,$ink,930,930)
$g.DrawString('X remains a nominal contact fit at the direct-mounted side plates.',$small,$muted,930,960)
$g.DrawString('Measure and deburr the actual block before confirming sliding fit.',$small,$muted,930,988)
$bmp.Save((Join-Path $previewRoot 'RevG_Profile_Review.png'),[System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose();$bmp.Dispose()
Write-Output (Join-Path $previewRoot 'RevG_Profile_Review.png')
