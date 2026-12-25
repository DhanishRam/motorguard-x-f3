/* Nonbootable size check. Reserve 1 KiB for vectors and 2 KiB for stack.
   The deliberately invalid vector words prohibit normal startup. */
MEMORY {
 FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 64K
 RAM (rw) : ORIGIN = 0x20000000, LENGTH = 6K
}
SECTIONS {
 .reserved : { LONG(0) LONG(0) . = . + 1016; } > FLASH
 .text : { KEEP(*S1.o(.text*)) KEEP(*T3.o(.text*)) KEEP(*RX.o(.text*)) *(.text*) *(.rodata*) } > FLASH
 .ARM.extab : { *(.ARM.extab*) } > FLASH
 .ARM.exidx : { *(.ARM.exidx*) } > FLASH
 .data : { *(.data*) } > RAM AT> FLASH
 .bss (NOLOAD) : { *(.bss*) *(COMMON) } > RAM
}

