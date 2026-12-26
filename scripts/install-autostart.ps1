# 配置期末冲刺总控台本机伴随服务为 Windows 登录静默自启，并立即在后台启动（端口 8768）。
# 启动后，无论是 http://127.0.0.1:8768/ 还是线上页面，均可一键直开本地 PDF/Obsidian 与显示本机私密考场座位。
param(
    [int]$Port = 8768,
    [switch]$NoBuild
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
Set-Location -LiteralPath $root

$python = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
$pythonwCmd = Get-Command 'pythonw.exe' -ErrorAction SilentlyContinue
$pythonw = if ($pythonwCmd) { $pythonwCmd.Source } else { $python }

if ((-not $NoBuild) -or (-not (Test-Path -LiteralPath (Join-Path $root 'dist\index.html')))) {
    Write-Host '正在构建 dist/ ...'
    & $python -X utf8 'scripts/build.py'
    if ($LASTEXITCODE -ne 0) { throw '构建失败。' }
}

. (Join-Path $PSScriptRoot 'serve-process.ps1')
$serveScript = (Resolve-Path -LiteralPath (Join-Path $root 'scripts\serve.py')).Path

Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    Test-IsOwnServeProcess -ProcessName $_.Name -CommandLine $_.CommandLine -ExpectedScriptPath $serveScript -ExpectedPort $Port
} | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    Wait-Process -Id $_.ProcessId -Timeout 3 -ErrorAction SilentlyContinue
}

$existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    $ownerPids = ($existing | Select-Object -ExpandProperty OwningProcess -Unique) -join ', '
    throw "端口 $Port 已被其他进程占用（PID: $ownerPids），已停止以免误杀。"
}

$startupDir = [Environment]::GetFolderPath('Startup')
if (-not (Test-Path $startupDir)) { New-Item -ItemType Directory -Path $startupDir -Force | Out-Null }
$shortcutPath = Join-Path $startupDir 'Final-Sprint-Companion.lnk'
$serveArgs = "-X utf8 `"$serveScript`" --port $Port --bind 127.0.0.1 --directory dist --quiet"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = $serveArgs
$shortcut.WorkingDirectory = $root
$shortcut.WindowStyle = 7
$shortcut.Description = '期末冲刺总控台本机伴随服务（白名单本地文件打开 + 私密考场信息）'
$shortcut.Save()

Start-Process -FilePath $pythonw -ArgumentList $serveArgs -WorkingDirectory $root -WindowStyle Hidden

$healthUrl = "http://127.0.0.1:$Port/api/health"
$ready = $false
$deadline = (Get-Date).AddSeconds(8)
while ((Get-Date) -lt $deadline) {
    try {
        $resp = Invoke-RestMethod -Uri $healthUrl -Method Get -TimeoutSec 2
        if ($resp.ok -eq $true) { $ready = $true; break }
    } catch {}
    Start-Sleep -Milliseconds 300
}
if (-not $ready) { throw "后台服务启动超时，未检测到 $healthUrl 就绪。" }

Write-Host "已配置开机静默自启并启动后台服务："
Write-Host "  本地直达：http://127.0.0.1:$Port/"
Write-Host "  启动项：$shortcutPath"
Write-Host "  取消自启：.\scripts\uninstall-autostart.ps1"
