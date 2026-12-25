param([switch]$Rebuild,[switch]$Browser,[switch]$Emulate)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 if(!$env:MGX_PY){
   $candidate=Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Get-Command node).Source))) 'python\python.exe'
   if(Test-Path $candidate){$env:MGX_PY=$candidate}else{$env:MGX_PY='python'}
 }
 if($Rebuild){& .\build.ps1 | Tee-Object -FilePath out/build.txt}
 if($Emulate){
   & $env:MGX_PY firmware/emulate.py | Tee-Object -FilePath out/emulation.txt
   if($LASTEXITCODE){throw 'Device emulator failed'}
   & $env:MGX_PY firmware/virtual_uart.py
   if($LASTEXITCODE){throw 'Three-board UART test failed'}
 }
 node service/check-telemetry.mjs
 if($LASTEXITCODE){throw 'Wire tests failed'}
 node service/check-farmer.mjs | Tee-Object -FilePath out/farmer.txt
 if($LASTEXITCODE){throw 'Farmer checks failed'}
 node service/check-review.mjs | Tee-Object -FilePath out/review.txt
 if($LASTEXITCODE){throw 'Review regression checks failed'}
 node service/check-relay.mjs | Tee-Object -FilePath out/relay.txt
 if($LASTEXITCODE){throw 'Fleet check failed'}
 node service/check.mjs | Tee-Object -FilePath out/checks.txt
 if($LASTEXITCODE){throw 'Controller or service checks failed'}
 if($Browser){
   node service/check-browser.mjs | Tee-Object -FilePath out/browser.txt
   if($LASTEXITCODE){throw 'Browser checks failed'}
 }
} finally {Pop-Location}
