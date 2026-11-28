param(
    [string]$OutputRoot = (Join-Path $PSScriptRoot 'artifacts'),
    [string]$PythonExe = 'python'
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$Version = '0.1.0-rc.2'

# Python 3.14 with Tcl/Tk 9 uses a zipfs layout that the pinned
# PyInstaller version did not package successfully in local testing.
& $PythonExe -c "import sys, tkinter; assert sys.version_info[:2] in ((3,12),(3,13)), 'Use Python 3.12 or 3.13'; assert tkinter.TkVersion == 8.6, 'Use Tk 8.6'; assert sys.maxsize > 2**32, 'Use x64 Python'; print(sys.version, 'Tk', tkinter.TkVersion)"
if ($LASTEXITCODE -ne 0) { throw 'Incompatible build environment' }

New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null
$Run = Join-Path $OutputRoot ("HexLab-$Version-" + [Guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $Run | Out-Null
$Run = (Resolve-Path -LiteralPath $Run).Path
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = Join-Path $Run 'temp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Path $env:TEMP | Out-Null

$env:HEXLAB_GUI_TESTS = '1'
& $PythonExe -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed; package not created' }
$Icon = Join-Path $Run 'hexlab.ico'
& $PythonExe tools/make_icon.py $Icon
if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed' }
& $PythonExe -m PyInstaller --noconfirm --onefile --windowed --name HexLab --icon $Icon --add-data ($Icon + ';.') --version-file (Join-Path $PSScriptRoot 'assets/version.txt') --distpath (Join-Path $Run 'dist') --workpath (Join-Path $Run 'work') --specpath $Run (Join-Path $PSScriptRoot 'launcher.py')
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }

$App = Join-Path $Run 'dist'
$Exe = Join-Path $App 'HexLab.exe'
if (!(Test-Path -LiteralPath $Exe -PathType Leaf)) { throw 'Executable missing' }
$Smoke = Start-Process -FilePath $Exe -ArgumentList '--smoke-test' -PassThru
if (!$Smoke.WaitForExit(60000)) { $Smoke.Kill(); throw 'Smoke test timed out' }
if ($Smoke.ExitCode -ne 0) { throw "Executable smoke test failed: $($Smoke.ExitCode)" }
Add-Type -AssemblyName System.Drawing
$EmbeddedIcon = [System.Drawing.Icon]::ExtractAssociatedIcon($Exe)
if ($null -eq $EmbeddedIcon) { throw 'Executable icon missing' }
$EmbeddedIcon.Dispose()
$File = Get-Item -LiteralPath $Exe
if ($File.VersionInfo.ProductVersion -ne $Version) { throw 'Executable version metadata mismatch' }

Copy-Item -LiteralPath README.md,LICENSE,CHANGELOG.md,THIRD_PARTY_NOTICES.md -Destination $App
& $PythonExe tools/collect_notices.py (Join-Path $App 'licenses')
if ($LASTEXITCODE -ne 0) { throw 'License collection failed' }
$Zip = Join-Path $Run "HexLab-$Version-windows-x64.zip"
Compress-Archive -LiteralPath $App -DestinationPath $Zip -CompressionLevel Optimal
$Hash = (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLowerInvariant()
"$Hash  $([IO.Path]::GetFileName($Zip))" | Set-Content -LiteralPath ($Zip + '.sha256') -Encoding ascii
Write-Output "ARTIFACT=$Zip"
Write-Output "SHA256=$Hash"
Write-Output "EXE_BYTES=$($File.Length)"
if ($env:GITHUB_STEP_SUMMARY) {
    @("## HexLab package", "Version: $Version", "Executable bytes: $($File.Length)", "Packaged executable smoke test: passed", "ZIP SHA-256: $Hash") | Add-Content -LiteralPath $env:GITHUB_STEP_SUMMARY -Encoding UTF8
}
