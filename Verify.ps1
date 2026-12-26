# Verify the real mock database. This resets the dedicated mock data.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
docker compose exec -T app python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Automated tests failed' }
$result = docker compose exec -T -e DB_SMOKE_ALLOW_RESET=1 app python -m scripts.test_database
if ($LASTEXITCODE -ne 0) { throw 'Real database smoke test failed; inspect docker compose logs' }
$result | Out-File -Encoding utf8 docs\real_database_results.json
$result
Write-Host 'All local tests and real database smoke checks passed. Saved docs/real_database_results.json.'
