# Requires an existing isolated stack created by start-qa.ps1.
param([switch]$Dispute, [switch]$Browser)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $qa = @('compose', '--env-file', '.env.qa', '-p', 'campushub-qa',
            '-f', 'docker-compose.yml', '-f', 'compose.qa.yml')
    $up = @('up', '-d', '--no-deps', '--wait', '--wait-timeout', '150', 'backend')
    $running = docker @qa ps --services --status running
    if ($LASTEXITCODE -or ($running -notcontains 'backend') -or
        ($running -notcontains 'mailpit') -or ($running -notcontains 'nginx') -or
        ($running -notcontains 'postgres')) {
        throw 'Start the QA stack with start-qa.ps1 before running this test.'
    }
    try {
        docker @qa -f compose.qa-payment.yml @up
        if ($LASTEXITCODE) { throw 'QA payment backend failed to start' }
        docker exec campushub-qa-nginx nginx -s reload
        if ($LASTEXITCODE) { throw 'QA proxy refresh failed' }
        $scriptName = if ($Browser) { 'check_journeys.py' } elseif ($Dispute) { 'check_dispute.py' } else { 'check_rental.py' }
        python -X utf8 -B $scriptName
        if ($LASTEXITCODE) { throw "QA checks failed in $scriptName. See the latest qa-*-failed-*.log." }
    } finally {
        docker @qa @up
        if ($LASTEXITCODE) { throw 'Could not restore the original QA backend' }
        docker exec campushub-qa-nginx nginx -s reload
        if ($LASTEXITCODE) { throw 'QA proxy refresh failed' }
        Invoke-RestMethod -Uri http://127.0.0.1:18080/api/v1/ping -TimeoutSec 10
    }
} finally {
    Pop-Location
}
