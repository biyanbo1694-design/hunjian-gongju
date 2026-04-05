param(
    [string]$PythonExe = "python"
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$distDir = Join-Path $projectRoot "dist"
$releaseName = [string]([char]0x9AD8) + [char]0x6D01
$readmeName = [string]([char]0x4F7F) + [char]0x7528 + [char]0x8BF4 + [char]0x660E + ".txt"
$releaseDir = Join-Path $distDir $releaseName
$assetSource = Join-Path $projectRoot "src\\storyboard_mix_lite\\ui\\assets"
$iconPath = Join-Path $assetSource "gaojie.ico"
$userGuideSource = Join-Path $projectRoot "docs\\USER_GUIDE.txt"
$shortcutSource = Join-Path $projectRoot "scripts\\CreateDesktopShortcut.cmd"

Write-Host "Preparing portable build..."
if (Test-Path $releaseDir) {
    Remove-Item $releaseDir -Recurse -Force
}

& $PythonExe -m PyInstaller `
    --noconfirm `
    --clean `
    --onedir `
    --windowed `
    --name $releaseName `
    --paths (Join-Path $projectRoot "src") `
    --icon $iconPath `
    --add-data "$assetSource;storyboard_mix_lite/ui/assets" `
    "src\storyboard_mix_lite\__main__.py"

if (!(Test-Path $releaseDir)) {
    throw "Build failed: missing release folder $releaseDir"
}

$bundledTransitionPreviewDir = Join-Path $releaseDir "_internal\\storyboard_mix_lite\\ui\\assets\\transitions"
if (Test-Path $bundledTransitionPreviewDir) {
    Remove-Item $bundledTransitionPreviewDir -Recurse -Force
}

$portableWorkspace = Join-Path $releaseDir "workspace"
New-Item -ItemType Directory -Path $portableWorkspace -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $portableWorkspace "config") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $portableWorkspace "exports") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $portableWorkspace "storyboards") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $portableWorkspace "temp") -Force | Out-Null

$ffmpegSource = Join-Path $projectRoot "ffmpeg"
if (Test-Path $ffmpegSource) {
    Write-Host "Copying local ffmpeg tools..."
    $ffmpegTarget = Join-Path $releaseDir "ffmpeg"
    if (Test-Path $ffmpegTarget) {
        Remove-Item $ffmpegTarget -Recurse -Force
    }
    New-Item -ItemType Directory -Path $ffmpegTarget -Force | Out-Null
    Copy-Item (Join-Path $ffmpegSource "*") -Destination $ffmpegTarget -Recurse -Force
} else {
    Write-Warning "Project-root ffmpeg folder not found. Release will rely on ffmpeg/ffprobe from system PATH."
}

$readmeSource = $userGuideSource
if (Test-Path $readmeSource) {
    Copy-Item $readmeSource -Destination (Join-Path $releaseDir $readmeName) -Force
}

if (Test-Path $shortcutSource) {
    Copy-Item $shortcutSource -Destination (Join-Path $releaseDir "Create Desktop Shortcut.cmd") -Force
}

Write-Host ""
Write-Host "Portable package ready: $releaseDir"
Write-Host "Launch by double-clicking: $(Join-Path $releaseDir "$releaseName.exe")"
