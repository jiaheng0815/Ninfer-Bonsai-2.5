#Requires -Version 5.1
<#
.SYNOPSIS
    Switch ~/.claude/settings.json between a cloud Anthropic-compatible endpoint
    and the local NInfer engine, without losing the rest of the config.

.DESCRIPTION
    Only the Anthropic-related entries under `env` and the top-level `model` are
    rewritten. Permissions, hooks, spinner verbs, plugins and every other key are
    carried over untouched.

    The first switch away from cloud saves a timestamped backup; `-Mode restore`
    puts the newest backup back. No API keys are stored by this script.

    Defaults are tuned from docs/TUNING_AGENT.md:
      * effort = low      -- `xhigh` can spend the whole max_tokens on thinking
                             and return an empty answer; with the engine's
                             --default-thinking-budget 1024 this is a safety net,
                             but `low` still yields longer answers in practice.
      * compact window 200000 -- the engine serves 262144, leave headroom.

.PARAMETER Mode
    ninfer  : point Claude Code at http://127.0.0.1:<Port>
    restore : roll back to the newest pre-switch backup
    status  : print what settings.json currently points at (no writes)

.PARAMETER Model
    Model id the engine was started with (--model-id). Default bonsai2.5-27b.

.PARAMETER Effort
    none | low | medium | xhigh. The engine's template rejects anything else.

.PARAMETER Port
    Local engine port. Default 8080.

.PARAMETER SettingsPath
    Path to the settings file to edit. Defaults to ~/.claude/settings.json.
    Point it elsewhere to keep several independent profiles, or to rehearse a
    switch against a copy before touching the real file.

.PARAMETER Help
    Print usage and exit. Also reachable as `--help`, `-help` or `-h`, because
    PowerShell binds `--name` to the `-name` parameter.

.EXAMPLE
    .\switch-claude-code.ps1 --help

.EXAMPLE
    .\switch-claude-code.ps1 -Mode status

.EXAMPLE
    .\switch-claude-code.ps1 -Mode ninfer -Effort low

.EXAMPLE
    .\switch-claude-code.ps1 -Mode restore
#>
[CmdletBinding()]
param(
    [Alias('h')]
    [switch]$Help,

    # Position 0 so `switch-claude-code.ps1 status` works as well as `-Mode status`.
    # '--help' is accepted as a *value* on purpose: PowerShell treats the leading
    # `--` as an end-of-parameters marker, so `--help` arrives here as a positional
    # value rather than binding to -Help. It is handled in the dispatch below.
    [Parameter(Position = 0)]
    [ValidateSet('ninfer', 'restore', 'status', '--help', 'help')]
    [string]$Mode,

    [ValidateSet('none', 'low', 'medium', 'xhigh')]
    [string]$Effort = 'low',

    [string]$Model = 'bonsai2.5-27b',

    [int]$Port = 8080,

    [string]$SettingsPath = (Join-Path $env:USERPROFILE '.claude\settings.json')
)

$ErrorActionPreference = 'Stop'

$SettingsDir = Split-Path -Parent $SettingsPath
$BackupGlob  = 'settings.json.bak-before-ninfer-*'

function Show-Usage {
    $lines = @(
        'switch-claude-code.ps1 -- switch Claude Code between cloud and local NInfer',
        '',
        'Usage:',
        '  switch-claude-code.ps1 --help',
        '  switch-claude-code.ps1 -Mode status        (also: switch-claude-code.ps1 status)',
        '  switch-claude-code.ps1 -Mode ninfer [-Effort <none|low|medium|xhigh>] [-Model <id>] [-Port <n>]',
        '  switch-claude-code.ps1 -Mode restore',
        '',
        'Modes:',
        '  status    print the current endpoint / model / effort (read-only)',
        '  ninfer    point Claude Code at http://127.0.0.1:<Port>, backing up the old file',
        '  restore   roll back to the newest backup taken before a switch',
        '',
        'Options:',
        '  -Effort        thinking level for the local model. Default: low',
        '                 xhigh can spend the whole max_tokens on thinking and return',
        '                 an empty answer -- see docs/TUNING_AGENT.md section 3.',
        '  -Model         engine model id (must match --model-id). Default: bonsai2.5-27b',
        '  -Port          local engine port. Default: 8080',
        '  -SettingsPath  settings file to edit. Default: ~/.claude/settings.json',
        '  -Help, -h      print this help and exit',
        '  --help         same as -Help. PowerShell treats the leading -- as an',
        '                 end-of-options marker, so this arrives as a positional',
        '                 value; `switch-claude-code.ps1 help` also works',
        '',
        'Only the Anthropic-related env entries and the top-level model are rewritten;',
        'permissions, hooks, spinner and plugins are carried over untouched.',
        '',
        'Examples:',
        '  .\switch-claude-code.ps1 --help',
        '  .\switch-claude-code.ps1 -Mode status',
        '  .\switch-claude-code.ps1 -Mode ninfer -Effort low',
        '  .\switch-claude-code.ps1 -Mode restore'
    )
    foreach ($line in $lines) { Write-Output $line }
}

if ($Help) {
    Show-Usage
    exit 0
}
if (-not $Mode) {
    Write-Output 'error: -Mode is required'
    Write-Output ''
    Show-Usage
    exit 2
}

function Get-Settings {
    if (-not (Test-Path -LiteralPath $SettingsPath)) {
        throw "settings.json not found at $SettingsPath"
    }
    $raw = Get-Content -LiteralPath $SettingsPath -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) {
        throw "settings.json is empty: $SettingsPath"
    }
    return $raw | ConvertFrom-Json
}

function Write-Settings {
    param($Object)
    # -Depth 100 keeps nested permission/hook trees intact; PS 5.1 defaults to 2.
    $json = $Object | ConvertTo-Json -Depth 100
    Set-Content -LiteralPath $SettingsPath -Value $json -Encoding UTF8
}

function Show-Status {
    $cfg = Get-Settings
    $base = $null
    if ($cfg.PSObject.Properties.Name -contains 'env' -and $cfg.env) {
        $base = $cfg.env.ANTHROPIC_BASE_URL
    }
    $kind = 'unknown'
    if ($base -match '127\.0\.0\.1|localhost') { $kind = 'LOCAL NInfer' }
    elseif ($base) { $kind = 'cloud' }

    Write-Output ("settings : {0}" -f $SettingsPath)
    Write-Output ("endpoint : {0}  [{1}]" -f $base, $kind)
    Write-Output ("model    : {0}" -f $cfg.model)
    if ($cfg.env) {
        Write-Output ("effort   : {0}" -f $cfg.env.CLAUDE_CODE_EFFORT_LEVEL)
        Write-Output ("compact  : {0}" -f $cfg.env.CLAUDE_CODE_AUTO_COMPACT_WINDOW)
    }
    $backups = @(Get-ChildItem -Path $SettingsDir -Filter $BackupGlob -ErrorAction SilentlyContinue |
                 Sort-Object LastWriteTime -Descending)
    Write-Output ("backups  : {0}" -f $(if ($backups.Count -gt 0) { $backups[0].Name } else { '(none)' }))
}

function Invoke-Restore {
    $dir = $SettingsDir
    $backups = @(Get-ChildItem -Path $dir -Filter $BackupGlob -ErrorAction SilentlyContinue |
                 Sort-Object LastWriteTime -Descending)
    if ($backups.Count -eq 0) {
        throw "no backup matching $BackupGlob under $dir -- nothing to restore"
    }
    $newest = $backups[0]
    Copy-Item -LiteralPath $SettingsPath -Destination (Join-Path $dir ("settings.json.bak-before-restore-" + (Get-Date -Format 'yyyyMMdd-HHmmss')))
    Copy-Item -LiteralPath $newest.FullName -Destination $SettingsPath -Force
    Write-Output ("restored from {0}" -f $newest.Name)
    Show-Status
}

function Invoke-SwitchToNinfer {
    $cfg = Get-Settings

    # One backup per switch-away-from-cloud; do not overwrite an existing backup.
    if ($cfg.env -and $cfg.env.ANTHROPIC_BASE_URL -notmatch '127\.0\.0\.1|localhost') {
        $stamp  = Get-Date -Format 'yyyyMMdd-HHmmss'
        $backup = Join-Path $SettingsDir ("settings.json.bak-before-ninfer-$stamp")
        Copy-Item -LiteralPath $SettingsPath -Destination $backup
        Write-Output ("backup   : {0}" -f (Split-Path $backup -Leaf))
    }

    $base = "http://127.0.0.1:$Port"
    if (-not $cfg.PSObject.Properties.Name -contains 'env' -or -not $cfg.env) {
        $cfg | Add-Member -MemberType NoteProperty -Name 'env' -Value ([pscustomobject]@{})
    }

    # Every model slot must point at the local id, otherwise Claude Code asks the
    # engine for e.g. "deepseek-flash" and gets model_not_found.
    $pairs = [ordered]@{
        ANTHROPIC_BASE_URL            = $base
        ANTHROPIC_AUTH_TOKEN          = 'local-ninfer'
        ANTHROPIC_MODEL               = $Model
        ANTHROPIC_DEFAULT_OPUS_MODEL  = $Model
        ANTHROPIC_DEFAULT_SONNET_MODEL = $Model
        ANTHROPIC_DEFAULT_HAIKU_MODEL = $Model
        ANTHROPIC_SMALL_FAST_MODEL    = $Model
        CLAUDE_CODE_SUBAGENT_MODEL    = $Model
        CLAUDE_CODE_EFFORT_LEVEL      = $Effort
        CLAUDE_CODE_AUTO_COMPACT_WINDOW = '200000'
        NO_PROXY                      = '127.0.0.1,localhost'
    }
    foreach ($key in $pairs.Keys) {
        if ($cfg.env.PSObject.Properties.Name -contains $key) {
            $cfg.env.$key = $pairs[$key]
        } else {
            $cfg.env | Add-Member -MemberType NoteProperty -Name $key -Value $pairs[$key]
        }
    }

    $cfg.model = $Model

    # Per-model effort override (Claude Code honours this above the global level).
    if (-not ($cfg.PSObject.Properties.Name -contains 'modelSettings')) {
        $cfg | Add-Member -MemberType NoteProperty -Name 'modelSettings' -Value ([pscustomobject]@{})
    }
    $entry = [pscustomobject]@{ effortLevel = $Effort }
    if ($cfg.modelSettings.PSObject.Properties.Name -contains $Model) {
        $cfg.modelSettings.$Model = $entry
    } else {
        $cfg.modelSettings | Add-Member -MemberType NoteProperty -Name $Model -Value $entry
    }

    Write-Settings $cfg

    # Sanity: is the engine actually up? A dead engine is the usual "it hangs" cause.
    # Plain TCP probe -- Invoke-WebRequest would honour the system proxy and -NoProxy
    # does not exist on PowerShell 5.1.
    $reachable = $false
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        $reachable = $async.AsyncWaitHandle.WaitOne(1500) -and $client.Connected
    } catch {
        $reachable = $false
    } finally {
        $client.Close()
    }
    if (-not $reachable) {
        Write-Warning "engine not reachable on 127.0.0.1:$Port -- start launch\launch_chat_agent.bat first"
    }

    Write-Output ("switched to LOCAL NInfer | {0} | effort {1}" -f $base, $Effort)
    Show-Status
}

switch ($Mode) {
    'status'  { Show-Status }
    'restore' { Invoke-Restore }
    'ninfer'  { Invoke-SwitchToNinfer }
    { $_ -in '--help', 'help' } { Show-Usage; exit 0 }
    default   {
        # ValidateSet should already have rejected this; kept as a guard.
        Write-Output "error: unknown mode '$Mode'"
        exit 2
    }
}
