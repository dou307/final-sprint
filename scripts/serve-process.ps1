# Final Sprint Planner · 本机伴随服务进程精确识别（仅匹配本仓库 serve.py 与指定端口）

function Split-CommandLineArgs {
    param([string]$CommandLine)
    if ([string]::IsNullOrWhiteSpace($CommandLine)) { return $null }
    $argsList = New-Object System.Collections.Generic.List[string]
    $current = New-Object System.Text.StringBuilder
    $inQuotes = $false
    $hasToken = $false
    $i = 0
    $len = $CommandLine.Length

    while ($i -lt $len) {
        $ch = $CommandLine[$i]
        if (-not $inQuotes -and ($ch -eq ' ' -or $ch -eq "`t")) {
            if ($hasToken) {
                $argsList.Add($current.ToString())
                [void]$current.Clear()
                $hasToken = $false
            }
            $i += 1
            continue
        }
        if ($ch -eq '\') {
            $bsCount = 0
            while ($i -lt $len -and $CommandLine[$i] -eq '\') { $bsCount += 1; $i += 1 }
            $hasToken = $true
            if ($i -lt $len -and $CommandLine[$i] -eq '"') {
                $literalBs = [int][Math]::Floor($bsCount / 2)
                if ($literalBs -gt 0) { [void]$current.Append('\', $literalBs) }
                if (($bsCount % 2) -eq 1) {
                    [void]$current.Append('"')
                    $i += 1
                } else {
                    if ($inQuotes -and ($i + 1) -lt $len -and $CommandLine[$i + 1] -eq '"') {
                        [void]$current.Append('"'); $i += 2
                    } else {
                        $inQuotes = -not $inQuotes; $i += 1
                    }
                }
            } else {
                [void]$current.Append('\', $bsCount)
            }
            continue
        }
        if ($ch -eq '"') {
            $hasToken = $true
            if ($inQuotes -and ($i + 1) -lt $len -and $CommandLine[$i + 1] -eq '"') {
                [void]$current.Append('"'); $i += 2
            } else {
                $inQuotes = -not $inQuotes; $i += 1
            }
            continue
        }
        [void]$current.Append($ch)
        $hasToken = $true
        $i += 1
    }
    if ($inQuotes) { return $null }
    if ($hasToken) { $argsList.Add($current.ToString()) }
    return ,$argsList.ToArray()
}

function Test-IsOwnServeProcess {
    param(
        [string]$ProcessName,
        [string]$CommandLine,
        [string]$ExpectedScriptPath,
        [int]$ExpectedPort = 8768
    )
    if (-not $ProcessName -or $ProcessName -notmatch '^(?:pythonw?|py)(?:\.exe)?$') { return $false }
    $argv = Split-CommandLineArgs -CommandLine $CommandLine
    if ($null -eq $argv -or $argv.Count -lt 2) { return $false }

    $expectedNorm = [System.IO.Path]::GetFullPath($ExpectedScriptPath)
    $foundScript = $false
    $portVal = 8768
    for ($i = 1; $i -lt $argv.Count; $i++) {
        $tok = $argv[$i]
        if (-not $foundScript) {
            if ($tok -match '^[A-Za-z]:[\\/]') {
                try {
                    if ([System.IO.Path]::GetFullPath($tok) -ieq $expectedNorm) { $foundScript = $true }
                } catch {}
            }
        } else {
            if ($tok -eq '--port' -and ($i + 1) -lt $argv.Count) {
                $parsed = 0
                if ([int]::TryParse($argv[$i + 1], [ref]$parsed)) { $portVal = $parsed }
                $i += 1
            }
        }
    }
    return ($foundScript -and $portVal -eq $ExpectedPort)
}
