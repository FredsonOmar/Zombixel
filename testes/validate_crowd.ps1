# Run from any directory. Only launches isolated tests and benchmark scenes.
# No automatic commits, no campaign saves, no termination of unrelated processes.
[CmdletBinding()]
param(
    [string]$Godot = $env:GODOT_BIN,
    [ValidateRange(1,500)][int]$Count = 500,
    [ValidateRange(10,600)][int]$Warmup = 30,
    [ValidateRange(10,1200)][int]$Samples = 120,
    [ValidateRange(30,1800)][int]$TimeoutSeconds = 300,
    [switch]$TestsOnly
)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($Godot)) {
    $Godot = 'C:\CommandDeck\tools\godot\Godot_v4.7.2-stable_win64_console.exe'
}
if (-not (Test-Path -LiteralPath $Godot -PathType Leaf)) {
    throw "Godot executable not found: $Godot"
}
$logDir = Join-Path $project ('.godot\horde_validation\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
Write-Host "Validation logs: $logDir"

function Invoke-GodotValidation {
    param([string]$Name,[string[]]$Arguments,[string]$Marker)
    $stdout = Join-Path $logDir ($Name + '.stdout.log')
    $stderr = Join-Path $logDir ($Name + '.stderr.log')
    # All arguments are controlled by this script; quote paths with spaces.
    $quoted = @($Arguments | ForEach-Object {
        if ($_ -match '[\s"]') { '"' + ($_ -replace '"','\"') + '"' } else { $_ }
    })
    Write-Host "Running $Name"
    $process = Start-Process -FilePath $Godot -ArgumentList $quoted -WorkingDirectory $project -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
    try {
        # Retain the native process handle before exit (Windows PowerShell).
        $null = $process.Handle
        if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
            # Kill only this invocation, never all Godot processes.
            if (-not $process.HasExited) { $process.Kill(); $process.WaitForExit() }
            throw "$Name exceeded timeout. See $stdout and $stderr"
        }
        $process.WaitForExit()
        $exit = $process.ExitCode
        if ($null -eq $exit) { throw "$Name did not return a process exit code" }
    } finally {
        $process.Dispose()
    }
    $lines = @(Get-Content -LiteralPath $stdout)
    $errors = @(Get-Content -LiteralPath $stderr)
    $bad = @(@($lines) + @($errors) | Where-Object { $_ -match 'SCRIPT ERROR|^\s*ERROR:|^FAIL\s' })
    $resultLines = @($lines | Where-Object { $_.StartsWith($Marker + ' ') })
    if ($exit -ne 0 -or $bad.Count -gt 0 -or $resultLines.Count -ne 1) {
        throw "$Name failed (exit $exit, errors $($bad.Count), markers $($resultLines.Count)). See logs."
    }
    $result = $resultLines[0].Substring($Marker.Length + 1) | ConvertFrom-Json
    if ($null -ne $result.PSObject.Properties['failed'] -and @($result.failed).Count -gt 0) {
        throw "$Name reported failed checks."
    }
    Write-Host $resultLines[0]
    return $result
}

Push-Location $project
try {
    & git diff --check
    if ($LASTEXITCODE -ne 0) { throw 'git diff --check failed' }
    $revision = @(& git rev-parse HEAD)
    if ($LASTEXITCODE -ne 0 -or $revision.Count -ne 1 -or $revision[0] -notmatch '^[0-9a-f]{40}$') { throw 'Could not identify Git revision' }
    $revision = $revision[0]
    & git status --short | Set-Content -LiteralPath (Join-Path $logDir 'git-status.txt') -Encoding UTF8
    $infected = Invoke-GodotValidation -Name 'infected' -Arguments @('--headless','--path','.','--quit-after','3000','--script','res://testes/voxel_infected_checks.gd') -Marker 'INFECTED RESULT'
    if ($infected.checks -lt 674) { throw 'Unexpectedly low infected check count' }
    # Resource readback may not work on the dummy renderer; use real Forward+.
    $batch = Invoke-GodotValidation -Name 'batch-checks' -Arguments @('--path','.','--rendering-method','forward_plus','--resolution','640x360','--quit-after','600','--script','res://testes/voxel_crowd_batch_checks.gd') -Marker 'CROWD BATCH RESULT'
    if ($batch.checks -ne 25) { throw 'Unexpected MultiMesh check count' }
    $report = [ordered]@{ revision = $revision; infected = $infected; batch = $batch }
    if (-not $TestsOnly) {
        $comparison = Invoke-GodotValidation -Name 'benchmark' -Arguments @('--path','.','--rendering-method','forward_plus','--resolution','1280x720','res://testes/voxel_horde_benchmark.tscn','--','--compare-batches',"--count=$Count","--warmup=$Warmup","--samples=$Samples","--capture-dir=$logDir") -Marker 'HORDE RESULT'
        $before = @($comparison.results | Where-Object { $_.mode -eq 'animated_shadows' })
        $after = @($comparison.results | Where-Object { $_.mode -eq 'animated_batched_shadows' })
        if ($before.Count -ne 1 -or $after.Count -ne 1) { throw 'Missing A/B benchmark result' }
        if ($before[0].count -ne $Count -or $after[0].count -ne $Count -or $before[0].fps -le 0 -or $after[0].fps -le 0) { throw 'Invalid benchmark population or FPS' }
        if ($after[0].batched_actors -le 0) { throw 'No actors batched; use a population large enough to trigger crowd mode' }
        if ($after[0].batched_actors + $after[0].singleton_proxies -ne $after[0].crowd_actors) { throw 'Proxy accounting mismatch' }
        $report['comparison'] = $comparison
        $report['fps_ratio'] = [Math]::Round($after[0].fps / $before[0].fps, 4)
        $report['draw_call_reduction_percent'] = [Math]::Round(100 * (1 - $after[0].draw_calls / $before[0].draw_calls), 2)
    }
    $report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $logDir 'result.json') -Encoding UTF8
    Write-Host "Validation complete: $logDir\result.json"
} finally {
    Pop-Location
}
