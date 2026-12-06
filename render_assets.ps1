param(
    [string]$OutRoot = (Join-Path $PSScriptRoot "iOS26-T9")
)

Add-Type -AssemblyName System.Drawing

function New-KaomojiSprite([string]$pngPath, [string]$yamlPath, [System.Drawing.Color]$strokeColor) {
    $dir = Split-Path -Parent $pngPath
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }

    # @3x tight-cropped sprite: 51 x 45 px (17 x 15 pt aspect ratio)
    # Matching exact measured pixel proportions from iOS 26 T9 screenshot:
    # Two '^' eyes on top (y=0..24), horizontal bar mouth near bottom (y=39..43)
    $w = 51
    $h = 45
    $bmp = New-Object System.Drawing.Bitmap($w, $h, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $g.Clear([System.Drawing.Color]::Transparent)

    $pen = New-Object System.Drawing.Pen($strokeColor, 4.2)
    $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round

    # Left '^' eye: apex at (12, 3.5), feet at (3, 22.5) and (21, 22.5)
    [System.Drawing.PointF[]]$leftEye = @(
        [System.Drawing.PointF]::new(3.0, 22.5),
        [System.Drawing.PointF]::new(12.0, 3.5),
        [System.Drawing.PointF]::new(21.0, 22.5)
    )
    $g.DrawLines($pen, $leftEye)

    # Right '^' eye: apex at (39, 3.5), feet at (30, 22.5) and (48, 22.5)
    [System.Drawing.PointF[]]$rightEye = @(
        [System.Drawing.PointF]::new(30.0, 22.5),
        [System.Drawing.PointF]::new(39.0, 3.5),
        [System.Drawing.PointF]::new(48.0, 22.5)
    )
    $g.DrawLines($pen, $rightEye)

    # Bottom mouth horizontal line: x=[11.5..39.5], y=41.0
    $penMouth = New-Object System.Drawing.Pen($strokeColor, 4.0)
    $penMouth.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $penMouth.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $g.DrawLine($penMouth, 11.5, 41.0, 39.5, 41.0)

    $pen.Dispose()
    $penMouth.Dispose()
    $g.Dispose()

    $bmp.Save($pngPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()

    $yaml = @"
# Sprite sheet for iOS 26 native T9 icons (@3x)
kaomojiIcon:
  rect: { x: 0, y: 0, width: $w, height: $h }
  insets: { top: 0, left: 0, bottom: 0, right: 0 }
"@
    [System.IO.File]::WriteAllText($yamlPath, $yaml, [System.Text.UTF8Encoding]::new($false))
}

New-KaomojiSprite "$OutRoot\light\resources\icons.png" "$OutRoot\light\resources\icons.yaml" ([System.Drawing.Color]::FromArgb(255, 0, 0, 0))
New-KaomojiSprite "$OutRoot\dark\resources\icons.png"  "$OutRoot\dark\resources\icons.yaml"  ([System.Drawing.Color]::FromArgb(255, 255, 255, 255))
Write-Output "Generated light & dark icons.png + icons.yaml successfully."
