# Contact sheets of the native test captures. Use the same crop at every setting.
param([Parameter(Mandatory)][string]$Portraits, [Parameter(Mandatory)][string]$Creator,
      [string]$OutputDirectory = $PSScriptRoot)
Add-Type -AssemblyName System.Drawing
$names = @('Humano','Caelith','Duende','Lobo','Oso','Puma','Jaguar')
$font = [System.Drawing.Font]::new('Segoe UI',16,[System.Drawing.FontStyle]::Bold)
$ink = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(244,225,190))
function Add-ReviewCapture($Canvas,$File,$Target,$Source) {
    $sourceImage = [System.Drawing.Image]::FromFile((Resolve-Path -LiteralPath $File).Path)
    try {
        if ($sourceImage.Width -ne 1520 -or $sourceImage.Height -ne 825) { throw "Unexpected native frame size" }
        $Canvas.DrawImage($sourceImage,$Target,$Source,[System.Drawing.GraphicsUnit]::Pixel)
    } finally { $sourceImage.Dispose() }
}
foreach ($set in @('humanoides','bestias','creador')) {
    $menu = $set -eq 'creador'
    $range = if ($menu) { 0..13 } elseif ($set -eq 'humanoides') { 0..5 } else { 6..13 }
    $height = if ($menu) { 7*340 } else { $range.Count*280 }
    $page = [System.Drawing.Bitmap]::new(1936,$height)
    $canvas = [System.Drawing.Graphics]::FromImage($page)
    $canvas.Clear([System.Drawing.Color]::FromArgb(22,30,35))
    $canvas.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    foreach ($form in $range) {
        $species = $names[[math]::Floor($form/2)]
        $sex = @('Masculino','Femenino')[$form%2]
        if ($menu) {
            $x = 9+($form%2)*968
            $y = [math]::Floor($form/2)*340
            $canvas.DrawString("$species   /   $sex",$font,$ink,$x,$y+2)
            Add-ReviewCapture $canvas "$Creator/view$form.png" ([System.Drawing.Rectangle]::new($x,$y+33,475,286)) ([System.Drawing.Rectangle]::new(687,162,760,458))
            if ($form -in @(0,5,6,13)) {
                $turn = 14+8*(@(0,5,6,13).IndexOf($form))+2
                Add-ReviewCapture $canvas "$Creator/view$turn.png" ([System.Drawing.Rectangle]::new($x+476,$y+33,475,286)) ([System.Drawing.Rectangle]::new(687,162,760,458))
            } else {
                Add-ReviewCapture $canvas "$Portraits/p$form-7.png" ([System.Drawing.Rectangle]::new($x+493,$y+33,440,286)) ([System.Drawing.Rectangle]::new(343,49,800,520))
            }
        } else {
            $y = ($form-$range[0])*280
            $canvas.DrawString("$species   /   $sex",$font,$ink,10,$y+1)
            for ($i=0; $i -lt 8; $i++) {
                Add-ReviewCapture $canvas "$Portraits/p$form-$i.png" ([System.Drawing.Rectangle]::new(10+240*$i,$y+34,236,236)) ([System.Drawing.Rectangle]::new(470,61,530,530))
            }
        }
    }
    $page.Save((Join-Path $OutputDirectory "$set.jpg"),[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $canvas.Dispose()
    $page.Dispose()
}
$font.Dispose()
$ink.Dispose()
