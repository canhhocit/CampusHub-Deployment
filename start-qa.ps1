$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$previous = @{}
try {
    if (!(Test-Path -LiteralPath .env.qa)) {
        $values = @(
            'DB_NAME=campushub_qa'
            'DB_USER=campushub_qa'
            "DB_PASSWORD=$([guid]::NewGuid().ToString('N'))"
            "QA_JWT=$([guid]::NewGuid().ToString('N'))$([guid]::NewGuid().ToString('N'))"
            "QA_PICKUP=$([guid]::NewGuid().ToString('N'))"
            "OCR_API_KEY=$([guid]::NewGuid().ToString('N'))"
            'MQTT_ENABLED=true'
        )
        Set-Content -LiteralPath .env.qa -Value $values -Encoding ascii
    }
    # Process variables take precedence over --env-file. Scope QA values to this run.
    foreach ($line in Get-Content -LiteralPath .env.qa) {
        if ($line -match '^(DB_NAME|DB_USER|DB_PASSWORD|QA_JWT|QA_PICKUP|OCR_API_KEY|MQTT_ENABLED)=(.+)$') {
            $key = $Matches[1]
            $previous[$key] = [Environment]::GetEnvironmentVariable($key)
            [Environment]::SetEnvironmentVariable($key, $Matches[2])
        }
    }
    if ($env:DB_NAME -ne 'campushub_qa' -or $env:DB_USER -ne 'campushub_qa' -or $previous.Count -ne 7) {
        throw 'Invalid QA environment'
    }
    docker compose --env-file .env.qa -p campushub-qa -f docker-compose.yml -f compose.qa.yml up -d --build
    if ($LASTEXITCODE) { throw 'QA startup failed' }
} finally {
    if ($previous) {
        foreach ($key in $previous.Keys) {
            if ($null -eq $previous[$key]) {
                # PowerShell may coerce $null to an empty string, overriding Compose's --env-file.
                [Environment]::SetEnvironmentVariable($key, [NullString]::Value)
            } else {
                [Environment]::SetEnvironmentVariable($key, $previous[$key])
            }
        }
    }
    Pop-Location
}
