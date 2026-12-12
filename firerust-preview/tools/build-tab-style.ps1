# The blank tab accepts CSS gradients but loads no image resources. Compile
# the bundled icon into horizontal colour stops once, during packaging.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing.Common
$source = [Drawing.Bitmap]::new((Join-Path $PSScriptRoot 'firefox.png'))
$size = 76
try {
    $icon = [Drawing.Bitmap]::new($source, $size, $size)
    try {
        $rows = for ($y = 0; $y -lt $size; $y++) {
            $stops = for ($x = 0; $x -lt $size; $x++) {
                $pixel = $icon.GetPixel($x, $y)
                '#{0:x2}{1:x2}{2:x2}{3:x2}' -f $pixel.R, $pixel.G, $pixel.B, $pixel.A
            }
            $position = ($y * 100 / ($size - 1)).ToString('F4', [cultureinfo]::InvariantCulture)
            "linear-gradient(to right,$($stops -join ',')) 0 $position% / min(76px, 26vw) 1.32% no-repeat"
        }
    } finally {
        $icon.Dispose()
    }
} finally {
    $source.Dispose()
}
$file = Join-Path $PSScriptRoot 'userContent.css'
$template = [IO.File]::ReadAllText($file)
if (!$template.Contains('LOGO_ROWS')) { throw 'Missing tab logo placeholder.' }
[IO.File]::WriteAllText($file, $template.Replace('LOGO_ROWS', ($rows -join (',' + [Environment]::NewLine))))

