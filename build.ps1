# build.ps1 - build KRABBE.COM and dsk\work.dsk with z88dk-z80asm.
# z88dk is taken from C:\z88dk\bin, or from $env:Z88DK_BIN.
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot; $out = "$root\build"
$z88dk = if ($env:Z88DK_BIN) { $env:Z88DK_BIN } else { "C:\z88dk\bin" }
$env:PATH = "$z88dk;$env:PATH"
New-Item -ItemType Directory -Force $out, "$out\data" | Out-Null
Remove-Item "$out\krabbe*", "$out\KRABBE.COM" -Force -ErrorAction SilentlyContinue
& python -I "$root\tools\make-data.py"; if ($LASTEXITCODE) { throw "data failed" }
& python -I "$root\tools\make-sound.py"; if ($LASTEXITCODE) { throw "sound failed" }
& python -I "$root\tools\make-music.py"; if ($LASTEXITCODE) { throw "music failed" }
& python -I "$root\tools\make-title.py"; if ($LASTEXITCODE) { throw "title failed" }
& python -I "$root\tools\make-text.py"; if ($LASTEXITCODE) { throw "text failed" }
$src = "main", "plat\video", "plat\timer", "plat\sound", "plat\music", "plat\keyboard", "gfx\compose", "gfx\panel",
       "gfx\screens", "gfx\menu", "gfx\title", "gfx\page", "plat\files", "game\save", "game\ground", "game\crabs", "game\level", "game\skills", "game\input" | ForEach-Object { "$root\src\$_.asm" }
& z88dk-z80asm -b -m "-I$root\src" "-o$out\krabbe.bin" @src
if ($LASTEXITCODE) { throw "assembly failed" }
Get-ChildItem "$root\src" -Recurse -Filter *.o | Remove-Item

$low  = [IO.File]::ReadAllBytes("$out\krabbe_code_low.bin")
$high = [IO.File]::ReadAllBytes("$out\krabbe_code_high.bin")
$bss  = (Get-Item "$out\krabbe_bss_crabs.bin").Length
# These collisions are silent at run time, so fail here.
if ($low.Length  -gt 0x3F00) { throw "low part too big: $($low.Length)" }
# (the cursor may write in the 33 bytes below STAGE)
if ($high.Length -gt 0xFDF) { throw "kernel too big: $($high.Length)" }
if ($bss -gt 0x800) { throw "variables too big: $bss" }
$kernel = New-Object byte[] 0x1000; $high.CopyTo($kernel, 0)
$com = $low + $kernel
foreach ($f in "sprites") { $com += [IO.File]::ReadAllBytes("$out\data\$f.bin") }
[IO.File]::WriteAllBytes("$out\KRABBE.COM", $com)
# The tests use build\work.dsk; dsk\work.dsk is for playing and may be in use.
Copy-Item "$root\dsk\workbase.dsk" "$out\work.dsk" -Force
$files = @("$out\KRABBE.COM") + (Get-ChildItem "$out\data\*.DAT").FullName
function Add-GameFiles($image) {
    foreach ($f in $files) {
        & python -I "$root\tools\dsk-addfile.py" $image $f --name (Split-Path $f -Leaf) --replace | Out-Null
        if ($LASTEXITCODE) { throw "disk image failed" }
    }
}
$game = $files
Add-GameFiles "$out\work.dsk"
# ... and most of them start without the title picture, straight in the menu, and
# without the music, so that the effects can be heard alone.
# game.dsk has the game's levels, test.dsk the tests' own (build\testdata).
Copy-Item "$out\work.dsk" "$out\game.dsk" -Force
& python -I "$root\tools\dsk-addfile.py" "$out\game.dsk" --delete TITTEL.DAT | Out-Null
if ($LASTEXITCODE) { throw "disk image failed" }
& python -I "$root\tools\dsk-addfile.py" "$out\game.dsk" --delete MUSIKK.DAT | Out-Null
if ($LASTEXITCODE) { throw "disk image failed" }
Copy-Item "$out\game.dsk" "$out\test.dsk" -Force
$files = (Get-ChildItem "$out\testdata\*.DAT").FullName
Add-GameFiles "$out\test.dsk"
$files = $game
# dsk\work.dsk keeps what is on it: KRABBE.SAV is the player's progress. It starts the
# game by itself; the tests' disks do not, since they type its name.
try {
    if (Test-Path "$root\dsk\work.dsk") { Copy-Item "$root\dsk\work.dsk" "$out\play.dsk" -Force; Add-GameFiles "$out\play.dsk" }
    else { Copy-Item "$out\work.dsk" "$out\play.dsk" -Force }
    & python -I "$root\tools\dsk-addfile.py" "$out\play.dsk" --autostart KRABBE | Out-Null
    if ($LASTEXITCODE) { throw "autostart failed" }
    Copy-Item "$out\play.dsk" "$root\dsk\work.dsk" -Force
}
catch { Write-Host "NOTE: dsk\work.dsk was not updated (in use? MAME open?): $_" }
Write-Host "OK: KRABBE.COM $($com.Length) bytes (low $($low.Length), kernel $($high.Length) of 4096, variables $bss of 2048)"
