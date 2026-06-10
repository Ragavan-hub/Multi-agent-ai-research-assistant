$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$projectRoot = $PSScriptRoot
$venvPath = Join-Path $projectRoot ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$requirementsFile = Join-Path $projectRoot "requirements.txt"
$scriptFile = Join-Path $projectRoot "local_crewai_market_report.py"
$ollamaUrl = "http://localhost:11434/api/tags"
$modelName = "llama3.1"

function Write-Log {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Message
    )

    Write-Host "[SETUP] $Message"
}

function Test-OllamaEndpoint {
    try {
        Invoke-RestMethod -Uri $ollamaUrl -Method Get -TimeoutSec 3 | Out-Null
        return $true
    }
    catch {
        return $false
    }
}

function Get-PythonVersion {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Command,
        [string]$Args = ''
    )

    $argList = @()
    if ($Args) {
        $argList += $Args
    }
    $argList += '--version'

    $output = & $Command @argList 2>&1
    if ($LASTEXITCODE -ne 0) {
        return $null
    }

    if ($output -match 'Python\s+(\d+\.\d+\.\d+)') {
        return $Matches[1]
    }

    return $null
}

function Is-CompatiblePythonVersion {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Version
    )

    return $Version -match '^3\.(12|13)\.'
}

function Get-PreferredPythonCommand {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($tag in @('3.12', '3.13')) {
            try {
                $version = Get-PythonVersion -Command 'py' -Args "-$tag"
                if ($version) {
                    return @{ Exe = 'py'; Args = "-$tag" }
                }
            }
            catch { }
        }
    }

    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @{ Exe = 'python'; Args = '' }
    }

    throw "Python is not installed or not available on PATH."
}

Write-Log "Project root: $projectRoot"

$pythonSelection = Get-PreferredPythonCommand
$pythonCommand = $pythonSelection.Exe
$pythonArgs = $pythonSelection.Args
$pythonVersion = Get-PythonVersion -Command $pythonCommand -Args $pythonArgs

if (-not $pythonVersion) {
    throw "Unable to determine Python version for command '$pythonCommand $pythonArgs'."
}

if (-not (Is-CompatiblePythonVersion -Version $pythonVersion)) {
    throw "Python $pythonVersion is not compatible with this project. Use Python 3.12 or 3.13."
}

Write-Log "Using Python command: $pythonCommand $pythonArgs ($pythonVersion)"

if (-not (Test-Path -LiteralPath $requirementsFile)) {
    throw "Could not find requirements file at $requirementsFile"
}

if (-not (Test-Path -LiteralPath $scriptFile)) {
    throw "Could not find target script at $scriptFile"
}

$venvPythonVersion = $null
if (Test-Path -LiteralPath $venvPython) {
    try {
        $venvPythonVersion = Get-PythonVersion -Command $venvPython
    }
    catch {
        $venvPythonVersion = $null
    }
}

if (-not $venvPythonVersion -or -not (Is-CompatiblePythonVersion -Version $venvPythonVersion)) {
    if ($venvPythonVersion) {
        Write-Log "Existing .venv uses Python $venvPythonVersion, recreating with compatible interpreter"
        Remove-Item -Recurse -Force $venvPath
    }

    Write-Log "Creating virtual environment in .venv"
    $venvArgs = @()
    if ($pythonArgs) { $venvArgs += $pythonArgs }
    $venvArgs += '-m'
    $venvArgs += 'venv'
    $venvArgs += $venvPath
    & $pythonCommand @venvArgs
}
else {
    Write-Log "Reusing existing virtual environment"
}

Write-Log "Installing Python dependencies from requirements.txt"
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -r $requirementsFile

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    throw "Ollama is not installed or not available on PATH. Install Ollama, then rerun this script."
}

if (-not (Test-OllamaEndpoint)) {
    Write-Log "Ollama is not responding on localhost:11434. Starting ollama serve in the background."
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden | Out-Null

    $maxAttempts = 15
    for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
        Start-Sleep -Seconds 2
        if (Test-OllamaEndpoint) {
            Write-Log "Ollama is now reachable"
            break
        }

        if ($attempt -eq $maxAttempts) {
            throw "Ollama did not become available at http://localhost:11434 after waiting."
        }
    }
}
else {
    Write-Log "Ollama is already running"
}

Write-Log "Ensuring local model '$modelName' is available"
ollama pull $modelName

Write-Log "Launching CrewAI workflow"
& $venvPython $scriptFile

Write-Log "Workflow finished successfully"
