# Atelier 9 (suite) - Docker + envoi des corrections sur GitHub
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$R = "results\atelier9"
New-Item -ItemType Directory -Force -Path $R | Out-Null
$py = ".\.venv\Scripts\python.exe"

function Step($titre) { Write-Host ""; Write-Host "===== $titre =====" -ForegroundColor White }
function Run($commande, $fichier) {
    cmd /c "$commande > `"$R\$fichier`" 2>&1"
    $code = $LASTEXITCODE
    Add-Content -Path "$R\codes_retour_docker.txt" -Value "$fichier : $code" -Encoding UTF8
    Get-Content "$R\$fichier" -Encoding UTF8 | Select-Object -Last 6 | ForEach-Object { Write-Host "  $_" }
    return $code
}
Remove-Item "$R\codes_retour_docker.txt" -ErrorAction SilentlyContinue

if (Test-Path "ci.yml") {
    New-Item -ItemType Directory -Force -Path ".github\workflows" | Out-Null
    Move-Item -Path "ci.yml" -Destination ".github\workflows\ci.yml" -Force
    Write-Host "  place : ci.yml corrige -> .github\workflows\ci.yml"
}

Step "1/3 Docker : construction de l'image housepriceai:1.0"
cmd /c "docker info > nul 2>&1"
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Docker Desktop n'est pas demarre : lancez-le puis relancez ce script."
} else {
    # Le reseau de Docker Desktop coupe les telechargements de pip : on telecharge les paquets
    # Linux avec le reseau du PC, puis on construit l'image sans reseau (Dockerfile.local).
    Write-Host "  Telechargement des paquets Linux (Python 3.12) dans wheelhouse\ ..."
    Run "$py -m pip download -r requirements-api.txt --only-binary=:all: --python-version 3.12 --implementation cp --platform manylinux_2_28_x86_64 --platform manylinux_2_27_x86_64 --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 -d wheelhouse" "pip_download_wheelhouse.txt" | Out-Null
    Run "docker build -f Dockerfile.local -t housepriceai:1.0 ." "docker_build.txt" | Out-Null

    Step "2/3 Docker : lancement du conteneur et smoke test (port 8001)"
    cmd /c "docker rm -f housepriceai-test > nul 2>&1"
    $models = (Resolve-Path "models").Path
    Run "docker run -d --name housepriceai-test -p 8001:8000 -v `"${models}:/app/models:ro`" housepriceai:1.0" "docker_run.txt" | Out-Null
    Run "$py scripts\smoke_api.py http://127.0.0.1:8001 $R\docker_smoke.json" "docker_smoke_console.txt" | Out-Null
    Run "docker images housepriceai" "docker_images.txt" | Out-Null
    Run "docker ps -a --filter name=housepriceai-test" "docker_ps.txt" | Out-Null
    Run "docker logs housepriceai-test" "docker_logs.txt" | Out-Null
    cmd /c "docker rm -f housepriceai-test > nul 2>&1"
}

Step "3/3 Git : commit des corrections et envoi sur GitHub"
git add -A
git commit -q -m "Atelier 9 : Dockerfile.local (installation hors ligne) et resultats Docker"
git push
Add-Content -Path "$R\codes_retour_docker.txt" -Value "git_push : $LASTEXITCODE" -Encoding UTF8
Run "git log --oneline -n 8" "git_log.txt" | Out-Null

Step "TERMINE : ecrivez 'termine' a Claude"
