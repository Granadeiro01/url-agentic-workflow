# Git credential helper: reads GITHUB_USERNAME and GITHUB_PAT from this repo's .env
# so this project uses your personal GitHub without changing global Git/Cursor config.
# Use: git config --local credential.helper "!pwsh -NoProfile -File scripts/git_credential_from_env.ps1"

param([Parameter(Mandatory=$true)] [string]$action)

if ($action -ne "get") { exit 0 }

$stdin = [System.Console]::In.ReadToEnd()
if ($stdin -notmatch "host=github\.com") { exit 0 }

$envPath = Join-Path (Get-Location) ".env"
if (-not (Test-Path $envPath)) { exit 1 }

$user = $null
$pass = $null
Get-Content -LiteralPath $envPath -ErrorAction SilentlyContinue | ForEach-Object {
  if ($_ -match '^\s*([^#][^=]*)=(.*)$') {
    $key = $matches[1].Trim()
    $val = $matches[2].Trim().Trim('"').Trim("'")
    if ($key -eq 'GITHUB_USERNAME' -or $key -eq 'github_username') { $user = $val }
    if ($key -eq 'GITHUB_PAT' -or $key -eq 'github_pat') { $pass = $val }
  }
}

if ($user -and $pass) {
  Write-Output "username=$user"
  Write-Output "password=$pass"
}
