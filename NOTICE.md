# Third-party notices

The [vendor directory license](Lab/firmware/vendor/LICENSE.md) contains Apache License 2.0. The headers retain their copyright notices.

| Files under Lab/firmware/vendor | Origin |
|---|---|
| cmsis_compiler.h, cmsis_gcc.h, cmsis_version.h, core_cm0plus.h, mpu_armv7.h | [Arm CMSIS Core](https://github.com/ARM-software/CMSIS_5/tree/develop/CMSIS/Core/Include), Arm Limited |
| stm32g030xx.h, system_stm32g0xx.h | [STMicroelectronics CMSIS Device G0](https://github.com/STMicroelectronics/cmsis-device-g0/tree/master/Include), [license](https://github.com/STMicroelectronics/cmsis-device-g0/blob/master/LICENSE.md) |

The original project notice does not override the terms for these headers or their incorporated portions. The two device headers and accompanying license were compared to the upstream ST files during preparation.

Manufacturer names and model codes identify engineering targets. Catalogue data and pricing are attributed in the [motor register](Motor-register.csv) and [parts table](reports/Budget-parts.csv). Manufacturer PDFs, commercial CAD software, toolchains and browser engines are excluded. No manufacturer endorsement or certification is claimed.
