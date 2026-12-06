[CmdletBinding()]
param([switch]$Detailed)

$failures = 0
$warnings = 0

function Write-Check {
    param([ValidateSet('PASS','WARNING','FAIL')]$Status, [string]$Message)
    Write-Host ("{0,-7} {1}" -f $Status, $Message)
    if ($Status -eq 'FAIL') { $script:failures++ }
    if ($Status -eq 'WARNING') { $script:warnings++ }
}

Write-Host "YOUNGPRENEUR AI - Phase 2 environment verification"

function Test-CommandVersion($Name, $Arguments, $Required) {
    $command = Get-Command $Name -ErrorAction SilentlyContinue
    if (-not $command) {
        Write-Check -Status $(if ($Required) {'FAIL'} else {'WARNING'}) -Message ($Name + ': missing')
        return
    }
    try {
        $output = & $Name @Arguments 2>&1 | Select-Object -First 1
        Write-Check -Status PASS -Message ($Name + ': ' + $output)
    } catch {
        Write-Check -Status WARNING -Message ($Name + ': found, version check failed')
    }
}

Test-CommandVersion 'git' @('--version') $true
Test-CommandVersion 'node' @('--version') $true
Test-CommandVersion 'npm' @('--version') $true
Test-CommandVersion 'python' @('--version') $true
Test-CommandVersion 'psql' @('--version') $false
Test-CommandVersion 'pg_isready' @('--version') $false
Test-CommandVersion 'redis-server' @('--version') $false
Test-CommandVersion 'docker' @('--version') $false

$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$requiredFiles = @('.env.example','frontend/package.json','frontend/vite.config.js','backend/requirements.txt','backend/app/__init__.py','backend/run.py','backend/tests/test_health.py')
foreach ($relative in $requiredFiles) {
    if (Test-Path (Join-Path $root $relative)) {
        Write-Check -Status PASS -Message ($relative + ': present')
    } else {
        Write-Check -Status FAIL -Message ($relative + ': missing')
    }
}

if (Test-Path (Join-Path $root '.env')) {
    Write-Check -Status PASS -Message '.env: present (value omitted)'
} else {
    Write-Check -Status WARNING -Message '.env: missing; copy .env.example and configure only local values'
}

$databaseUrl = $env:DATABASE_URL
if ([string]::IsNullOrWhiteSpace($databaseUrl)) {
    Write-Check -Status WARNING -Message 'DATABASE_URL: not set in this process'
} elseif ($databaseUrl -match '^postgresql') {
    Write-Check -Status PASS -Message 'DATABASE_URL: PostgreSQL format recognized (value omitted)'
} else {
    Write-Check -Status WARNING -Message 'DATABASE_URL: not recognized as PostgreSQL'
}

Write-Host ('Summary: failures=' + $script:failures + ' warnings=' + $script:warnings)
if ($failures -gt 0) { exit 1 }
exit 0
