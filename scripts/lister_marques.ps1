$ErrorActionPreference = 'Stop'

$marque = 'Brouillon ' + [char]0x00E0 + ' relire par Adam'
$racine = Split-Path -Parent $PSScriptRoot
$extensions = @('.md', '.py', '.ps1', '.txt', '.toml', '.json', '.yaml', '.yml', '.cfg', '.ini')
$motsExclus = @('.git', '.venv', 'reports', 'cache', 'dist', '__pycache__')

$resultats = Get-ChildItem -LiteralPath $racine -File -Recurse -Force -ErrorAction SilentlyContinue |
    Where-Object {
        $extensionValide = $extensions -contains $_.Extension.ToLowerInvariant()
        $cheminRelatif = $_.FullName.Substring($racine.Length).TrimStart('\', '/')
        $cheminExclu = $motsExclus | Where-Object { $cheminRelatif -match "(^|[\\/])$([regex]::Escape($_))([\\/]|$)" }
        $extensionValide -and -not $cheminExclu
    } |
    ForEach-Object {
        $contenu = Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
        $nombre = 0
        if ($contenu) {
            $nombre = ([regex]::Matches($contenu, [regex]::Escape($marque))).Count
        }
        if ($nombre -gt 0) {
            [pscustomobject]@{
                Fichier = $_.FullName.Substring($racine.Length).TrimStart('\', '/')
                Marques = $nombre
            }
        }
    } |
    Sort-Object Fichier

$resultats | Format-Table -AutoSize
$total = ($resultats | Measure-Object -Property Marques -Sum).Sum
Write-Output ("TOTAL=" + [int]$total)
