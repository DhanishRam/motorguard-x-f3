ENTRY(Reset_Handler)
MEMORY {
 FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 64K
 RAM (rw) : ORIGIN = 0x20000000, LENGTH = 8K
}
SECTIONS {
 .vectors : { KEEP(*(.vectors)) } > FLASH
 .text : { *(.text*) *(.rodata*) . = ALIGN(4); } > FLASH
 .ARM.extab : { *(.ARM.extab*) } > FLASH
 .ARM.exidx : { *(.ARM.exidx*) } > FLASH
 .data : { _data = .; *(.data*) . = ALIGN(4); _edata = .; } > RAM AT> FLASH
 _src = LOADADDR(.data);
 .trace (NOLOAD) : { _bss = .; KEEP(*(.trace)) } > RAM
 .meter (NOLOAD) : { KEEP(*(.meter)) } > RAM
 .wire (NOLOAD) : { KEEP(*(.wire)) } > RAM
 .bss (NOLOAD) : { *(.bss*) *(COMMON) . = ALIGN(4); _end = .; } > RAM
 _stack = ORIGIN(RAM) + LENGTH(RAM);
 ASSERT(_end + 2048 <= _stack, "Less than 2 KiB stack")
}
