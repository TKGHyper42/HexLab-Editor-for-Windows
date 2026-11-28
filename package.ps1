param([string]$OutputRoot = (Join-Path $PSScriptRoot 'artifacts'))
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$Version = '0.1.0-rc.2'
New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null
$Run = Join-Path $OutputRoot ("HexLab-$Version-" + [Guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $Run | Out-Null
$Run = (Resolve-Path -LiteralPath $Run).Path
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = Join-Path $Run 'temp'
$env:TMP = $env:TEMP
New-Item -ItemType Directory -Path $env:TEMP | Out-Null
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed; package not created' }
python tools/make_icon.py (Join-Path $Run 'hexlab.ico')
if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed' }
python -m PyInstaller --noconfirm --onedir --windowed --name HexLab --icon (Join-Path $Run 'hexlab.ico') --add-data ((Join-Path $Run 'hexlab.ico') + ';.') --version-file (Join-Path $PSScriptRoot 'assets/version.txt') --distpath (Join-Path $Run 'dist') --workpath (Join-Path $Run 'work') --specpath $Run launcher.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
$App = Join-Path $Run 'dist\HexLab'
$Exe = Join-Path $App 'HexLab.exe'
if (!(Test-Path -LiteralPath $Exe)) { throw 'Executable missing' }
$Smoke = Start-Process -FilePath $Exe -ArgumentList '--smoke-test' -PassThru
if (!$Smoke.WaitForExit(30000)) { $Smoke.Kill(); throw 'Smoke test timed out' }
if ($Smoke.ExitCode -ne 0) { throw "Executable smoke test failed: $($Smoke.ExitCode)" }
Copy-Item -LiteralPath README.md,LICENSE,CHANGELOG.md,THIRD_PARTY_NOTICES.md -Destination $App
python tools/collect_notices.py (Join-Path $App 'licenses')
if ($LASTEXITCODE -ne 0) { throw 'License collection failed' }
$Zip = Join-Path $Run "HexLab-$Version-windows-x64.zip"
Compress-Archive -LiteralPath $App -DestinationPath $Zip -CompressionLevel Optimal
$Hash = (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLowerInvariant()
"$Hash  $([IO.Path]::GetFileName($Zip))" | Set-Content -LiteralPath ($Zip + '.sha256') -Encoding ascii
Write-Output "ARTIFACT=$Zip"
Write-Output "SHA256=$Hash"
