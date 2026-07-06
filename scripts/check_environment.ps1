$ErrorActionPreference = "Continue"

Write-Host "Checking local Medicare Big Data environment..."

Write-Host "`nPython:"
$projectPython = ".\.venv\Scripts\python.exe"
if (Test-Path $projectPython) {
    & $projectPython --version
} else {
    python --version
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Python was not found on PATH."
    }
}

Write-Host "`nJava:"
$jdk = Get-ChildItem "C:\Program Files\Eclipse Adoptium" -Directory -Filter "jdk-17*" -ErrorAction SilentlyContinue | Select-Object -First 1
if (Get-Command java -ErrorAction SilentlyContinue) {
    java -version
} elseif ($jdk) {
    Write-Host "Java found but not on current PATH: $($jdk.FullName)"
} else {
    Write-Host "Java was not found on PATH. Install JDK 17 and set JAVA_HOME."
}

Write-Host "`nPython packages:"
if (Test-Path $projectPython) {
    & $projectPython -c "import importlib.util; mods=['pyspark','pandas','numpy']; print({m: bool(importlib.util.find_spec(m)) for m in mods})"
} else {
    python -c "import importlib.util; mods=['pyspark','pandas','numpy']; print({m: bool(importlib.util.find_spec(m)) for m in mods})"
}

Write-Host "`nExpected input files:"
Get-ChildItem -Path ".\Data" -File | Select-Object Name, Length

Write-Host "`nDone."
