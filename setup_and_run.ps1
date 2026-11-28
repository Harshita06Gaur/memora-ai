$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host ""
Write-Host "========== MEMORA AI - FIRST RUN ==========" -ForegroundColor Cyan

$pythonMode = $null
try {
    Get-Command py -ErrorAction Stop | Out-Null
    & py -3.11 --version *> $null
    if ($LASTEXITCODE -eq 0) { $pythonMode = "launcher" }
} catch {}
if (-not $pythonMode) {
    try {
        Get-Command python -ErrorAction Stop | Out-Null
        $v = & python --version 2>&1
        if ($v -match "Python 3\.(1[0-9]|[2-9][0-9])") { $pythonMode = "python" }
    } catch {}
}
if (-not $pythonMode) {
    Write-Host "Python 3.11 was not found." -ForegroundColor Red
    Write-Host "Install Python 3.11 from https://www.python.org/downloads/ and select 'Add Python to PATH'."
    exit 1
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating the project environment..."
    if ($pythonMode -eq "launcher") { & py -3.11 -m venv .venv }
    else { & python -m venv .venv }
    if ($LASTEXITCODE -ne 0) { throw "Virtual environment creation failed." }
}
$vp = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

Write-Host "Installing required packages. This may take several minutes..."
& $vp -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
& $vp -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }

$envFile = Join-Path $PSScriptRoot ".env"
$key = $null
if (Test-Path $envFile) {
    $line = Get-Content $envFile | Where-Object { $_ -match '^\s*GROQ_API_KEY\s*=' } | Select-Object -First 1
    if ($line) { $key = ($line -split '=', 2)[1].Trim() }
}
if (-not $key -or $key -eq "put_your_groq_api_key_here") {
    Write-Host ""
    Write-Host "Get your free Groq API key at https://console.groq.com/keys" -ForegroundColor Yellow
    $secure = Read-Host "Paste your Groq API key (input is hidden)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try { $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
    if ([string]::IsNullOrWhiteSpace($key)) { throw "No API key entered. Run this setup again when you have one." }
    @("GROQ_API_KEY=$key", "GROQ_MODEL=qwen/qwen3.8-27b") | Set-Content -Path $envFile -Encoding UTF8
    $key = $null
} else {
    Write-Host "Existing API key configuration found."
}

Write-Host "Starting MEMORA AI..." -ForegroundColor Green
& $vp -m streamlit run app.py
if ($LASTEXITCODE -ne 0) { throw "Streamlit exited with an error." }
