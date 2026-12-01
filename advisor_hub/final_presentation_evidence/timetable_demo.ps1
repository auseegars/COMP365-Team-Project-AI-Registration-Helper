param([string]$Python = ".\.venv\Scripts\python.exe")

$ErrorActionPreference = "Stop"
$folder = Join-Path ([System.IO.Path]::GetTempPath()) ("aggies-timetable-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $folder | Out-Null
$reference = Join-Path $folder "reference.json"
$proposed = Join-Path $folder "proposed.json"
$loads = Join-Path $folder "loads.json"
$first = @{crn="1"; course="COMP 163"; meetings=@(@{days="MWF"; start="09:00"; end="10:00"})}
$overlap = @{crn="2"; course="MATH 131"; meetings=@(@{days="MWF"; start="09:00"; end="10:00"})}
$later = @{crn="2"; course="MATH 131"; meetings=@(@{days="MWF"; start="10:00"; end="11:00"})}
try {
    @{term="Synthetic two-section demo"; synthetic=$true; sections=@($first, $overlap)} |
        ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $reference -Encoding ascii
    @{term="Synthetic two-section demo"; synthetic=$true; sections=@($first, $later)} |
        ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $proposed -Encoding ascii
    '[["COMP 163","MATH 131"],["COMP 163","MATH 131"]]' |
        Set-Content -LiteralPath $loads -Encoding ascii
    & $Python -m src.schedule.timetable_report $reference $proposed $loads
    if ($LASTEXITCODE) { throw "Timetable report failed with exit code $LASTEXITCODE." }
}
finally {
    foreach ($path in @($reference, $proposed, $loads)) {
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
    }
    Remove-Item -LiteralPath $folder
}
