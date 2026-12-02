param(
    [ValidateSet('run','test','analyze','build','doctor','integration')]
    [string]$Action = 'run',
    [string]$ApiBaseUrl = 'http://10.0.2.2:8017',
    [string]$Device = 'emulator-5554'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
if (Test-Path 'R:\') {
    # Вывод subst.exe с кириллицей в пути искажается кодировкой консоли,
    # поэтому проверяем, что R: — эта же папка, по самому файлу скрипта.
    $marker = 'R:\scripts\mobile.ps1'
    $same = (Test-Path $marker) -and ((Get-FileHash $marker).Hash -eq (Get-FileHash $PSCommandPath).Hash)
    if (-not $same) {
        throw 'R: is already in use. Choose a free drive in scripts/mobile.ps1.'
    }
} else {
    & subst.exe R: $projectRoot
    if ($LASTEXITCODE -ne 0) { throw 'Could not map project to R:.' }
}
$flutterCommand = 'R:\.tools\flutter\bin\flutter.bat'
if (-not (Test-Path $flutterCommand)) { $flutterCommand = (Get-Command flutter -ErrorAction Stop).Source }
$env:CI = 'true'
Push-Location 'R:\mobile'
try {
    switch ($Action) {
        'doctor' { & $flutterCommand doctor -v }
        'test' { & $flutterCommand test }
        'analyze' { & $flutterCommand analyze }
        'build' { & $flutterCommand build apk --debug "--dart-define=API_BASE_URL=$ApiBaseUrl" }
        'integration' { & $flutterCommand drive --driver=test_driver/integration_test.dart --target=integration_test/app_test.dart -d $Device "--dart-define=API_BASE_URL=$ApiBaseUrl" }
        default { & $flutterCommand run -d $Device "--dart-define=API_BASE_URL=$ApiBaseUrl" }
    }
    $resultCode = $LASTEXITCODE
} finally { Pop-Location }
exit $resultCode
