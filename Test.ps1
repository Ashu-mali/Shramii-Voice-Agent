$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
docker compose exec -T app python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
docker compose exec -T app python -m scripts.acceptance
if ($LASTEXITCODE -ne 0) { throw 'Acceptance failed' }
Write-Host 'Unit and local acceptance tests passed. To test actual DBs, see README (resets mock data).'
