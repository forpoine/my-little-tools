@echo off
setlocal
set "COMPRESS_BATCH=%~f0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$text = [IO.File]::ReadAllText($env:COMPRESS_BATCH); $code = ($text -split '(?m)^# POWERSHELL_START\r?$', 2)[1]; & ([scriptblock]::Create($code))"
echo.
pause
exit /b
# POWERSHELL_START
$ErrorActionPreference = 'Stop'
$root = Split-Path -LiteralPath $env:COMPRESS_BATCH
$inputDir = Join-Path $root 'originals'
New-Item -ItemType Directory -Force -Path $inputDir | Out-Null

foreach ($tool in @('ffmpeg', 'ffprobe')) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        Write-Host "Missing $tool. Install FFmpeg with:" -ForegroundColor Red
        Write-Host 'winget install --id Gyan.FFmpeg -e'
        Write-Host 'Then reopen your terminal or File Explorer and run this again.'
        exit 1
    }
}

$extensions = @('.mp4', '.mov', '.mkv', '.avi', '.webm', '.m4v', '.mts', '.m2ts')
$files = @(Get-ChildItem -LiteralPath $inputDir -File | Where-Object {
    $_.Extension.ToLowerInvariant() -in $extensions
})
if ($files.Count -eq 0) {
    Write-Host 'Put your video clips in the originals subfolder, then run this again.'
    exit 0
}

foreach ($file in $files) {
    $out = Join-Path $root ($file.Name + '.under20mb.mp4')
    $tempDir = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $tempDir | Out-Null
    $tempOut = Join-Path $tempDir 'encoded.mp4'
    $log = Join-Path $tempDir 'pass'
    try {
        if (Test-Path -LiteralPath $out) {
            Write-Host "Skipping existing output: $($file.Name)"
            continue
        }
        if ($file.Length -lt 20000000 -and $file.Extension -ieq '.mp4') {
            Copy-Item -LiteralPath $file.FullName -Destination $out
            Write-Host "Already under 20 MB; copied: $($file.Name)" -ForegroundColor Green
            continue
        }
        $durationText = & ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 $file.FullName
        if ($LASTEXITCODE -ne 0) { throw 'Cannot read video duration.' }
        $duration = [double]::Parse(($durationText -join '').Trim(), [Globalization.CultureInfo]::InvariantCulture)
        if ($duration -le 0 -or [double]::IsNaN($duration) -or [double]::IsInfinity($duration)) {
            throw 'Invalid video duration.'
        }
        $bitrate = [math]::Floor((19000000 * 8 / $duration) - 96000)
        if ($bitrate -lt 10000) { throw 'Video is too long for this bitrate budget.' }
        $success = $false
        for ($attempt = 1; $attempt -le 4; $attempt++) {
            Write-Host "Compressing $($file.Name) - attempt $attempt of 4"
            $common = @(
                '-y', '-hide_banner', '-loglevel', 'error',
                '-i', $file.FullName, '-map', '0:v:0',
                '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2',
                '-c:v', 'libx264', '-preset', 'medium',
                '-pix_fmt', 'yuv420p', '-b:v', "$bitrate",
                '-passlogfile', $log
            )
            & ffmpeg @common -pass 1 -an -f null NUL
            if ($LASTEXITCODE -ne 0) { throw 'First encoding pass failed.' }
            & ffmpeg @common -pass 2 -map '0:a:0?' -c:a aac -b:a 96k -ac 2 -movflags +faststart $tempOut
            if ($LASTEXITCODE -ne 0) { throw 'Second encoding pass failed.' }
            if ((Get-Item -LiteralPath $tempOut).Length -lt 20000000) {
                $success = $true
                break
            }
            $bitrate = [math]::Max(1000, [math]::Floor($bitrate * 0.85))
        }
        if (-not $success) { throw 'Could not meet the 20 MB limit after 4 attempts.' }
        Move-Item -LiteralPath $tempOut -Destination $out
        $size = [math]::Round((Get-Item -LiteralPath $out).Length / 1000000, 2)
        Write-Host "Saved: $([IO.Path]::GetFileName($out)) ($size MB)" -ForegroundColor Green
    }
    catch {
        Write-Warning "$($file.Name): $_"
    }
    finally {
        Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
Write-Host 'Finished. Your originals have not been changed.'
