# New profiles use Gecko's local branding resource directly. Reconstruct the
# old gradient blocks only so Setup can recognise unedited profile styles.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing.Common
$source = [Drawing.Bitmap]::new((Join-Path $PSScriptRoot 'firefox.png'))
$size = 76
$original = [Collections.Generic.List[string]]::new()
# Split at the worst interpolation error until each premultiplied channel
# differs by at most three levels. Keep hard edges and smooth colour ramps.
function Get-GradientStops($pixels) {
    $last = $pixels.Count - 1
    $channels = foreach ($p in $pixels) {
        $a = $p.A / 255.0
        ,@(($p.R * $a), ($p.G * $a), ($p.B * $a), $p.A)
    }
    $pending = [Collections.Generic.Stack[int]]::new()
    $pending.Push($last)
    $left = 0
    $keep = [Collections.Generic.List[int]]::new()
    $keep.Add(0)
    while ($pending.Count) {
        $right = $pending.Peek()
        $worst = 3.0
        $split = 0
        for ($i = $left + 1; $i -lt $right; $i++) {
            $t = ($i - $left) / ($right - $left)
            for ($c = 0; $c -lt 4; $c++) {
                $predicted = (1 - $t) * $channels[$left][$c] + $t * $channels[$right][$c]
                $delta = [Math]::Abs($predicted - $channels[$i][$c])
                if ($delta -gt $worst) {
                    $worst = $delta
                    $split = $i
                }
            }
        }
        if ($split) {
            $pending.Push($split)
        } else {
            $left = $pending.Pop()
            $keep.Add($left)
        }
    }
    foreach ($x in $keep) {
        $p = $pixels[$x]
        $hex = '#{0:x2}{1:x2}{2:x2}' -f $p.R, $p.G, $p.B
        if ($p.A -ne 255) { $hex += $p.A.ToString('x2') }
        if ($x -gt 0 -and $x -lt $last) {
            $hex += ' ' + ($x * 100 / $last).ToString('0.###', [cultureinfo]::InvariantCulture) + '%'
        }
        $hex
    }
}
try {
    $icon = [Drawing.Bitmap]::new($source, $size, $size)
    try {
        $rows = for ($y = 0; $y -lt $size; $y++) {
            $pixels = for ($x = 0; $x -lt $size; $x++) {
                $icon.GetPixel($x, $y)
            }
            $stops = Get-GradientStops $pixels
            $position = ($y * 100 / ($size - 1)).ToString('F4', [cultureinfo]::InvariantCulture)
            # Match only the unmodified v0.17 block during upgrades.
            $old = foreach ($p in $pixels) {
                '#{0:x2}{1:x2}{2:x2}{3:x2}' -f $p.R, $p.G, $p.B, $p.A
            }
            $original.Add("linear-gradient(to right,$($old -join ',')) 0 $position% / min(76px, 26vw) 1.32% no-repeat")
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
$legacy = $template.Replace('LOGO_ROWS', ($original -join (',' + [Environment]::NewLine)))
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'previous-tab.css'), $legacy)
$prior = $template.Replace('LOGO_ROWS', ($rows -join (',' + [Environment]::NewLine)))
[IO.File]::WriteAllText((Join-Path $PSScriptRoot 'previous-v2-tab.css'), $prior)
$branding = 'url("chrome://branding/content/icon128.png") 0 center / min(76px, 26vw) auto no-repeat'
[IO.File]::WriteAllText($file, $template.Replace('LOGO_ROWS', $branding))
