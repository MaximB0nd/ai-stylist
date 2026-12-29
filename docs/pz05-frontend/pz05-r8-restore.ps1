param([Parameter(Mandatory = $true)][string[]]$ComposeArgs)

$ErrorActionPreference = 'Stop'
if ($ComposeArgs -notcontains 'ai-stylist-pz05-r3') {
    throw 'Use the Compose arguments for the isolated ai-stylist-pz05-r3 project.'
}

$version = docker compose @ComposeArgs exec -T frontend uv run --no-sync python generation_lab.py --version
if ($LASTEXITCODE -ne 0 -or $version -notlike '1.0.1+*') {
    throw 'The updated frontend version 1.0.1 must be running.'
}

$dbInfo = @(docker compose @ComposeArgs exec -T db printenv POSTGRES_USER POSTGRES_DB)
if ($LASTEXITCODE -ne 0 -or $dbInfo.Count -ne 2) {
    throw 'Could not identify the test database.'
}

function Invoke-TestSql([string]$Sql) {
    $result = $Sql | docker compose @ComposeArgs exec -T db psql -X -qAt -U $dbInfo[0] -d $dbInfo[1] -v ON_ERROR_STOP=1
    if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL command failed.' }
    return ($result -join [Environment]::NewLine)
}

$albumId = '40100500-0000-4000-8000-000000000004'
$readAlbum = "SELECT to_jsonb(a)::text FROM albums AS a WHERE a.id = '$albumId';"
$original = Invoke-TestSql $readAlbum
if (-not $original) { throw 'The fixture album from R4 is missing.' }
$originalTitle = ($original | ConvertFrom-Json).title
if ($originalTitle -ne 'R4 fixture album') {
    throw 'The fixture title differs from its original value. Keep the existing backup and inspect the state before retrying.'
}

$backupName = 'pz05-r8-album-' + (Get-Date -Format 'yyyyMMdd-HHmmssfff') + '.json'
$backupPath = Join-Path ([IO.Path]::GetTempPath()) $backupName
[IO.File]::WriteAllText($backupPath, $original, [Text.UTF8Encoding]::new($false))
$saved = [IO.File]::ReadAllText($backupPath)
if ($saved -cne $original) { throw 'The saved file does not match the database record.' }
$backupHash = (Get-FileHash -LiteralPath $backupPath -Algorithm SHA256).Hash
$savedAsBase64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($saved))
$restoreSql = @"
WITH backup AS (
    SELECT convert_from(decode('$savedAsBase64', 'base64'), 'UTF8')::jsonb AS album
)
UPDATE albums AS a
SET title = backup.album->>'title'
FROM backup
WHERE a.id = '$albumId'
  AND a.id = (backup.album->>'id')::uuid
  AND a.title = 'R8 temporary title';
"@

"Frontend version: $version"
"Album ID: $albumId"
"Backup file: $backupPath"
"Backup SHA-256: $backupHash"
"Before: $originalTitle"

try {
    $null = Invoke-TestSql "UPDATE albums SET title = 'R8 temporary title' WHERE id = '$albumId' AND title = 'R4 fixture album';"
    $changed = Invoke-TestSql $readAlbum
    $changedTitle = ($changed | ConvertFrom-Json).title
    "After change: $changedTitle"
    if ($changedTitle -ne 'R8 temporary title') { throw 'The fixture title did not change.' }
} finally {
    $null = Invoke-TestSql $restoreSql
}

$restored = Invoke-TestSql $readAlbum
"Restored: $(($restored | ConvertFrom-Json).title)"
$match = $restored -ceq $saved
"Full database record matches backup: $match"
if (-not $match) { throw "The restored record differs from the backup. Backup: $backupPath" }
