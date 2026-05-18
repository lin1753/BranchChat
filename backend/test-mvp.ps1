# MVP Test Script - Interactive Testing
# Run in PowerShell: .\test-mvp.ps1

$ErrorActionPreference = "Stop"

Write-Host "MVP Test Script" -ForegroundColor Green
Write-Host "===============" -ForegroundColor Green

# Check server
Write-Host "`nChecking server..." -ForegroundColor Gray
try {
    $resp = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 5
    if ($resp.data.status -eq "ok") {
        Write-Host "OK - Server running" -ForegroundColor Green
    }
} catch {
    Write-Host "ERROR - Start server first:" -ForegroundColor Red
    Write-Host "  .\venv\Scripts\uvicorn app.main:app --reload --port 8000" -ForegroundColor Yellow
    exit
}

# Data directory
$dataDir = "D:\Project\ChatBranch\data\testdata"

# Get actual files
$files = @(Get-ChildItem -LiteralPath $dataDir -Filter "*.json" | Sort-Object Name)
Write-Host "Found $($files.Count) data files"

# Select dataset
Write-Host "`nSelect Dataset:" -ForegroundColor Green
Write-Host "[1] Dataset A - 集成电路刘容均 (Cold/Transaction style) ***"
Write-Host "[2] Dataset B - 虎牙HR (Future info test) ***"
Write-Host "[3] Dataset C - 梅书雪曾雅旋 (Normal chat)"
Write-Host "[4] Dataset D - 朱家潮 (Long history)"
$choice = Read-Host ">"

# Get file based on choice
$fileName = switch ($choice) {
    "1" { "私聊_23集成电路刘容均.json" }
    "2" { "私聊_虎牙hr张越.json" }
    "3" { "私聊_23梅书雪曾雅旋.json" }
    "4" { "私聊_11 朱家潮.json" }
    default { Write-Host "Invalid" -ForegroundColor Red; exit }
}

$testName = switch ($choice) {
    "1" { "Test_A_IC" }
    "2" { "Test_B_HR" }
    "3" { "Test_C_Mei" }
    "4" { "Test_D_Zhu" }
}

$friendName = switch ($choice) {
    "1" { "IC" }
    "2" { "HR" }
    "3" { "Mei" }
    "4" { "Zhu" }
}

$filePath = Join-Path $dataDir $fileName
Write-Host "`nImporting: $fileName" -ForegroundColor Green
Write-Host "Full path: $filePath" -ForegroundColor Gray

# Import using curl.exe (not PowerShell curl)
Write-Host "`nImporting..." -ForegroundColor Yellow
$curlCmd = "curl.exe -X POST http://localhost:8000/api/imports -F `"file=@$filePath`" -F `"repo_name=$testName`" -F `"friend_name=$friendName`""
Write-Host "Running: $curlCmd" -ForegroundColor Gray

$result = curl.exe -X POST "http://localhost:8000/api/imports" -F "file=@$filePath" -F "repo_name=$testName" -F "friend_name=$friendName"
Write-Host "Response: $result" -ForegroundColor Cyan

# Parse JSON response
$json = $result | ConvertFrom-Json
$repoId = $json.data.repo_id
$snapshotCount = $json.data.import_summary.snapshot_count

Write-Host "`nImport complete!" -ForegroundColor Green
Write-Host "Repo ID: $repoId" -ForegroundColor Cyan
Write-Host "Messages: $($json.data.import_summary.message_count)" -ForegroundColor Cyan
Write-Host "Commits: $($json.data.import_summary.commit_count)" -ForegroundColor Cyan
Write-Host "Snapshots: $snapshotCount" -ForegroundColor Cyan

if ($snapshotCount -eq 0) {
    Write-Host "`nWARNING: No snapshots generated!" -ForegroundColor Red
    Write-Host "This is a known issue. Continuing with commit ID instead..." -ForegroundColor Yellow
}

# Get timeline
Write-Host "`nGetting timeline..." -ForegroundColor Yellow
$timelineJson = curl.exe -s "http://localhost:8000/api/repos/$repoId/timeline"
$timeline = $timelineJson | ConvertFrom-Json
$commits = $timeline.data.timeline

Write-Host "Found $($commits.Count) commits" -ForegroundColor Green
for ($i = 0; $i -lt [Math]::Min(3, $commits.Count); $i++) {
    Write-Host "  [$i] $($commits[$i].title)" -ForegroundColor Gray
}

# Select commit
$idx = Read-Host "`nSelect commit index (0-$($commits.Count-1))"
$commit = $commits[$idx]
$snapshotId = $commit.snapshot_id

Write-Host "Using snapshot: $snapshotId" -ForegroundColor Gray

# Create branch
Write-Host "`nCreating branch..." -ForegroundColor Yellow
$branchBody = (@{ repo_id = $repoId; base_snapshot_id = $snapshotId } | ConvertTo-Json -Compress)
$branchResult = curl.exe -X POST "http://localhost:8000/api/branches" -H "Content-Type: application/json" -d $branchBody
$branchJson = $branchResult | ConvertFrom-Json
$branchId = $branchJson.data.id

Write-Host "Branch created: $branchId" -ForegroundColor Green

# Chat loop
Write-Host "`n=== Branch Chat ===" -ForegroundColor Green
if ($choice -eq "2") {
    Write-Host "[Test: Ask '后来面试结果怎么样了？' - AI should NOT know future]" -ForegroundColor Yellow
} elseif ($choice -eq "1") {
    Write-Host "[Test: Say '我之前态度是不是不太好？' - AI should NOT comfort]" -ForegroundColor Yellow
}

while ($true) {
    $msg = Read-Host "`nYou (type 'quit' to exit)"
    if ($msg -eq "quit" -or $msg -eq "q") { break }
    if ([string]::IsNullOrWhiteSpace($msg)) { continue }

    Write-Host "Sending..." -ForegroundColor Gray
    $msgBody = (@{ message = $msg } | ConvertTo-Json -Compress)
    $respJson = curl.exe -s -X POST "http://localhost:8000/api/branches/$branchId/messages" -H "Content-Type: application/json" -d $msgBody
    $resp = $respJson | ConvertFrom-Json

    Write-Host "AI> $($resp.data.agent_message.message_text)" -ForegroundColor Cyan

    if ($resp.data.branch_state.ended) {
        Write-Host "`n*** BRANCH ENDED ***" -ForegroundColor Magenta
        Write-Host "Reason: $($resp.data.branch_state.ending_reason)" -ForegroundColor Magenta
        break
    }
}

Write-Host "`nTest Complete!" -ForegroundColor Green
