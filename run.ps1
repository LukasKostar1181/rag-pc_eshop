# run.ps1 – spustí Ollamu (ak nebeží) a Streamlit aplikáciu (http://localhost:8501)
Set-Location $PSScriptRoot
if (-not (Test-Path "db\chroma")) {
    Write-Host "Index neexistuje – najprv spusti .\setup.ps1" -ForegroundColor Red
    exit 1
}

function Test-Ollama {
    # 127.0.0.1 a nie localhost: localhost sa najprv skúša cez IPv6 (::1), kde Ollama nepočúva -> ~2 s oneskorenie
    try { Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:11434/api/version" -TimeoutSec 5 | Out-Null; return $true }
    catch { return $false }
}

if (-not (Test-Ollama)) {
    $ollama = (Get-Command ollama -ErrorAction SilentlyContinue).Source
    if (-not $ollama) { $ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" }
    if (-not (Test-Path $ollama)) {
        Write-Host "Ollama nie je nainštalovaná (winget install Ollama.Ollama)." -ForegroundColor Red
        exit 1
    }
    Write-Host "Spúšťam Ollamu…" -ForegroundColor Cyan
    Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden
    for ($i = 0; $i -lt 30 -and -not (Test-Ollama); $i++) { Start-Sleep -Seconds 1 }
    if (-not (Test-Ollama)) { Write-Host "Ollama sa nepodarilo spustiť." -ForegroundColor Red; exit 1 }
}
Write-Host "Ollama beží. Spúšťam aplikáciu na http://localhost:8501 (ukončíš ju Ctrl+C)" -ForegroundColor Green
# prehliadač otvoríme sami, keď server naštartuje (Streamlit beží headless – bez otázky na e-mail)
Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoProfile", "-Command", @'
for ($i = 0; $i -lt 60; $i++) {
  try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8501 -TimeoutSec 2 | Out-Null; Start-Process http://localhost:8501; break }
  catch { Start-Sleep 1 }
}
'@
& .\.venv\Scripts\python.exe -m streamlit run src\app.py
