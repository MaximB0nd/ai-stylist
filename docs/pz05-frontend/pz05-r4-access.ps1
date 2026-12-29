param(
    [Parameter(Mandatory = $true)]
    [string[]]$ComposeArgs,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9._+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')]
    [string]$MemberEmail,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9._+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')]
    [string]$OwnerEmail
)

$ErrorActionPreference = 'Stop'
if ($ComposeArgs -notcontains 'ai-stylist-pz05-r3') {
    throw 'Use the Compose arguments for the isolated ai-stylist-pz05-r3 project.'
}
$baseUrl = 'http://localhost:8080'
$albumId = '40100500-0000-4000-8000-000000000004'
if ($MemberEmail -eq $ownerEmail) {
    throw 'The member and fixture owner must be different accounts.'
}

function Read-TestSession([string]$Email) {
    $password = Read-Host "Password for $Email" -AsSecureString
    try {
        $payload = @{
            email = $Email
            password = [System.Net.NetworkCredential]::new('', $password).Password
        } | ConvertTo-Json -Compress
        $login = Invoke-RestMethod -Uri "$baseUrl/api/v1/auth/login" -Method Post -ContentType 'application/json' -Body $payload
        return @{ Authorization = "Bearer $($login.access_token)" }
    } finally {
        $password.Dispose()
    }
}

function Test-Access(
    [string]$Category, [string]$Action, [string]$Path, [int]$Expected,
    [hashtable]$Headers = @{}
) {
    try {
        $status = [int](Invoke-WebRequest -UseBasicParsing -Uri "$baseUrl$Path" -Headers $Headers).StatusCode
    } catch {
        if ($null -eq $_.Exception.Response) { throw }
        $status = [int]$_.Exception.Response.StatusCode
    }
    [pscustomobject]@{
        Category = $Category
        Action = $Action
        Endpoint = "GET $Path"
        Expected = $Expected
        Actual = $status
        Result = if ($status -eq $Expected) { 'PASS' } else { 'FAIL' }
    }
}

$ownerHeaders = Read-TestSession $ownerEmail
$memberHeaders = Read-TestSession $memberEmail
$dbInfo = @(docker compose @ComposeArgs exec -T db printenv POSTGRES_USER POSTGRES_DB)
if ($LASTEXITCODE -ne 0 -or $dbInfo.Count -ne 2) { throw 'Could not read the test database name and user.' }

$fixture = @"
INSERT INTO albums (id, user_id, generation_id, title, situation, status, total_photos)
SELECT '$albumId', id, gen_random_uuid(), 'R4 fixture album', 'office', 'COMPLETED', 0
FROM users WHERE email = '$ownerEmail'
ON CONFLICT (id) DO NOTHING;
SELECT 'Fixture owner verified: ' || u.email
FROM albums AS a JOIN users AS u ON u.id = a.user_id
WHERE a.id = '$albumId' AND u.email = '$ownerEmail';
"@
$fixtureResult = $fixture | docker compose @ComposeArgs exec -T db psql -X -qAt -U $dbInfo[0] -d $dbInfo[1] -v ON_ERROR_STOP=1
if ($LASTEXITCODE -ne 0 -or $fixtureResult -notcontains "Fixture owner verified: $ownerEmail") {
    throw 'The test album could not be verified.'
}

$version = docker compose @ComposeArgs exec -T frontend uv run --no-sync python generation_lab.py --version
if ($LASTEXITCODE -ne 0) { throw 'Could not read installed frontend version.' }
"Installed frontend: $version"
"Fixture owner: $ownerEmail"
"Fixture album id: $albumId"
$results = @(
    Test-Access 'Guest' 'Open the home page' '/' 200
    Test-Access 'Guest' 'Read the account profile' '/api/v1/auth/me' 401
    Test-Access 'Signed-in member' 'Read own profile' '/api/v1/auth/me' 200 $memberHeaders
    Test-Access 'Signed-in member' 'Read the owner fixture album' "/api/v1/albums/$albumId" 403 $memberHeaders
    Test-Access 'Fixture owner' 'Read own fixture album' "/api/v1/albums/$albumId" 200 $ownerHeaders
)
$results | Format-Table Category,Action,Expected,Actual,Result -AutoSize
if ($results.Result -contains 'FAIL') { throw 'A permission check differed from the expected status.' }




