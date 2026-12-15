# setup.ps1 – jednorazová príprava projektu (Windows / PowerShell)
#   1. virtuálne prostredie + balíky
#   2. modely v Ollame (LLM + embeddingy)
#   3. indexovanie PDF do ChromaDB
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$llm = if ($env:RAG_LLM_MODEL) { $env:RAG_LLM_MODEL } else { "qwen2.5:7b" }
$emb = if ($env:RAG_EMBED_MODEL) { $env:RAG_EMBED_MODEL } else { "bge-m3" }

if (-not (Test-Path ".venv")) {
    Write-Host "== Vytváram virtuálne prostredie .venv" -ForegroundColor Cyan
    python -m venv .venv
}
Write-Host "== Inštalujem Python balíky" -ForegroundColor Cyan
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

$ollama = (Get-Command ollama -ErrorAction SilentlyContinue).Source
if (-not $ollama) { $ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" }
if (-not (Test-Path $ollama)) {
    Write-Host "Ollama nie je nainštalovaná. Nainštaluj ju: winget install Ollama.Ollama (alebo https://ollama.com)" -ForegroundColor Red
    exit 1
}
Write-Host "== Sťahujem modely $llm a $emb" -ForegroundColor Cyan
& $ollama pull $llm
& $ollama pull $emb

Write-Host "== Indexujem PDF z data\pdf" -ForegroundColor Cyan
& .\.venv\Scripts\python.exe src\ingest.py

Write-Host "Hotovo. Aplikáciu spustíš príkazom: powershell -ExecutionPolicy Bypass -File .\run.ps1" -ForegroundColor Green
