# 前台启动期末冲刺总控台本机服务（默认监听 http://127.0.0.1:8768/）
param(
    [int]$Port = 8768,
    [switch]$Rebuild,
    [switch]$Open
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
Set-Location -LiteralPath $root

$python = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source

if ($Rebuild -or -not (Test-Path -LiteralPath (Join-Path $root 'dist\index.html'))) {
    & $python -X utf8 'scripts/build.py'
    if ($LASTEXITCODE -ne 0) { throw '构建失败，请检查隐私门禁或数据校验报错。' }
}

Write-Host "期末冲刺总控台：http://127.0.0.1:$Port/"
Write-Host "本机伴随健康检查：http://127.0.0.1:$Port/api/health"
if ($Open) { Start-Process "http://127.0.0.1:$Port/" }

& $python -X utf8 'scripts/serve.py' --port $Port --bind 127.0.0.1 --directory dist
exit $LASTEXITCODE
