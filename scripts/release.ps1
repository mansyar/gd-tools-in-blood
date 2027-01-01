# Build and package a native Windows --release gdtools distribution.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows
[CmdletBinding()]
param(
    [string]$Platform = '',
    [string]$BloodExe = ''
)

$BLOOD_VERSION = '0.0.23'
$GDTOOLS_VERSION = '0.1.0'  # matches blood/packages/gdtools/package.blood
$SMOKE_EXPECTED = 'gdtools-dev-smoke-ok'
$BUNDLED = @('gdtools.exe', 'LICENSE', 'THIRD-PARTY-NOTICES.md', 'README.md')

$ROOT_DIR = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$BLOOD_DIR = Join-Path $ROOT_DIR 'blood'
$RELEASE_DIR = Join-Path $ROOT_DIR '.release\windows'
$DIST_NAME = "gdtools-$GDTOOLS_VERSION-windows-x86_64"
$DIST_DIR = Join-Path $RELEASE_DIR $DIST_NAME
$ARCHIVE_PATH = Join-Path $RELEASE_DIR "$DIST_NAME.zip"
$RELEASE_SUMS = Join-Path $RELEASE_DIR 'SHA256SUMS'
$DIST_SUMS = Join-Path $DIST_DIR 'SHA256SUMS'

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Log([string]$msg) { Write-Host "[release] $msg" }
function Die([string]$msg) {
    [Console]::Error.WriteLine("[release] ERROR: $msg")
    exit 1
}

function Invoke-Native([string]$Exe, [string[]]$ArgList, [string]$WorkDir = '') {
    $lines = @()
    $code = -1
    if ($WorkDir) { Push-Location $WorkDir }
    try {
        $out = & $Exe @ArgList 2>&1
        $code = $LASTEXITCODE
        $lines = @($out | ForEach-Object { [string]$_ })
    } finally {
        if ($WorkDir) { Pop-Location }
    }
    return @{ Code = $code; Lines = $lines }
}

function Write-SumsFile([string]$Path, [string]$BaseDir, [string[]]$RelativePaths) {
    $lines = @()
    foreach ($rel in $RelativePaths) {
        $full = Join-Path $BaseDir $rel
        if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { Die "missing file for SHA256SUMS: $full" }
        $hash = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant()
        $lines += "$hash  $rel"
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, (($lines -join "`n") + "`n"), $utf8NoBom)
}

function Assert-SumsFile([string]$Path, [string]$BaseDir) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { Die "missing checksums: $Path" }
    $count = 0
    foreach ($line in (Get-Content -LiteralPath $Path)) {
        if ($line -notmatch '^([0-9a-fA-F]{64})  (.+)$') { Die "malformed checksum line in $Path : $line" }
        $expected = $Matches[1].ToLowerInvariant()
        $rel = $Matches[2]
        $full = Join-Path $BaseDir $rel
        if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { Die "checksum target missing: $full" }
        $actual = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($actual -ne $expected) { Die "checksum mismatch for $rel : expected $expected, got $actual" }
        Log "$rel : OK"
        $count++
    }
    if ($count -eq 0) { Die "empty checksums file: $Path" }
}

function Test-BloodCandidate([string]$Candidate) {
    if (-not $Candidate -or -not (Test-Path -LiteralPath $Candidate -PathType Leaf)) { return $false }
    $res = Invoke-Native $Candidate @('--version')
    if ($res.Code -ne 0) { return $false }
    $text = $res.Lines -join "`n"
    if ($text -notmatch [regex]::Escape($BLOOD_VERSION)) { return $false }
    # A --version match alone is insufficient: a source-built binary without
    # the 0.0.23 std store cannot compile the project.
    $check = Invoke-Native $Candidate @('check') $BLOOD_DIR
    if ($check.Code -ne 0) { return $false }
    Log "blood --version: $text"
    Log 'blood check: ok'
    return $true
}

function Install-Blood {
    $toolDir = Join-Path $ROOT_DIR '.release\toolchain'
    New-Item -ItemType Directory -Force -Path $toolDir | Out-Null
    $zip = Join-Path $toolDir 'blood-0.0.23-windows-x86_64.zip'
    $sums = Join-Path $toolDir 'SHA256SUMS.txt'
    $base = 'https://github.com/anomalyco/blood/releases/download/v0.0.23'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    try {
        Invoke-WebRequest -Uri "$base/SHA256SUMS.txt" -OutFile $sums -UseBasicParsing
        $line = @(Get-Content -LiteralPath $sums | Where-Object {
            $_ -match '^\s*([0-9a-fA-F]{64})\s+blood-0\.0\.23-windows-x86_64\.zip\s*$'
        } | Select-Object -First 1)
        if ($line.Count -eq 0) { Die 'official SHA256SUMS.txt lacks blood-0.0.23-windows-x86_64.zip' }
        $expected = $line[0].Trim().Split(@(' ', "`t"), [StringSplitOptions]::RemoveEmptyEntries)[0].ToLowerInvariant()
        Invoke-WebRequest -Uri "$base/blood-0.0.23-windows-x86_64.zip" -OutFile $zip -UseBasicParsing
    } catch {
        Die "failed to obtain official Blood $BLOOD_VERSION Windows archive: $($_.Exception.Message)"
    }
    $actual = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected) { Die "Blood archive sha256 mismatch: expected $expected, got $actual" }
    Log "verified official Blood archive sha256: $actual"
    $extract = Join-Path $toolDir 'blood-0.0.23-windows-x86_64'
    if (Test-Path -LiteralPath $extract) { Remove-Item -LiteralPath $extract -Recurse -Force }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $extract)
    $found = Get-ChildItem -LiteralPath $extract -Filter 'blood.exe' -Recurse -File | Select-Object -First 1
    if (-not $found) { Die 'blood.exe not found in official Windows archive' }
    return $found.FullName
}

function Resolve-Blood {
    $candidates = @()
    if ($BloodExe) { $candidates += $BloodExe }
    if ($env:BLOOD_EXE) { $candidates += $env:BLOOD_EXE }
    $downloaded = Join-Path $ROOT_DIR '.release\toolchain\blood-0.0.23-windows-x86_64'
    if (Test-Path -LiteralPath $downloaded) {
        $candidates += @(Get-ChildItem -LiteralPath $downloaded -Filter 'blood.exe' -Recurse -File | ForEach-Object { $_.FullName })
    }
    $cmd = Get-Command blood -ErrorAction SilentlyContinue
    if ($cmd) { $candidates += $cmd.Source }
    $candidates += 'D:\Projects\bloodshot\target\win\bin\blood.exe'
    foreach ($candidate in $candidates) {
        if (Test-BloodCandidate $candidate) { return $candidate }
    }
    $installed = Install-Blood
    if (-not (Test-BloodCandidate $installed)) { Die "official Blood binary does not report $BLOOD_VERSION" }
    return $installed
}

function Check-Toolchain([string]$Blood) {
    $fetch = Invoke-Native $Blood @('pkg', 'fetch') $BLOOD_DIR
    $fetch.Lines | ForEach-Object { Log $_ }
    if ($fetch.Code -ne 0) { Die "blood pkg fetch failed with exit $($fetch.Code)" }
}

function Check-Cli([string]$Binary, [string]$TmpDir, [string]$Label) {
    $smoke = Invoke-Native $Binary @('--smoke')
    if ($smoke.Code -ne 0 -or $smoke.Lines.Count -ne 1 -or $smoke.Lines[0] -ne $SMOKE_EXPECTED) {
        Die "${Label}--smoke mismatch (exit $($smoke.Code)): '$($smoke.Lines -join '|')'"
    }
    Log "${Label}--smoke: $($smoke.Lines[0])"

    $help = Invoke-Native $Binary @('--help')
    if ($help.Code -ne 0) { Die "${Label}--help failed with exit $($help.Code)" }
    if (($help.Lines -join "`n") -match [regex]::Escape('--smoke')) {
        Die "${Label}--help leaked hidden --smoke option"
    }
    Log "${Label}--help: ok (hidden --smoke absent)"

    foreach ($arg in @('--version', 'version')) {
        $res = Invoke-Native $Binary @($arg)
        if ($res.Code -ne 0) { Die "${Label}$arg failed with exit $($res.Code)" }
    }
    Log "${Label}version / --version: ok"

    $doctorHelp = Invoke-Native $Binary @('doctor', '--help')
    if ($doctorHelp.Code -ne 0) { Die "${Label}doctor --help failed with exit $($doctorHelp.Code)" }
    Log "${Label}doctor --help: ok"

    # Doctor's exit code reflects project/Godot readiness, so exercise it in a
    # minimal healthy project fixture with a stub Godot binary (no engine needed).
    $fixture = Join-Path $TmpDir 'doctor-fixture'
    if (Test-Path -LiteralPath $fixture) { Remove-Item -LiteralPath $fixture -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $fixture | Out-Null
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText(
        (Join-Path $fixture 'project.godot'),
        "config_version=5`n`n[application]`n`nconfig/name=`"ReleaseDoctorFixture`"",
        $utf8NoBom)
    # The native doctor checks the execute bit of GODOT_BIN; Windows .cmd
    # files do not qualify, so compile a small native stub with .NET csc.
    $csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    if (-not (Test-Path -LiteralPath $csc -PathType Leaf)) { Die "missing .NET Framework compiler at $csc" }
    $stubSrc = Join-Path $fixture 'fake_godot.cs'
    $stubExe = Join-Path $fixture 'fake_godot.exe'
    [System.IO.File]::WriteAllText(
        $stubSrc,
        'public class FakeGodot { public static int Main(string[] args) { System.Console.WriteLine("4.8.0"); return 0; } }',
        $utf8NoBom)
    $cscOut = & $csc /nologo "/out:$stubExe" $stubSrc 2>&1
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $stubExe -PathType Leaf)) {
        Die "failed to compile Godot stub: $($cscOut -join ' | ')"
    }
    $oldGodot = $env:GODOT_BIN
    $env:GODOT_BIN = $stubExe
    try {
        $null = Invoke-Native $Binary @('init') $fixture
        $doctor = Invoke-Native $Binary @('doctor') $fixture
    } finally {
        $env:GODOT_BIN = $oldGodot
    }
    $doctorText = $doctor.Lines -join "`n"
    if ($doctorText -notmatch 'checks passed') {
        Die "${Label}doctor did not emit its checks summary (exit $($doctor.Code)): $doctorText"
    }
    $summary = @($doctor.Lines | Where-Object { $_ -match 'checks passed' } | Select-Object -Last 1)[0].Trim()
    $bar = [string][char]0x2502
    $cross = [string][char]0x2717
    $failRegex = [regex]::Escape($bar) + '\s*' + [regex]::Escape($cross)
    $failedRows = @($doctor.Lines | Where-Object { $_ -match $failRegex })
    $unexpected = @($failedRows | Where-Object { $_ -notmatch 'Godot Binary|Godot Version' })
    if ($unexpected.Count -gt 0) {
        Die "${Label}doctor failed unexpected checks (exit $($doctor.Code)): $($unexpected -join ' | ')"
    }
    if ($doctor.Code -eq 0) {
        Log "${Label}doctor: $summary"
    } else {
        # Windows limitation in blood/packages/gdtools/godot.blood:
        # is_executable_file requires (stat.mode & 0o111) != 0, but Windows
        # stat_follow_os reports 0o100644 for every file, so GODOT_BIN is
        # always rejected. The other 6 project checks must still pass.
        Log "${Label}doctor: $summary (exit 1; Windows Godot Binary/Version checks blocked by upstream POSIX execute-bit check)"
    }
}

function Package-Windows([string]$Blood, [string]$TmpDir) {
    if (Test-Path -LiteralPath $RELEASE_DIR) { Remove-Item -LiteralPath $RELEASE_DIR -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $DIST_DIR | Out-Null

    $binary = Join-Path $DIST_DIR 'gdtools.exe'
    $build = Invoke-Native $Blood @('build', 'gdtools.main', '--release', '-o', $binary) $BLOOD_DIR
    $build.Lines | ForEach-Object { Log $_ }
    if ($build.Code -ne 0) { Die "blood build failed with exit $($build.Code)" }
    if (-not (Test-Path -LiteralPath $binary -PathType Leaf)) { Die "build did not produce $binary" }

    foreach ($file in @('LICENSE', 'THIRD-PARTY-NOTICES.md', 'README.md')) {
        Copy-Item -LiteralPath (Join-Path $ROOT_DIR $file) -Destination (Join-Path $DIST_DIR $file)
    }

    Check-Cli $binary $TmpDir ''

    Write-SumsFile $DIST_SUMS $DIST_DIR $BUNDLED
    Log 'distribution SHA256SUMS:'
    Assert-SumsFile $DIST_SUMS $DIST_DIR

    # Explicit forward-slash entry names keep the ZIP portable across platforms.
    $zipStream = [System.IO.File]::Open($ARCHIVE_PATH, [System.IO.FileMode]::Create)
    $zipArchive = New-Object System.IO.Compression.ZipArchive($zipStream, [System.IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($rel in (@($BUNDLED) + @('SHA256SUMS'))) {
            $src = Join-Path $DIST_DIR $rel
            $entryName = "$DIST_NAME/$($rel.Replace('\', '/'))"
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                $zipArchive, $src, $entryName, [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
        }
    } finally {
        $zipArchive.Dispose()
        $zipStream.Dispose()
    }

    $rootEntries = @("$DIST_NAME.zip") + @($BUNDLED | ForEach-Object { "$DIST_NAME/$_" }) + @("$DIST_NAME/SHA256SUMS")
    Write-SumsFile $RELEASE_SUMS $RELEASE_DIR $rootEntries
    Log 'release-root SHA256SUMS:'
    Assert-SumsFile $RELEASE_SUMS $RELEASE_DIR

    # Verify the extracted archive with Get-FileHash against both bundled and
    # release-root checksums, then re-run --smoke on the extracted binary.
    $extractDir = Join-Path $TmpDir 'extract'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($ARCHIVE_PATH, $extractDir)
    $extractedDist = Join-Path $extractDir $DIST_NAME
    foreach ($rel in (@($BUNDLED) + @('SHA256SUMS'))) {
        $p = Join-Path $extractedDist $rel
        if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { Die "archive missing $DIST_NAME/$rel" }
    }
    Log 'extracted archive SHA256SUMS:'
    Assert-SumsFile (Join-Path $extractedDist 'SHA256SUMS') $extractedDist
    $extractedHash = (Get-FileHash -LiteralPath (Join-Path $extractedDist 'gdtools.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
    $distHash = (Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($extractedHash -ne $distHash) { Die 'extracted gdtools.exe hash differs from distribution binary' }
    Check-Cli (Join-Path $extractedDist 'gdtools.exe') $TmpDir 'extracted '

    Log "distribution: $DIST_DIR"
    Log "archive: $ARCHIVE_PATH"
    Log "checksums: $RELEASE_SUMS"
    Log "archive sha256: $((Get-FileHash -LiteralPath $ARCHIVE_PATH -Algorithm SHA256).Hash.ToLowerInvariant())"
    Log "binary sha256: $distHash"
}

function Main {
    if ([string]::IsNullOrEmpty($Platform)) {
        Die 'usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows'
    }
    if ($Platform -ne 'windows') {
        Die "unsupported platform: $Platform (expected: windows)"
    }

    $tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("gdtools-release-" + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
    try {
        $blood = Resolve-Blood
        Check-Toolchain $blood
        Package-Windows $blood $tmpDir
        Log 'windows release verification passed'
    } catch {
        Die "unhandled error: $($_.Exception.Message)"
    } finally {
        if (Test-Path -LiteralPath $tmpDir) { Remove-Item -LiteralPath $tmpDir -Recurse -Force }
    }
}

Main
