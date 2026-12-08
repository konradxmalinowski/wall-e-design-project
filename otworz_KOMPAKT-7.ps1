<#
  KOMPAKT-7 - otwiera Master Blueprint (PDF) i model 3D w AutoCAD.
  Gdy AutoCAD-a nie ma: otwiera stronę wersji próbnej Autodesk i proponuje darmowy FreeCAD.
  Uruchomienie (z katalogu projektu):
    powershell -ExecutionPolicy Bypass -File .\otworz_KOMPAKT-7.ps1
#>
$ErrorActionPreference = "Stop"
$root = if ($PSScriptRoot) { $PSScriptRoot } else { Get-Location }

function Find-File($name) {
    $f = Get-ChildItem -Path $root -Recurse -Filter $name -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $f) { throw "Nie znaleziono $name w $root" }
    return $f.FullName
}

$pdf  = Find-File "KOMPAKT-7_MASTER_A1.pdf"
$step = Find-File "KOMPAKT-7.step"
$fcstd = Find-File "KOMPAKT-7.FCStd"

# 1. PDF w domyślnej przeglądarce
Write-Host "Otwieram blueprint: $pdf"
Start-Process $pdf

# 2. Szukanie AutoCAD-a (pełna wersja, nie LT - LT nie importuje brył 3D)
function Find-AutoCAD {
    $c = @()
    foreach ($base in @("$env:ProgramFiles\Autodesk", "${env:ProgramFiles(x86)}\Autodesk")) {
        if (Test-Path $base) {
            $c += Get-ChildItem -Path $base -Directory -Filter "AutoCAD 20*" -ErrorAction SilentlyContinue |
                  ForEach-Object { Join-Path $_.FullName "acad.exe" } | Where-Object { Test-Path $_ }
        }
    }
    $reg = Get-ItemProperty "HKLM:\SOFTWARE\Autodesk\AutoCAD\*\*" -ErrorAction SilentlyContinue |
           Where-Object { $_.AcadLocation } | ForEach-Object { Join-Path $_.AcadLocation "acad.exe" } | Where-Object { Test-Path $_ }
    $c += $reg
    return $c | Sort-Object -Descending | Select-Object -First 1
}

$acad = Find-AutoCAD
if ($acad) {
    Write-Host "Znaleziono AutoCAD: $acad"
    # skrypt AutoCAD: import STEP, widok izometryczny, styl cieniowany
    $scr = Join-Path $env:TEMP "kompakt7_import.scr"
    @(
        "FILEDIA 0",
        "_IMPORT `"$step`"",
        "_-VIEW _SEISO",
        "_VSCURRENT _SHADED",
        "_ZOOM _E",
        "FILEDIA 1"
    ) | Set-Content -Path $scr -Encoding Default
    Write-Host "Uruchamiam AutoCAD i importuję model (STEP, 605 brył - import może potrwać 1-3 min)..."
    Start-Process -FilePath $acad -ArgumentList "/nologo", "/b", "`"$scr`""
    return
}

# 3. Brak AutoCAD-a
Write-Host ""
Write-Host "AutoCAD nie jest zainstalowany." -ForegroundColor Yellow
Write-Host "AutoCAD to program płatny - instalacji nie da się wykonać automatycznie (wymaga konta Autodesk)."
Write-Host "Otwieram stronę 30-dniowej wersji próbnej. Po instalacji uruchom ten skrypt ponownie."
Start-Process "https://www.autodesk.com/products/autocad/free-trial"

$ans = Read-Host "Czy w międzyczasie zainstalować darmowy FreeCAD i otworzyć w nim model? [T/n]"
if ($ans -match "^(n|nie)$") { return }

function Find-FreeCAD {
    $c = @()
    foreach ($base in @($env:ProgramFiles, "$env:LOCALAPPDATA\Programs")) {
        if (Test-Path $base) {
            $c += Get-ChildItem -Path $base -Directory -Filter "FreeCAD*" -ErrorAction SilentlyContinue |
                  ForEach-Object { Join-Path $_.FullName "bin\FreeCAD.exe" } | Where-Object { Test-Path $_ }
        }
    }
    return $c | Sort-Object -Descending | Select-Object -First 1
}

$fc = Find-FreeCAD
if (-not $fc) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw "Brak winget - zainstaluj FreeCAD ręcznie z https://www.freecad.org" }
    Write-Host "Instaluję FreeCAD przez winget..."
    winget install --id FreeCAD.FreeCAD -e --accept-source-agreements --accept-package-agreements
    $fc = Find-FreeCAD
    if (-not $fc) { throw "FreeCAD zainstalowany, ale nie znaleziono FreeCAD.exe - otwórz $fcstd ręcznie." }
}
Write-Host "Otwieram model w FreeCAD: $fcstd"
Start-Process -FilePath $fc -ArgumentList "`"$fcstd`""