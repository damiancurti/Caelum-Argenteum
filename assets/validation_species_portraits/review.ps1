# Compare matched native screenshots from two versions of the same fitting room.
param([Parameter(Mandatory)][string]$Before, [Parameter(Mandatory)][string]$After,
      [Parameter(Mandatory)][string]$Creator, [string]$FirstPortraits, [string]$FirstAngles, [string]$Angles)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '../validation_adult_appearance/sheets.ps1') -Portraits $After -Creator $Creator -OutputDirectory $PSScriptRoot
$labels = @('Caelith','Duende','Lobo','Oso','Puma','Jaguar')
$page = [System.Drawing.Bitmap]::new(1352,2084)
$canvas = [System.Drawing.Graphics]::FromImage($page)
$canvas.Clear([System.Drawing.Color]::FromArgb(22,30,35))
$canvas.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$font = [System.Drawing.Font]::new('Segoe UI',16,[System.Drawing.FontStyle]::Bold)
$ink = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(244,225,190))
foreach ($sex in 0..1) {
    $left = 16+668*$sex
    $canvas.DrawString('Antes   /   5.18.67',$font,$ink,$left,8)
    $canvas.DrawString('Ahora   /   5.18.68',$font,$ink,327+$left,8)
    for ($row=0; $row -lt 6; $row++) {
        $form = 2+2*$row+$sex
        $top = 44+340*$row
        $option = @(0,7)[$sex]
        $label = $labels[$row]+'   /   '+@('Masculino','Femenino')[$sex]+'   /   '+($option+1)
        $canvas.DrawString($label,$font,$ink,$left,$top)
        foreach ($column in 0..1) {
            $file = Join-Path @($Before,$After)[$column] "p$form-$option.png"
            $capture = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $file).Path)
            try {
                if ($capture.Width -ne 1520 -or $capture.Height -ne 825) { throw "Unexpected native frame size" }
                $source = [System.Drawing.Rectangle]::new(462,46,536,502)
                $target = [System.Drawing.Rectangle]::new($left+$column*327,$top+33,321,300)
                $canvas.DrawImage($capture,$target,$source,[System.Drawing.GraphicsUnit]::Pixel)
            } finally { $capture.Dispose() }
        }
    }
}
$page.Save((Join-Path $PSScriptRoot 'comparacion.jpg'),[System.Drawing.Imaging.ImageFormat]::Jpeg)
if ($FirstPortraits -and $FirstAngles -and $Angles) {
    $detail = [System.Drawing.Bitmap]::new(1520,1068)
    $graphics = [System.Drawing.Graphics]::FromImage($detail)
    $graphics.Clear([System.Drawing.Color]::FromArgb(22,30,35))
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    # Compare the same tones and angles on both builds of the material patch.
    foreach ($row in 0..1) {
        $portraitDir = @($FirstPortraits,$After)[$row]
        $angleDir = @($FirstAngles,$Angles)[$row]
        $y = $row*532
        $graphics.DrawString(@('Antes   /   Jaguar','Ahora   /   Jaguar')[$row],$font,$ink,12,$y+6)
        foreach ($column in 0..2) {
            $file = @("$portraitDir/p12-0.png","$angleDir/face13-1.png","$angleDir/face12-2.png")[$column]
            $target = [System.Drawing.Rectangle]::new(10+502*$column,$y+42,494,482)
            $source = [System.Drawing.Rectangle]::new(531,146,424,414)
            Add-ReviewCapture $graphics $file $target $source
        }
    }
    $detail.Save((Join-Path $PSScriptRoot 'jaguar.jpg'),[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $graphics.Dispose()
    $detail.Dispose()
}
$font.Dispose()
$ink.Dispose()
$canvas.Dispose()
$page.Dispose()
