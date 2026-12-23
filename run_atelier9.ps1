# Atelier 9 - execute tous les controles et enregistre les resultats dans results\atelier9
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
    # Lance une commande, enregistre sa sortie (UTF-8) et son code de retour
    cmd /c "$commande > `"$R\$fichier`" 2>&1"
    $code = $LASTEXITCODE
    Add-Content -Path "$R\codes_retour.txt" -Value "$fichier : $code" -Encoding UTF8
    Get-Content "$R\$fichier" -Encoding UTF8 | Select-Object -Last 6 | ForEach-Object { Write-Host "  $_" }
    return $code
}
Remove-Item "$R\codes_retour.txt" -ErrorAction SilentlyContinue

Step "0/8 Mise de cote des fichiers de la premiere version (remplaces par le pack officiel)"
$ancien = "_anciens_fichiers_atelier9"
foreach ($f in @("app\predict.py", "app\evaluation_set.json", "pyproject.toml", "tests\__init__.py", "tests\test_neighborhood.py")) {
    if (Test-Path $f) {
        $dest = Join-Path $ancien (Split-Path $f -Parent)
        New-Item -ItemType Directory -Force -Path $dest | Out-Null
        Move-Item -Path $f -Destination $dest -Force
        Write-Host "  deplace : $f -> $ancien"
    }
}

# Le workflow GitHub Actions est livre a la racine (ci.yml) : on le place dans .github\workflows
if (Test-Path "ci.yml") {
    New-Item -ItemType Directory -Force -Path ".github\workflows" | Out-Null
    Move-Item -Path "ci.yml" -Destination ".github\workflows\ci.yml" -Force
    Write-Host "  place : ci.yml -> .github\workflows\ci.yml"
}

Step "1/8 Versions des outils"
Run "(echo PS^> python --version & $py --version & echo PS^> ollama list & ollama list & echo PS^> git --version & git --version & echo PS^> docker --version & docker --version)" "versions.txt" | Out-Null

Step "2/8 Installation de pytest, ruff, fastapi, uvicorn, httpx"
Run "$py -m pip install pytest ruff fastapi uvicorn httpx" "pip_install.txt" | Out-Null

Step "3/8 Ruff (qualite du code)"
Run "$py -m ruff check app tests" "ruff.txt" | Out-Null

Step "4/8 Pytest (faux LLM, sans Ollama)"
Run "$py -m pytest -v" "pytest.txt" | Out-Null

Step "5/8 Evaluation du vrai LLM sur eval\messages.jsonl (8 messages, quelques minutes)"
Run "$py -m app.evaluate" "evaluation_console.txt" | Out-Null
Copy-Item "metrics\eval.json" "$R\eval.json" -ErrorAction SilentlyContinue

Step "6/8 API FastAPI : smoke test avec uvicorn"
$api = Start-Process -FilePath $py -ArgumentList "-m uvicorn app.api:app --port 8000" -PassThru -NoNewWindow `
    -RedirectStandardOutput "$R\uvicorn_out.txt" -RedirectStandardError "$R\uvicorn_log.txt"
Run "$py scripts\smoke_api.py http://127.0.0.1:8000 $R\api_smoke.json" "api_smoke_console.txt" | Out-Null
Stop-Process -Id $api.Id -Force -ErrorAction SilentlyContinue

Step "7/8 Docker : construction de l'image et smoke test du conteneur"
cmd /c "docker info > nul 2>&1"
if ($LASTEXITCODE -ne 0) {
    "Docker n'est pas disponible (non installe ou Docker Desktop non demarre)." | Out-File "$R\docker_absent.txt" -Encoding UTF8
    Write-Host "  Docker n'est pas disponible : etape ignoree."
} else {
    Run "docker build -t housepriceai:1.0 ." "docker_build.txt" | Out-Null
    cmd /c "docker rm -f housepriceai-test > nul 2>&1"
    $models = (Resolve-Path "models").Path
    Run "docker run -d --name housepriceai-test -p 8001:8000 -v `"${models}:/app/models:ro`" housepriceai:1.0" "docker_run.txt" | Out-Null
    Run "$py scripts\smoke_api.py http://127.0.0.1:8001 $R\docker_smoke.json" "docker_smoke_console.txt" | Out-Null
    Run "docker images housepriceai" "docker_images.txt" | Out-Null
    Run "docker ps -a --filter name=housepriceai-test" "docker_ps.txt" | Out-Null
    Run "docker logs housepriceai-test" "docker_logs.txt" | Out-Null
    cmd /c "docker rm -f housepriceai-test > nul 2>&1"
}

Step "8/8 Git : commit et envoi sur GitHub (declenche GitHub Actions)"
if (-not (git config user.email)) {
    git config user.name "basmaagar"
    git config user.email "basmaagar@users.noreply.github.com"
}
git add -A
git commit -q -m "Atelier 9 : tests avec faux LLM, evaluation, regle des quartiers, API FastAPI, Docker, CI"
git branch -M main
git remote remove origin 2>$null
git remote add origin https://github.com/basmaagar/HousePrice_AI.git
Write-Host "  Envoi vers https://github.com/basmaagar/HousePrice_AI (une fenetre de connexion GitHub peut s'ouvrir)"
git push -u origin main
Add-Content -Path "$R\codes_retour.txt" -Value "git_push : $LASTEXITCODE" -Encoding UTF8
Run "git log --oneline -n 8" "git_log.txt" | Out-Null
Run "git remote -v" "git_remote.txt" | Out-Null

Step "TERMINE : resultats dans $R"
Write-Host ""
Write-Host "L'API reste ouverte pour les captures : http://127.0.0.1:8000/docs"
Write-Host "Laissez cette fenetre ouverte et ecrivez 'termine' a Claude."
Write-Host "(Ctrl+C pour arreter l'API quand Claude a fini.)"
Write-Host ""
& $py -m uvicorn app.api:app --port 8000
