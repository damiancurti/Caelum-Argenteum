# Compare matched native screenshots from two versions of the same fitting room.
param([Parameter(Mandatory)][string]$Before, [Parameter(Mandatory)][string]$After,
      [Parameter(Mandatory)][string]$Creator)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot '../validation_adult_appearance/sheets.ps1') -Portraits $After -Creator $Creator -OutputDirectory $PSScriptRoot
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
$font.Dispose()
$ink.Dispose()
$canvas.Dispose()
$page.Dispose()
