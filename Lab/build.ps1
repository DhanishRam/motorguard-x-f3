param([string]$z="$env:TEMP\MGX_C1_build_deps\ziglang\zig.exe")
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 if(!(Test-Path $z)){$z=(Get-Command zig).Source}
 $env:ZIG_LOCAL_CACHE_DIR="$env:TEMP\MGX_F1_cache"
 foreach($k in 'S1','T3','RX'){
   $common=@('-std=c11','-Os','-Wall','-Wextra','-Werror',"-D$k",'-ffreestanding')
   & $z cc @common -target thumb-freestanding-eabi -mcpu=cortex_m0plus -c firmware/runtime.c -o "out/$k.o"
   if($LASTEXITCODE){throw "ARM $k"}
   & $z cc -target thumb-freestanding-eabi -mcpu=cortex_m0plus -nostdlib '-Wl,--gc-sections' '-Wl,--entry=0' '-Wl,-T,firmware/review.ld' "out/$k.o" -o "$env:TEMP/MGX-$k-review.elf"
   if($LASTEXITCODE){throw "Link budget $k"}
   $interpreter=if($env:MGX_PY){$env:MGX_PY}else{'python'}
   & $interpreter firmware/size.py "$env:TEMP/MGX-$k-review.elf" $k
   if($LASTEXITCODE){throw "Invalid ELF $k"}
   Write-Output "PASS $k review link within 64 KiB flash and 6 KiB static RAM"
   & $z cc @common -target wasm32-freestanding -fno-builtin -nostdlib '-Wl,--no-entry' -rdynamic firmware/runtime.c -o "out/$k.wasm"
   if($LASTEXITCODE){throw "WASM $k"}
   & $z cc -std=gnu11 -target thumb-freestanding-eabi -mcpu=cortex_m0plus -Os -Wall -Wextra -Werror -nostdlib -ffreestanding -fno-builtin -ffunction-sections "-D$k" '-Wl,--entry=Reset_Handler' '-Wl,--gc-sections' '-Wl,-T,firmware/device.ld' -s firmware/device.c -o "out/$k-diagnostic.elf"
   if($LASTEXITCODE){throw "Diagnostic $k"}
   $units=@('core','ports','test_transport','test_modem')
   if($k -eq 'RX'){$units+='display'}else{$units+=@('test_controller','test_meter')}
   foreach($unit in $units){
    $flag=if($unit -like 'test_*'){'-DIO_TEST'}else{'-DTEST'}
    & $z cc -std=c11 -Wall -Wextra -Werror "-D$k" $flag "firmware/$unit.c" -o "$env:TEMP\MGX_F1_$k.exe"
    if($LASTEXITCODE){throw "Host $unit"}
    & "$env:TEMP\MGX_F1_$k.exe"
    if($LASTEXITCODE){throw "Test $unit"}
   }
 }
 & $z cc -std=c11 -Wall -Wextra -Werror -DRX firmware/interaction.c -o "$env:TEMP\MGX_F1_interaction.exe"
 if($LASTEXITCODE){throw "Interaction build"}
 & "$env:TEMP\MGX_F1_interaction.exe"
 if($LASTEXITCODE){throw "Interaction check"}
} finally {Pop-Location}


