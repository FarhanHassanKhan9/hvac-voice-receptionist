# Automatic test for the voice receptionist.
#
# Asks every question in evals/questions.md, has a second model grade each reply
# against the expected answer, prints the score and saves a report in evals/results/.
#
# Usage (from the project folder):
#   powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1
#   powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1 -Only 24,26
#   powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1 -QuestionSet evals/questions_hard.md
#   powershell -ExecutionPolicy Bypass -File evals\run_evals.ps1 -Prompt prompts/v2/system_prompt.md
#
# Settings live in evals/config.json. "backend" picks how the model is called:
#   "claude-cli"    - the `claude -p` command, using your Claude subscription
#   "anthropic-api" - the Anthropic API (needs ANTHROPIC_API_KEY, or `ant auth login`)
#
# Keep this file ASCII-only: Windows PowerShell 5.1 misreads UTF-8 scripts without a BOM.

param(
    [string]$Config = (Join-Path $PSScriptRoot 'config.json'),
    [string]$Only = '',
    [string]$QuestionSet = '',
    [string]$Prompt = ''
)

$ErrorActionPreference = 'Stop'
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$OutputEncoding = $Utf8
[Console]::OutputEncoding = $Utf8

$Root = Split-Path $PSScriptRoot -Parent

function Read-ProjectFile([string]$RelPath) {
    [IO.File]::ReadAllText((Join-Path $Root $RelPath), $Utf8)
}

$Settings = [IO.File]::ReadAllText($Config, $Utf8) | ConvertFrom-Json
if ($Prompt) { $Settings.system_prompt = $Prompt }

$Facts          = Read-ProjectFile $Settings.company_facts
$PromptTemplate = Read-ProjectFile $Settings.system_prompt
$JudgeSystem    = (Read-ProjectFile $Settings.judge_prompt).Replace('{{company_facts}}', $Facts)

# ---------------------------------------------------------------------------
# Read the questions
# ---------------------------------------------------------------------------

function Get-Questions([string]$Text) {
    $list = New-Object System.Collections.Generic.List[object]
    $current = $null
    $inExpected = $false
    $kind = 'ANSWER'
    foreach ($line in ($Text -split "`r?`n")) {
        if ($line -match '^##\s+Part B') { $kind = 'HANDOFF' }
        if ($line -match '^\*\*(\d+)\.\s+"(.+)"\*\*\s*$') {
            $current = [pscustomobject]@{
                Number = [int]$Matches[1]; Question = $Matches[2]; Kind = $kind
                CallTime = $Settings.default_call_time; Expected = ''
            }
            $list.Add($current)
            $inExpected = $false
            continue
        }
        if ($null -eq $current) { continue }
        if ($line -match '^Call time:\s*(.+)$') { $current.CallTime = $Matches[1].Trim(); $inExpected = $false; continue }
        if ($line -match '^Expected:\s*(.+)$') { $current.Expected = $Matches[1].Trim(); $inExpected = $true; continue }
        if ($line -match '^(#|---|\*\*\d+\.)' -or $line.Trim() -eq '') { $inExpected = $false; continue }
        if ($inExpected) { $current.Expected += ' ' + $line.Trim() }
    }
    return $list
}

# ---------------------------------------------------------------------------
# Calling the model
# ---------------------------------------------------------------------------

$TempDir = Join-Path ([IO.Path]::GetTempPath()) 'hvac-evals'
New-Item -ItemType Directory -Force $TempDir | Out-Null

function Invoke-ClaudeCli([string]$System, [string]$UserText, [string]$Model) {
    $sysFile = Join-Path $TempDir 'system_prompt.txt'
    [IO.File]::WriteAllText($sysFile, $System, $Utf8)
    # Run from an empty folder so no project files or CLAUDE.md are picked up.
    Push-Location $TempDir
    try {
        $out = $UserText | & claude -p --model $Model --system-prompt-file $sysFile `
            --tools= --strict-mcp-config --setting-sources= --no-session-persistence `
            --output-format json
        $exit = $LASTEXITCODE
    } finally { Pop-Location }
    $raw = ($out -join "`n")
    if ($exit -ne 0 -and -not $raw) { throw "claude exited with code $exit" }
    $result = $raw | ConvertFrom-Json
    if ($result.is_error) { throw "claude error: $($result.result)" }
    return [string]$result.result
}

function Get-ApiAuthHeaders {
    if ($env:ANTHROPIC_API_KEY) { return @{ 'x-api-key' = $env:ANTHROPIC_API_KEY } }
    if (Get-Command ant -ErrorAction SilentlyContinue) {
        $token = & ant auth print-credentials --access-token
        if ($LASTEXITCODE -eq 0 -and $token) { return @{ 'Authorization' = "Bearer $token" } }
    }
    throw 'No API credentials: run `ant auth login`, or set the ANTHROPIC_API_KEY environment variable.'
}

function Invoke-AnthropicApi([string]$System, [string]$UserText, [string]$Model) {
    $headers = Get-ApiAuthHeaders
    $headers['anthropic-version'] = '2026-10-21'
    $body = @{
        model      = $Model
        max_tokens = [int]$Settings.api_max_tokens
        system     = $System
        messages   = @(@{ role = 'user'; content = $UserText })
    } | ConvertTo-Json -Depth 10
    $bytes = $Utf8.GetBytes($body)

    for ($attempt = 1; $attempt -le 3; $attempt++) {
        try {
            $resp = Invoke-WebRequest -UseBasicParsing -Method Post -Uri 'https://api.anthropic.com/v1/messages' `
                -Headers $headers -ContentType 'application/json' -Body $bytes
            $reader = New-Object IO.StreamReader($resp.RawContentStream, $Utf8)
            $msg = $reader.ReadToEnd() | ConvertFrom-Json
            if ($msg.stop_reason -eq 'refusal') { throw 'The model declined to answer (stop_reason: refusal).' }
            $texts = @($msg.content | Where-Object { $_.type -eq 'text' } | ForEach-Object { $_.text })
            return ($texts -join "`n")
        } catch [System.Net.WebException] {
            $status = 0; $detail = $_.Exception.Message
            if ($_.Exception.Response) {
                $status = [int]$_.Exception.Response.StatusCode
                $r = New-Object IO.StreamReader($_.Exception.Response.GetResponseStream(), $Utf8)
                $detail = $r.ReadToEnd()
            }
            if (($status -eq 429 -or $status -ge 500) -and $attempt -lt 3) { Start-Sleep -Seconds (5 * $attempt); continue }
            throw "API error $status`: $detail"
        }
    }
}

function Invoke-Model([string]$System, [string]$UserText, [string]$Model) {
    switch ($Settings.backend) {
        'claude-cli'    { return Invoke-ClaudeCli $System $UserText $Model }
        'anthropic-api' { return Invoke-AnthropicApi $System $UserText $Model }
        default         { throw "Unknown backend '$($Settings.backend)' in config.json. Use claude-cli or anthropic-api." }
    }
}

function Invoke-WithRetry([scriptblock]$Action) {
    try { return & $Action } catch {
        Start-Sleep -Seconds 3
        return & $Action
    }
}

# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

$questionsFile = $Settings.questions
if ($QuestionSet) { $questionsFile = $QuestionSet }
$questions = Get-Questions (Read-ProjectFile $questionsFile)
if ($Only) {
    $wanted = @($Only -split '[,\s]+' | Where-Object { $_ } | ForEach-Object { [int]$_ })
    $questions = @($questions | Where-Object { $wanted -contains $_.Number })
}
if ($questions.Count -eq 0) { throw 'No questions found.' }

Write-Host ("Running {0} questions from {1} | backend: {2} | model: {3} | prompt: {4}" -f `
    $questions.Count, $questionsFile, $Settings.backend, $Settings.model, $Settings.system_prompt)
Write-Host ''

$results = New-Object System.Collections.Generic.List[object]
foreach ($q in $questions) {
    $system = $PromptTemplate.Replace('{{company_facts}}', $Facts).Replace('{{current_datetime}}', $q.CallTime)
    $reply = ''; $verdict = 'ERROR'; $reason = ''
    try {
        $reply = Invoke-WithRetry { Invoke-Model $system $q.Question $Settings.model }
        $judgeInput = "Question: $($q.Question)`nType: $($q.Kind)`nCall time: $($q.CallTime)`n" +
                      "Expected answer: $($q.Expected)`n`nReceptionist's reply:`n$reply"
        $judgeOut = Invoke-WithRetry { Invoke-Model $JudgeSystem $judgeInput $Settings.judge_model }
        if ($judgeOut -match '(?m)^\W*(PASS|FAIL)\b') { $verdict = $Matches[1] } else { $reason = "Could not read the grade: $judgeOut" }
        if ($judgeOut -match '(?m)^\W*Reason\W*\s*(.+)$') { $reason = $Matches[1].Trim() }
    } catch {
        $reason = $_.Exception.Message
    }
    $results.Add([pscustomobject]@{
        Number = $q.Number; Kind = $q.Kind; Question = $q.Question; CallTime = $q.CallTime
        Expected = $q.Expected; Reply = $reply; Verdict = $verdict; Reason = $reason
    })
    $color = 'Red'; if ($verdict -eq 'PASS') { $color = 'Green' }
    Write-Host ("[{0,2}] {1,-5} {2}" -f $q.Number, $verdict, $q.Question) -ForegroundColor $color
}

# ---------------------------------------------------------------------------
# Score and report
# ---------------------------------------------------------------------------

function Get-Score([string]$Kind) {
    $all = 0; $passed = 0
    foreach ($r in $results) {
        if ($Kind -and $r.Kind -ne $Kind) { continue }
        $all++
        if ($r.Verdict -eq 'PASS') { $passed++ }
    }
    return "$passed/$all"
}

$total   = Get-Score ''
$answers = Get-Score 'ANSWER'
$handoff = Get-Score 'HANDOFF'

Write-Host ''
Write-Host "Score: $total   (answer: $answers, handoff: $handoff)"

$stamp = Get-Date -Format 'yyyy-MM-dd_HHmm'
$resultsDir = Join-Path $PSScriptRoot 'results'
New-Item -ItemType Directory -Force $resultsDir | Out-Null
$setName = [IO.Path]::GetFileNameWithoutExtension($questionsFile)
$promptName = Split-Path (Split-Path $Settings.system_prompt -Parent) -Leaf
$reportPath = Join-Path $resultsDir "${stamp}_${promptName}_$setName.md"

$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine("# Eval run $stamp")
[void]$sb.AppendLine('')
[void]$sb.AppendLine("- Score: **$total** (answer: $answers, handoff: $handoff)")
[void]$sb.AppendLine("- Backend: $($Settings.backend)")
[void]$sb.AppendLine("- Model: $($Settings.model) (judge: $($Settings.judge_model))")
[void]$sb.AppendLine("- System prompt: $($Settings.system_prompt)")
[void]$sb.AppendLine("- Questions: $questionsFile")
[void]$sb.AppendLine('')
foreach ($r in $results) {
    [void]$sb.AppendLine("## $($r.Number). $($r.Verdict): `"$($r.Question)`"")
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine("- Type: $($r.Kind)   Call time: $($r.CallTime)")
    [void]$sb.AppendLine("- Expected: $($r.Expected)")
    [void]$sb.AppendLine("- Judge: $($r.Reason)")
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('Reply:')
    [void]$sb.AppendLine('')
    foreach ($l in ($r.Reply -split "`r?`n")) { [void]$sb.AppendLine("> $l") }
    [void]$sb.AppendLine('')
}
[IO.File]::WriteAllText($reportPath, $sb.ToString(), $Utf8)
Write-Host "Report saved: $reportPath"
