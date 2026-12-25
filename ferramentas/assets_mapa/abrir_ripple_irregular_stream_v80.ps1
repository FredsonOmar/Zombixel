param([switch]$Headless,[ValidateRange(30,1800)][int]$TimeoutSeconds=300)
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$godot = $env:GODOT_BIN
if (-not $godot) { $godot = 'C:\CommandDeck\tools\godot\Godot_v4.7.2-stable_win64_console.exe' }
if (-not (Test-Path $godot)) { throw "Godot nao encontrado: $godot" }
$temp = Join-Path $env:TEMP ('zombixel-chunks-'+[guid]::NewGuid())
$out = Join-Path $base 'output/validation/ripple-irregular-stream-v80'
New-Item -ItemType Directory -Force $out | Out-Null
$mode = if ($Headless) { 'headless' } else { 'forward' }
$runId = [guid]::NewGuid().ToString('N')
function Invoke-GodotChecked([string]$phase,[string[]]$arguments) {
    # Keep separate logs for simultaneous worktrees and retain diagnostics on error.
    $prefix = Join-Path $out ("validation-{0}-{1}-{2}" -f $mode,$phase,$runId)
    $quoted = @($arguments | ForEach-Object { '"' + $_.Replace('"','\"') + '"' })
    $process = Start-Process -FilePath $godot -ArgumentList $quoted -PassThru -NoNewWindow -RedirectStandardOutput "$prefix.stdout.log" -RedirectStandardError "$prefix.stderr.log"
    # Cache the process handle before exit so ExitCode remains available.
    $null = $process.Handle
    if (-not $process.WaitForExit($TimeoutSeconds*1000)) {
        # Terminate only the process tree launched by this invocation.
        & taskkill.exe /PID $process.Id /T /F 2>&1 | Out-Null
        throw "Godot $phase timeout. Logs: $prefix"
    }
    $process.WaitForExit()
    if ($process.ExitCode -ne 0) { throw "Godot $phase failed ($($process.ExitCode)). Logs: $prefix" }
    if ($phase -eq 'test') {
        $summary = Select-String -LiteralPath "$prefix.stdout.log" -Pattern '^STREAM_PREVIEW_CHECKS=\s*\d+\s+FAILURES=0\s*$' | Select-Object -Last 1
        if (-not $summary) { throw "Missing successful validation summary. Logs: $prefix" }
        if (Select-String -LiteralPath "$prefix.stderr.log" -Pattern 'SCRIPT ERROR:|^ERROR:') { throw "Godot reported errors. Logs: $prefix" }
        Write-Output $summary.Line
    }
    Write-Output "Logs: $prefix"
}
function Copy-Relative([string]$rel) {
    $dst = Join-Path $temp $rel
    New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
    Copy-Item (Join-Path $base $rel) $dst -Recurse -Force
}
try {
    New-Item -ItemType Directory -Force $temp | Out-Null
    Set-Content (Join-Path $temp 'project.godot') 'config_version=5' -Encoding ASCII
    foreach ($rel in @('codigo/mundo','codigo/apresentacao/iluminacao','codigo/sistema/streamed_environment.gd','dados/mundo','dados/iluminacao','assets/shaders','assets/residential_quality/plants/searsia_lucida','assets/residential_quality/plants/periwinkle_plant')) {
        Copy-Relative $rel
    }
    Get-ChildItem $temp -Recurse -File -Include '*.blend','*.blend.import' | Remove-Item -Force
    foreach ($name in @('asphalt_weathered','brick_weathered','concrete_weathered')) {
        Copy-Relative "assets/3d/mapas/environment_3d/$name.png"
    }
    Invoke-GodotChecked 'import' @('--headless','--path',$temp,'--editor','--import','--quit')
    $manifest = Get-Content (Join-Path $base 'assets/3d/mapas/colecao_vila_preview.json') -Raw | ConvertFrom-Json
    $official = Get-Content (Join-Path $base 'dados/mundo/landmark_manifest.json') -Raw | ConvertFrom-Json
    foreach ($path in @($manifest.entries.optimized_model)+@($official.entries.model)) {
        Copy-Relative $path.Substring(6)
    }
    foreach ($name in @('colecao_vila_preview.gd','colecao_vila_preview.json','colecao_vila_posicionamento.gd','colecao_vila_stream_preview.gd','colecao_vila_ripple_stream.gd','colecao_vila_ripple_flow_stream.gd','colecao_vila_ripple_echo_stream.gd','colecao_vila_ripple_resonance_stream.gd','colecao_vila_ripple_basin_stream.gd','colecao_vila_ripple_irregular_stream.gd','colecao_vila_ripple_compartments.gd','colecao_vila_ripple_compartment_foam.gd','colecao_vila_ripple_compartment_particles.gd','colecao_vila_ripple_foam_material.gd','colecao_vila_ripple_compartment_circulation.gd','colecao_vila_ripple_circulation_material.gd','colecao_vila_ripple_compartment_transfer.gd','colecao_vila_ripple_compartment_surface.gd','colecao_vila_ripple_compartment_smooth.gd','colecao_vila_ripple_compartment_shore.gd','colecao_vila_ripple_basin_geometry.gd','colecao_vila_ripple_wall_geometry.gd','colecao_vila_ripple_resonance_2d.gd','colecao_vila_ripple_resonance_2d_material.gd','colecao_vila_ripple_resonance.gd','colecao_vila_ripple_resonance_state.gd','colecao_vila_ripple_resonance_material.gd','colecao_vila_ripple_echo_field.gd','colecao_vila_ripple_echo_material.gd','colecao_vila_ripple_multibounce.gd','colecao_vila_ripple_advection.gd','colecao_vila_ripple_interference.gd','colecao_vila_ripple_reflection.gd','colecao_vila_ripple_boundary_material.gd','colecao_vila_ripple_reflection_gradient.gd','colecao_vila_ripple_path_mask.gd','colecao_vila_ripple_diffraction.gd','colecao_vila_ripple_diffraction_mask.gd','colecao_vila_ripple_depth_profile.gd','colecao_vila_ripple_recheck.gd','colecao_vila_interacoes.gd','colecao_vila_stream_save.gd')) {
        Copy-Relative "assets/3d/mapas/$name"
    }
    Copy-Item (Join-Path $PSScriptRoot 'validar_ripple_irregular_stream_v80.gd') (Join-Path $temp 'demo.gd')
    if ($Headless) {
        Invoke-GodotChecked 'test' @('--headless','--path',$temp,'--script','res://demo.gd')
    } else {
        Invoke-GodotChecked 'test' @('--path',$temp,'--rendering-method','forward_plus','--resolution','1600x1000','--script','res://demo.gd','--',$out)
    }
} finally {
    if (Test-Path $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
