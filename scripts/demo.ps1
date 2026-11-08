# Demonstration reelle des trois cibles de l'agent QA.
$ErrorActionPreference = "Stop"

function Get-PortLibre {
    $ecoute = [System.Net.Sockets.TcpListener]::new(
        [System.Net.IPAddress]::Loopback, 0
    )
    $ecoute.Start()
    $port = ([System.Net.IPEndPoint]$ecoute.LocalEndpoint).Port
    $ecoute.Stop()
    return $port
}

function Get-ProcessusDemo {
    Get-CimInstance Win32_Process |
        Where-Object {
            $_.Name -match '^(python|pythonw|uvicorn|streamlit|chrome|chromium)(\.exe)?$'
        } |
        Select-Object -ExpandProperty ProcessId
}

function Attendre-Url {
    param([string]$Url, [System.Diagnostics.Process]$Processus, [int]$TimeoutS = 90)
    $limite = (Get-Date).AddSeconds($TimeoutS)
    while ((Get-Date) -lt $limite) {
        if ($Processus.HasExited) {
            throw "Processus termine avant que $Url soit disponible (code $($Processus.ExitCode))."
        }
        try {
            $reponse = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
            if ($reponse.StatusCode -eq 200) {
                return
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    throw "$Url indisponible apres $TimeoutS s."
}

function Arreter-Arbre {
    param([System.Diagnostics.Process]$Processus)
    if ($null -eq $Processus -or $Processus.HasExited) {
        return
    }
    & taskkill.exe /PID $Processus.Id /T /F | Out-Null
    try {
        $Processus.WaitForExit(10000) | Out-Null
    } catch {
    }
}

$Racine = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PythonAgent = Join-Path $Racine ".venv\Scripts\python.exe"
$AgentQa = Join-Path $Racine ".venv\Scripts\agent-qa.exe"
$CibleSentiment = if ($env:SENTIMENT_APP_DIR) {
    $env:SENTIMENT_APP_DIR
} else {
    "C:\Users\user\Desktop\dev_ia\Tp1\Tp1\sentiment-app (2)\sentiment-app"
}
$PythonCible = Join-Path $CibleSentiment ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $PythonAgent)) {
    throw "Python de l'agent introuvable : $PythonAgent"
}
if (-not (Test-Path -LiteralPath $AgentQa)) {
    throw "Commande agent-qa introuvable : $AgentQa"
}
if (-not (Test-Path -LiteralPath $PythonCible)) {
    throw "Python de la cible locale introuvable : $PythonCible"
}

$DossierRapports = Join-Path $Racine "reports\demo"
$DossierLogs = Join-Path $Racine "reports\logs"
$DossierCaptures = Join-Path $Racine "docs\captures"
New-Item -ItemType Directory -Force -Path $DossierRapports | Out-Null
New-Item -ItemType Directory -Force -Path $DossierLogs | Out-Null

$ApiPort = Get-PortLibre
$UiPort = Get-PortLibre
$ApiUrl = "http://127.0.0.1:$ApiPort"
$UiUrl = "http://127.0.0.1:$UiPort"

$ProcessusApi = $null
$ProcessusUi = $null
$AncienApiUrl = $env:API_URL
$AncienSauceUser = $env:SAUCE_USER
$AncienSaucePassword = $env:SAUCE_PASSWORD
$ProcessusAvant = @(Get-ProcessusDemo)
$CiblesAvecAnomalies = @()

try {
    $env:API_URL = $ApiUrl
    $env:SAUCE_USER = if ($AncienSauceUser) { $AncienSauceUser } else { "standard_user" }
    $env:SAUCE_PASSWORD = if ($AncienSaucePassword) {
        $AncienSaucePassword
    } else {
        "secret_sauce"
    }

    $LogApi = Join-Path $DossierLogs "demo-api.out.log"
    $LogApiErr = Join-Path $DossierLogs "demo-api.err.log"
    $LogUi = Join-Path $DossierLogs "demo-ui.out.log"
    $LogUiErr = Join-Path $DossierLogs "demo-ui.err.log"

    $ProcessusApi = Start-Process -FilePath $PythonCible -WorkingDirectory $CibleSentiment `
        -ArgumentList @(
            "-m", "uvicorn", "api.main:app", "--host", "127.0.0.1",
            "--port", "$ApiPort", "--log-level", "warning"
        ) `
        -RedirectStandardOutput $LogApi -RedirectStandardError $LogApiErr `
        -PassThru -NoNewWindow
    $ProcessusUi = Start-Process -FilePath $PythonCible -WorkingDirectory $CibleSentiment `
        -ArgumentList @(
            "-m", "streamlit", "run", "ui/app.py", "--server.address", "127.0.0.1",
            "--server.port", "$UiPort", "--server.headless", "true",
            "--browser.gatherUsageStats", "false"
        ) `
        -RedirectStandardOutput $LogUi -RedirectStandardError $LogUiErr `
        -PassThru -NoNewWindow

    Attendre-Url -Url "$ApiUrl/health" -Processus $ProcessusApi
    Attendre-Url -Url "$UiUrl/_stcore/health" -Processus $ProcessusUi
    Write-Output "sentiment-app : API $ApiUrl, UI $UiUrl"

    $Cibles = @(
        @{ Nom = "sentiment-app"; Arguments = @("--api-url", $ApiUrl, "--ui-url", $UiUrl) },
        @{ Nom = "sauce-demo"; Arguments = @() },
        @{ Nom = "the-internet"; Arguments = @() }
    )

    foreach ($Cible in $Cibles) {
        $Nom = $Cible.Nom
        $Sortie = Join-Path $DossierRapports "$Nom.json"
        $Captures = Join-Path $DossierRapports "captures\$Nom"
        New-Item -ItemType Directory -Force -Path $Captures | Out-Null
        $Arguments = @(
            "run", "--cible", $Nom, "--sortie", $Sortie,
            "--captures-dir", $Captures
        ) + $Cible.Arguments
        & $AgentQa @Arguments
        $Code = $LASTEXITCODE
        if ($Code -notin @(0, 1)) {
            throw "Execution impossible pour $Nom (code $Code)."
        }
        if ($Code -eq 1) {
            $CiblesAvecAnomalies += $Nom
            Write-Warning "Anomalies reelles observees sur $Nom ; rapport conserve."
        }
        $Image = Get-ChildItem -LiteralPath $Captures -Filter *.png |
            Sort-Object Name |
            Select-Object -First 1
        if ($null -eq $Image -or $Image.Length -le 0) {
            throw "Aucune capture non vide pour $Nom."
        }
        $Destination = Join-Path $DossierCaptures "demo-$Nom.png"
        Copy-Item -LiteralPath $Image.FullName -Destination $Destination -Force
        Write-Output "capture $Nom : $Destination ($($Image.Length) octets)"
    }
    Write-Output "Rapports : $DossierRapports"
    if ($CiblesAvecAnomalies) {
        Write-Output "Anomalies observees : $($CiblesAvecAnomalies -join ', ')"
    } else {
        Write-Output "Aucune anomalie detectee sur les trois cibles."
    }
} finally {
    Arreter-Arbre -Processus $ProcessusUi
    Arreter-Arbre -Processus $ProcessusApi
    $env:API_URL = $AncienApiUrl
    $env:SAUCE_USER = $AncienSauceUser
    $env:SAUCE_PASSWORD = $AncienSaucePassword
}

Start-Sleep -Seconds 1
$ProcessusRestants = @(Get-ProcessusDemo) |
    Where-Object { $_ -notin $ProcessusAvant }
if ($ProcessusRestants) {
    Write-Error "Processus laisses par la demo : $($ProcessusRestants -join ', ')"
    exit 1
}
Write-Output "Arret propre : aucun nouveau processus python/uvicorn/streamlit/Chromium."
