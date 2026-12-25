$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 if(!$env:MGX_PY){$candidate=Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Get-Command node).Source))) 'python\python.exe'
 if(Test-Path $candidate){$env:MGX_PY=$candidate}else{$env:MGX_PY='python'}}
 node service/bridge.mjs
} finally {Pop-Location}
