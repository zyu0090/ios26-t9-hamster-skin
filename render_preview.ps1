param(
    [string]$SkinDir = (Join-Path $PSScriptRoot "iOS26-T9"),
    [string]$IdleRef = "",
    [string]$CompRef = "",
    [string]$CompareOut = ""
)

Add-Type -AssemblyName System.Drawing

function Parse-HexColor([string]$hex) {
    $h = $hex.TrimStart('#')
    if ($h.Length -eq 6) {
        return [System.Drawing.Color]::FromArgb(255, [Convert]::ToInt32($h.Substring(0,2),16), [Convert]::ToInt32($h.Substring(2,2),16), [Convert]::ToInt32($h.Substring(4,2),16))
    } elseif ($h.Length -eq 8) {
        return [System.Drawing.Color]::FromArgb([Convert]::ToInt32($h.Substring(6,2),16), [Convert]::ToInt32($h.Substring(0,2),16), [Convert]::ToInt32($h.Substring(2,2),16), [Convert]::ToInt32($h.Substring(4,2),16))
    }
    return [System.Drawing.Color]::Transparent
}

function New-RoundedRectPath([float]$x, [float]$y, [float]$w, [float]$h, [float]$r) {
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    if ($d -gt $w) { $d = $w }
    if ($d -gt $h) { $d = $h }
    $path.AddArc($x, $y, $d, $d, 180, 90)
    $path.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $path.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $path.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $path.CloseFigure()
    return $path
}

function Draw-KeyCap($g, [float]$x, [float]$y, [float]$w, [float]$h, [float]$scale, $bgColor, $edgeColor, [float]$radiusPt, [float]$edgePt) {
    $r = $radiusPt * $scale
    $eh = [Math]::Max(1.0, $edgePt * $scale)
    # Draw lower edge shifted down by eh
    $edgePath = New-RoundedRectPath $x ($y + $eh) $w $h $r
    $edgeBrush = New-Object System.Drawing.SolidBrush($edgeColor)
    $g.FillPath($edgeBrush, $edgePath)
    $edgeBrush.Dispose(); $edgePath.Dispose()

    # Draw main key cap
    $capPath = New-RoundedRectPath $x $y $w $h $r
    $capBrush = New-Object System.Drawing.SolidBrush($bgColor)
    $g.FillPath($capBrush, $capPath)
    $capBrush.Dispose(); $capPath.Dispose()
}

function Draw-BackspaceIcon($g, [float]$cx, [float]$cy, [float]$scale, $color) {
    $pen = New-Object System.Drawing.Pen($color, [float](1.4 * $scale))
    $pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $w = 21.0 * $scale; $h = 16.0 * $scale
    $left = $cx - $w/2; $top = $cy - $h/2
    $tip = $left + 6.5 * $scale
    [System.Drawing.PointF[]]$pts = @(
        [System.Drawing.PointF]::new($left, $cy),
        [System.Drawing.PointF]::new($tip, $top),
        [System.Drawing.PointF]::new($left + $w, $top),
        [System.Drawing.PointF]::new($left + $w, $top + $h),
        [System.Drawing.PointF]::new($tip, $top + $h)
    )
    $g.DrawPolygon($pen, $pts)
    # X inside
    $xc = $cx + 2.5 * $scale; $xr = 3.2 * $scale
    $g.DrawLine($pen, $xc - $xr, $cy - $xr, $xc + $xr, $cy + $xr)
    $g.DrawLine($pen, $xc - $xr, $cy + $xr, $xc + $xr, $cy - $xr)
    $pen.Dispose()
}

function Draw-ChevronDown($g, [float]$cx, [float]$cy, [float]$scale, $color) {
    $pen = New-Object System.Drawing.Pen($color, [float](1.5 * $scale))
    $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $dx = 6.2 * $scale; $dy = 3.6 * $scale
    [System.Drawing.PointF[]]$pts = @(
        [System.Drawing.PointF]::new($cx - $dx, $cy - $dy),
        [System.Drawing.PointF]::new($cx, $cy + $dy),
        [System.Drawing.PointF]::new($cx + $dx, $cy - $dy)
    )
    $g.DrawLines($pen, $pts)
    $pen.Dispose()
}

function Render-T9Keyboard([string]$jsonPath, [string]$iconPngPath, [float]$logicalWidth, [float]$scale, [bool]$isComposing) {
    $spec = Get-Content -Raw -Encoding UTF8 $jsonPath | ConvertFrom-Json
    $toolbarH = [float]$spec.toolbarHeight
    $kbH = [float]$spec.keyboardHeight
    $totalH = $toolbarH + $kbH

    $pxW = [int][Math]::Round($logicalWidth * $scale)
    $pxH = [int][Math]::Round($totalH * $scale)
    $bmp = New-Object System.Drawing.Bitmap($pxW, $pxH, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic

    $bgCol = Parse-HexColor $spec.areaBg.normalColor
    if ($bgCol.A -lt 10) {
        # Composite translucent iOS 26 platter over realistic system backdrop for preview
        $bgCol = [System.Drawing.Color]::FromArgb(255, $bgCol.R, $bgCol.G, $bgCol.B)
    }
    $g.Clear($bgCol)

    $divCol = Parse-HexColor $spec.topDividerStripBg.normalLowerEdgeColor
    $charBg = Parse-HexColor $spec.charKeyBg.normalColor
    $charEdge = Parse-HexColor $spec.charKeyBg.normalLowerEdgeColor
    $funcBg = Parse-HexColor $spec.funcKeyBg.normalColor
    $funcEdge = Parse-HexColor $spec.funcKeyBg.normalLowerEdgeColor
    $textPrimary = Parse-HexColor $spec.key123Label.normalColor
    $textDisabled = Parse-HexColor $spec.toolbarMenuIcon.normalColor
    $pillBg = Parse-HexColor $spec.horizontalCandidateStyle.preferredBackgroundColor

    $topStripH = 32.0
    $candRowH = $toolbarH - $topStripH

    # Divider line
    $divPen = New-Object System.Drawing.Pen($divCol, [Math]::Max(1.0, 0.7 * $scale))
    $g.DrawLine($divPen, 0, [float]($topStripH * $scale), $pxW, [float]($topStripH * $scale))
    $divPen.Dispose()

    $sfCenter = New-Object System.Drawing.StringFormat
    $sfCenter.Alignment = [System.Drawing.StringAlignment]::Center
    $sfCenter.LineAlignment = [System.Drawing.StringAlignment]::Center

    $tbBrush = New-Object System.Drawing.SolidBrush($textPrimary)
    $disBrush = New-Object System.Drawing.SolidBrush($textDisabled)

    # Top 29pt Pinyin strip (when composing)
    if ($isComposing) {
        $pFont = New-Object System.Drawing.Font("Segoe UI", [float](14.5 * $scale), [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
        $pinyins = @("qiu","shu","pi","qi","ri","si","p","q","r","s")
        $px = 10.0 * $scale
        foreach ($py in $pinyins) {
            $sz = $g.MeasureString($py, $pFont)
            $g.DrawString($py, $pFont, $tbBrush, $px, [float](($topStripH * $scale - $sz.Height)/2.0))
            $px += $sz.Width + 10.0 * $scale
        }
        $pFont.Dispose()
    }

    # Candidate row (47pt)
    $cFont = New-Object System.Drawing.Font("Microsoft YaHei UI", [float](17.0 * $scale), [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
    $cy0 = $topStripH * $scale
    $ch = $candRowH * $scale
    if ($isComposing) {
        $cands = @("输入","求去","求取","球速","书谱","蔬圃","输去")
    } else {
        $cands = @("我","你","文件","嗯","元","成都市","这","不")
    }
    $cx = 4.0 * $scale
    for ($i = 0; $i -lt $cands.Length; $i++) {
        $wStr = $cands[$i]
        $sz = $g.MeasureString($wStr, $cFont)
        $cellW = $sz.Width + 12.0 * $scale
        if ($isComposing -and $i -eq 0) {
            $pillY = $cy0 + 6.0 * $scale
            $pillH = $ch - 13.0 * $scale
            $pillPath = New-RoundedRectPath $cx $pillY $cellW $pillH (5.0 * $scale)
            $pBrush = New-Object System.Drawing.SolidBrush($pillBg)
            $g.FillPath($pBrush, $pillPath)
            $pBrush.Dispose(); $pillPath.Dispose()
        }
        $rect = [System.Drawing.RectangleF]::new($cx, $cy0, $cellW, $ch)
        if ($cx + $cellW -lt ($logicalWidth - 36.0) * $scale) {
            $g.DrawString($wStr, $cFont, $tbBrush, $rect, $sfCenter)
        }
        $cx += $cellW + 4.0 * $scale
    }
    $cFont.Dispose()

    # Right vertical divider + chevron button
    $vDivPen = New-Object System.Drawing.Pen($divCol, [Math]::Max(1.0, 0.8 * $scale))
    $vdx = ($logicalWidth - 41.0) * $scale
    $g.DrawLine($vDivPen, $vdx, $cy0 + 10.0 * $scale, $vdx, $cy0 + $ch - 10.0 * $scale)
    $vDivPen.Dispose()
    Draw-ChevronDown $g (($logicalWidth - 20.0) * $scale) ($cy0 + $ch/2.0) $scale $textPrimary

    # Key area (205pt, 5 cols x 4 rows)
    $ky0 = $toolbarH
    $colW = $logicalWidth / 5.0
    $rowH = $kbH / 4.0
    $inL = [float]$spec.charKeyBg.insets.left
    $inR = [float]$spec.charKeyBg.insets.right
    $inT = [float]$spec.charKeyBg.insets.top
    $inB = [float]$spec.charKeyBg.insets.bottom
    $rad = [float]$spec.charKeyBg.cornerRadius
    $edge = [float]$spec.charKeyBg.lowerEdgeHeight

    $keys = @(
        # col, row, cspan, rspan, isFunc, text, fontPt, isIcon, isDisabled
        @(0,0,1,1,$true,  $spec.key123Label.text, 15.5, "", $false),
        @(0,1,1,1,$true,  $spec.keySymbolicLabel.text, 15.5, "", $false),
        @(0,2,1,2,$true,  $spec.keyABCLabel.text, 15.5, "", $false),
        @(1,0,1,1,$false, $(if ($spec.t9Key1Label) { $spec.t9Key1Label.text } else { "，。？！" }), 16.5, "", $false),
        @(2,0,1,1,$false, $spec.t9Key2Label.text, 16.0, "", $false),
        @(3,0,1,1,$false, $spec.t9Key3Label.text, 16.0, "", $false),
        @(1,1,1,1,$false, $spec.t9Key4Label.text, 16.0, "", $false),
        @(2,1,1,1,$false, $spec.t9Key5Label.text, 16.0, "", $false),
        @(3,1,1,1,$false, $spec.t9Key6Label.text, 16.0, "", $false),
        @(1,2,1,1,$false, $spec.t9Key7Label.text, 16.0, "", $false),
        @(2,2,1,1,$false, $spec.t9Key8Label.text, 16.0, "", $false),
        @(3,2,1,1,$false, $spec.t9Key9Label.text, 16.0, "", $false),
        @(1,3,1,1,$false, $spec.keySelectPinyinLabel.text, 15.5, "", $false),
        @(2,3,2,1,$false, $(if ($isComposing) { $spec.spaceSelectLabel.text } else { $spec.spaceIdleLabel.text }), 15.5, "", $false),
        @(4,0,1,1,$true,  "", 16.0, "backspace", $false),
        @(4,1,1,1,$false, $(if ($isComposing) { $spec.splitLabel.text } else { "" }), 15.5, $(if ($isComposing) { "" } else { "kaomoji" }), $false),
        @(4,2,1,2,$true,  $(if ($isComposing) { $spec.enterConfirmLabel.text } else { "发送" }), 15.5, "", (-not $isComposing))
    )

    $kaomojiBmp = [System.Drawing.Bitmap]::FromFile($iconPngPath)

    foreach ($k in $keys) {
        $c=$k[0]; $r=$k[1]; $cs=$k[2]; $rs=$k[3]; $isF=$k[4]; $txt=$k[5]; $fpt=$k[6]; $ico=$k[7]; $isDis=$k[8]
        $kx = ($c * $colW + $inL) * $scale
        $ky = ($ky0 + $r * $rowH + $inT) * $scale
        $kw = ($cs * $colW - $inL - $inR) * $scale
        $kh = ($rs * $rowH - $inT - $inB) * $scale
        $bc = $(if ($isF) { $funcBg } else { $charBg })
        $ec = $(if ($isF) { $funcEdge } else { $charEdge })
        Draw-KeyCap $g $kx $ky $kw $kh $scale $bc $ec $rad $edge

        if ($ico -eq "backspace") {
            Draw-BackspaceIcon $g ($kx + $kw/2) ($ky + $kh/2) $scale $textPrimary
        } elseif ($ico -eq "kaomoji") {
            $ih = 13.5 * $scale
            $iw = $ih * ($kaomojiBmp.Width / $kaomojiBmp.Height)
            $g.DrawImage($kaomojiBmp, [float]($kx + ($kw - $iw)/2), [float]($ky + ($kh - $ih)/2), [float]$iw, [float]$ih)
        } elseif ($txt -ne "") {
            $fontFamily = $(if ($txt -match "[\u4e00-\u9fff]") { "Microsoft YaHei UI" } else { "Segoe UI" })
            $kf = New-Object System.Drawing.Font($fontFamily, [float]($fpt * $scale), [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
            $br = $(if ($isDis) { $disBrush } else { $tbBrush })
            $g.DrawString($txt, $kf, $br, [System.Drawing.RectangleF]::new($kx, $ky, $kw, $kh), $sfCenter)
            $kf.Dispose()
        }
    }

    $kaomojiBmp.Dispose()
    $tbBrush.Dispose(); $disBrush.Dispose(); $sfCenter.Dispose()
    $g.Dispose()
    return $bmp
}

# Export light/dark pinyinPortrait.yaml to temp json via python
$tmpLight = "$env:TEMP\ios26_t9_light.json"
$tmpDark  = "$env:TEMP\ios26_t9_dark.json"
python -c "
import yaml, json
for m, out in [('light', r'$tmpLight'), ('dark', r'$tmpDark')]:
    d = yaml.safe_load(open(r'$SkinDir\\' + m + r'\pinyinPortrait.yaml', encoding='utf-8'))
    json.dump(d, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
"

# 1. Optional 1:1 comparison sheet if reference screenshots are passed
if ($IdleRef -and $CompRef -and $CompareOut -and (Test-Path $IdleRef) -and (Test-Path $CompRef)) {
    $scaleRef = 471.0 / 440.0
    $rendIdle = Render-T9Keyboard $tmpLight "$SkinDir\light\resources\icons.png" 440.0 $scaleRef $false
    $rendComp = Render-T9Keyboard $tmpLight "$SkinDir\light\resources\icons.png" 440.0 $scaleRef $true

    $origIdle = [System.Drawing.Bitmap]::FromFile($IdleRef)
    $origComp = [System.Drawing.Bitmap]::FromFile($CompRef)

    $cropY = 619
    $cropH = 332
    $gap = 16
    $headerH = 28
    $compW = 471 * 2 + $gap * 3
    $compH = $headerH * 2 + $cropH * 2 + $gap * 3

    $cmp = New-Object System.Drawing.Bitmap($compW, $compH)
    $cg = [System.Drawing.Graphics]::FromImage($cmp)
    $cg.Clear([System.Drawing.Color]::FromArgb(255, 240, 242, 246))
    $lblFont = New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
    $lblBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 30, 35, 45))

    $cg.DrawString("Original iOS 26 (Idle)", $lblFont, $lblBrush, $gap, 6)
    $cg.DrawString("Our Hamster v2 Replica (Idle)", $lblFont, $lblBrush, ($gap*2 + 471), 6)
    $cg.DrawImage($origIdle, [System.Drawing.Rectangle]::new($gap, $headerH, 471, $cropH), [System.Drawing.Rectangle]::new(0, $cropY, 471, $cropH), [System.Drawing.GraphicsUnit]::Pixel)
    $cg.DrawImage($rendIdle, $gap*2 + 471, $headerH)

    $r2y = $headerH + $cropH + $gap
    $cg.DrawString("Original iOS 26 (Composing)", $lblFont, $lblBrush, $gap, $r2y + 4)
    $cg.DrawString("Our Hamster v2 Replica (Composing)", $lblFont, $lblBrush, ($gap*2 + 471), $r2y + 4)
    $cg.DrawImage($origComp, [System.Drawing.Rectangle]::new($gap, $r2y + $headerH, 471, $cropH), [System.Drawing.Rectangle]::new(0, $cropY, 471, $cropH), [System.Drawing.GraphicsUnit]::Pixel)
    $cg.DrawImage($rendComp, $gap*2 + 471, $r2y + $headerH)

    $cmp.Save($CompareOut, [System.Drawing.Imaging.ImageFormat]::Png)
    $cg.Dispose(); $cmp.Dispose()
    $origIdle.Dispose(); $origComp.Dispose()
    $rendIdle.Dispose(); $rendComp.Dispose()
}

# 2. Build Yuanshu official-style landscape card demo.png (1200 x 924, ratio ~1.30:1)
#    Matches official Hamster/Yuanshu skin cards (e.g. 中文九键 / 极简 / Gboard):
#    Clean #FBFBFB canvas, top-left title + author, centered rounded light T9 keyboard.
$cardW = 1200
$cardH = 924
$kbTargetW = 948.0
$kbScale = $kbTargetW / 440.0
$kbBmp = Render-T9Keyboard $tmpLight "$SkinDir\light\resources\icons.png" 440.0 $kbScale $true

$demo = New-Object System.Drawing.Bitmap($cardW, $cardH, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$dg = [System.Drawing.Graphics]::FromImage($demo)
$dg.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$dg.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$dg.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$dg.Clear([System.Drawing.Color]::FromArgb(255, 251, 251, 251))

$kbX = [int][Math]::Round(($cardW - $kbBmp.Width) / 2.0)
$kbY = 200

# Top-left title & author aligned with keyboard left edge
$titleFont  = New-Object System.Drawing.Font("Microsoft YaHei UI", 46, [System.Drawing.FontStyle]::Bold, [System.Drawing.GraphicsUnit]::Pixel)
$authorFont = New-Object System.Drawing.Font("Microsoft YaHei UI", 24, [System.Drawing.FontStyle]::Regular, [System.Drawing.GraphicsUnit]::Pixel)
$titleBrush  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 28, 28, 30))
$authorBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 142, 142, 147))

$dg.DrawString("iOS原生九键", $titleFont, $titleBrush, [float]($kbX - 2), 48.0)
$dg.DrawString("作者：zyu0090", $authorFont, $authorBrush, [float]$kbX, 114.0)

# Subtle outer shadow behind rounded keyboard card
$shPath = New-RoundedRectPath ($kbX) ($kbY + 4) $kbBmp.Width $kbBmp.Height 22.0
$shBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(22, 0, 0, 0))
$dg.FillPath($shBrush, $shPath)
$shBrush.Dispose(); $shPath.Dispose()

# Clipped rounded keyboard preview
$clipPath = New-RoundedRectPath $kbX $kbY $kbBmp.Width $kbBmp.Height 22.0
$state = $dg.Save()
$dg.SetClip($clipPath)
$dg.DrawImage($kbBmp, $kbX, $kbY, $kbBmp.Width, $kbBmp.Height)
$dg.Restore($state)

# Subtle 1px hairline border around keyboard card
$borderPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(30, 0, 0, 0), 1.5)
$dg.DrawPath($borderPen, $clipPath)
$borderPen.Dispose(); $clipPath.Dispose()

$titleFont.Dispose(); $authorFont.Dispose()
$titleBrush.Dispose(); $authorBrush.Dispose()

$demo.Save("$SkinDir\demo.png", [System.Drawing.Imaging.ImageFormat]::Png)
$assetsDir = Join-Path $PSScriptRoot "assets"
if (Test-Path $assetsDir) {
    $demo.Save((Join-Path $assetsDir "demo.png"), [System.Drawing.Imaging.ImageFormat]::Png)
}
$dg.Dispose(); $demo.Dispose(); $kbBmp.Dispose()

Write-Output "Rendered official-style card demo.png ($cardW x $cardH) successfully."
