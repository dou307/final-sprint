# 移除期末冲刺总控台 Windows 开机自启项，并仅停止本仓库 serve.py 后台进程。
param([int]$Port = 8768)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'serve-process.ps1')
$root = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
$serveScript = (Resolve-Path -LiteralPath (Join-Path $root 'scripts\serve.py')).Path
$startupDir = [Environment]::GetFolderPath('Startup')
$shortcutPath = Join-Path $startupDir 'Final-Sprint-Companion.lnk'

if (Test-Path $shortcutPath) {
    Remove-Item -LiteralPath $shortcutPath -Force
    Write-Host "已移除启动项：$shortcutPath"
}

$stopped = 0
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    Test-IsOwnServeProcess -ProcessName $_.Name -CommandLine $_.CommandLine -ExpectedScriptPath $serveScript -ExpectedPort $Port
} | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    Wait-Process -Id $_.ProcessId -Timeout 3 -ErrorAction SilentlyContinue
    Write-Host "已停止本仓库后台进程 PID=$($_.ProcessId)"
    $stopped += 1
}

if ($stopped -eq 0) { Write-Host "未检测到运行中的本仓库 serve.py 进程。" }
