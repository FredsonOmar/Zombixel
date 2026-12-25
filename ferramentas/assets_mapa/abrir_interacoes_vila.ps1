param([switch]$Smoke)
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$godot = $env:GODOT_BIN
if (-not $godot) { $godot = 'C:\CommandDeck\tools\godot\Godot_v4.7.2-stable_win64_console.exe' }
if (-not (Test-Path $godot)) { throw "Godot nao encontrado: $godot" }
$temp = Join-Path $env:TEMP ('zombixel-vila-demo-'+[guid]::NewGuid())
try {
    $assets = Join-Path $temp 'assets/3d/mapas'
    New-Item -ItemType Directory -Force $assets | Out-Null
    Set-Content (Join-Path $temp 'project.godot') -Value 'config_version=5' -Encoding ASCII
    foreach ($name in @('colecao_vila_preview.gd','colecao_vila_preview.json','colecao_vila_interacoes.gd','colecao_vila_persistencia.gd')) {
        Copy-Item (Join-Path $base "assets/3d/mapas/$name") $assets
    }
    $manifest = Get-Content (Join-Path $assets 'colecao_vila_preview.json') -Raw | ConvertFrom-Json
    foreach ($e in $manifest.entries) {
        $rel = $e.optimized_model.Substring(6)
        $dest = Join-Path $temp $rel
        New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
        Copy-Item (Join-Path $base $rel) $dest
    }
    Copy-Item (Join-Path $PSScriptRoot 'demonstrar_interacoes_vila.gd') (Join-Path $temp 'demo.gd')
    $arguments = @('--path',$temp,'--rendering-method','forward_plus','--resolution','1280x720','--script','res://demo.gd')
    if ($Smoke) {
        $out = Join-Path $base 'output/validation/interacoes-vila'
        New-Item -ItemType Directory -Force $out | Out-Null
        $arguments += @('--','--smoke',(Join-Path $out 'demonstracao.png'))
    } else {
        $save = Join-Path $base 'output/validation/interacoes-vila/save.json'
        $arguments += @('--','--save',$save)
    }
    & $godot @arguments
    if ($LASTEXITCODE -ne 0) { throw "Godot terminou com codigo $LASTEXITCODE" }
} finally {
    if (Test-Path $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
