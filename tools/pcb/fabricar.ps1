# DDS-01 — gera os arquivos para fabricar a PCB (Gerber + furacao) e as imagens da placa.
#   powershell -ExecutionPolicy Bypass -File tools\pcb\fabricar.ps1
$ErrorActionPreference = "Stop"
$cli = "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\kicad-cli.exe"
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$pcb = Join-Path $aqui "kicad\dds01_hat.kicad_pcb"
$fab = Join-Path $aqui "fabricacao"
$ger = Join-Path $fab "gerber"
New-Item -ItemType Directory -Force $ger | Out-Null
Get-ChildItem $ger | Remove-Item -Force

& $cli pcb drc --format json --severity-all --units mm --output (Join-Path $fab "drc.json") $pcb | Out-Null
$drc = Get-Content (Join-Path $fab "drc.json") -Raw | ConvertFrom-Json
"[info] DRC: $($drc.violations.Count) violacoes, $($drc.unconnected_items.Count) ligacoes faltando"
if ($drc.violations.Count -or $drc.unconnected_items.Count) { throw "DRC com problemas: veja fabricacao\drc.json" }

& $cli pcb export gerbers --output $ger --layers "F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" $pcb | Out-Null
& $cli pcb export drill --output $ger --format excellon --excellon-separate-th $pcb | Out-Null
$n = (Get-ChildItem $ger).Count
if ($n -lt 8) { throw "faltam arquivos Gerber ($n gerados)" }
$zip = Join-Path $fab "dds01_hat_gerber.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "$ger\*" -DestinationPath $zip
"[ok] Gerber + furacao: $zip"

foreach ($lado in "top", "bottom") {
    & $cli pcb render --side $lado --width 1600 --height 1400 --quality high --background opaque `
        --output (Join-Path $fab "placa_$lado.png") $pcb | Out-Null
}
& $cli pcb export svg --layers "F.Cu,F.Silkscreen,Edge.Cuts" --mode-single --fit-page-to-board --exclude-drawing-sheet `
    --output (Join-Path $fab "molde_1para1.svg") $pcb | Out-Null
"[ok] imagens em $fab"
