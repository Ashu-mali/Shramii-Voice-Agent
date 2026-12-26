$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path '.env')) { Copy-Item '.env.example' '.env' }
docker info --format '{{.ServerVersion}}'
if ($LASTEXITCODE -ne 0) { throw 'Open Docker Desktop, wait for its engine, and run Setup.ps1 again.' }
docker compose up -d --build --wait --wait-timeout 180
if ($LASTEXITCODE -ne 0) { throw 'Docker Compose startup failed. Run docker compose logs --tail=80.' }
Write-Host 'Open http://localhost:8085 after the app starts.'
