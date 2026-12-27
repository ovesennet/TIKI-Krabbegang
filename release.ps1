# release.ps1 - the release disks: they boot straight into the game.
#
#   release\Krabbegang-200.dsk   200 KB (one side, 40 tracks)
#   release\Krabbegang-400.dsk   400 KB (two sides, 40 tracks)
#   release\Krabbegang-800.dsk   800 KB (two sides, 80 tracks)
#   release\Krabbegang.zip       the three, and the guide as a PDF
#
# dsk\base-t*.dsk are TIKO system disks with KAT.COM only. There is no 90 KB disk:
# the game needs 145 KB. Tests: python tests\release\run.py
#
#   .\release.ps1             build, then make the disks
#   .\release.ps1 -NoBuild    use the build that is there
param([switch]$NoBuild)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot; $build = "$root\build"; $out = "$root\release"; $tool = "$root\tools\dsk-addfile.py"
if (-not $NoBuild) { & "$root\build.ps1" }
if (-not (Test-Path "$build\KRABBE.COM")) { throw "no build" }
New-Item -ItemType Directory -Force $out | Out-Null
$files = @("$build\KRABBE.COM") + (Get-ChildItem "$build\data\*.DAT" | Sort-Object Name).FullName
$made = @()
foreach ($size in "200", "400", "800") {
    $disk = "$out\Krabbegang-$size.dsk"
    Copy-Item "$root\dsk\base-t${size}b.dsk" $disk -Force
    foreach ($f in $files) {
        & python -I $tool $disk $f | Out-Null
        if ($LASTEXITCODE) { throw "$f does not fit on $disk" }
    }
    & python -I $tool $disk --scrub --autostart KRABBE | Out-Null
    if ($LASTEXITCODE) { throw "no autostart on $disk" }
    $free = (& python -I $tool $disk --list | Select-Object -Last 1).Trim()
    Write-Host "$(Split-Path $disk -Leaf): $free"
    $made += $disk
}
& python -I "$root\tools\make-guide.py"; if ($LASTEXITCODE) { throw "guide failed" }
$made += "$out\Spilleveiledning.pdf"
Compress-Archive -Path $made -DestinationPath "$out\Krabbegang.zip" -Force
Write-Host "OK: release\Krabbegang.zip, $([math]::Round((Get-Item "$out\Krabbegang.zip").Length / 1KB)) KB"
