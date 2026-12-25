/* Checked F3 package positions only. No register writes or pin initialization. */
#pragma once
#if (defined(S1)+defined(T3)+defined(RX))!=1
#error Select one F3 board
#endif
#ifdef S1
#define MGX_PIN_SDA 1 /* PB9 */
#define MGX_PIN_RESET_N 2 /* PC14 */
#define MGX_PIN_TYPE 3 /* PC15 */
#define MGX_PIN_V33 4 /* VDD */
#define MGX_PIN_GND 5 /* VSS */
#define MGX_PIN_NRST 6 /* NRST */
#define MGX_PIN_ADC_V1 7 /* PA0 */
#define MGX_PIN_ADC_I1 8 /* PA1 */
#define MGX_PIN_LTE_TX 9 /* PA2 */
#define MGX_PIN_LTE_RX 10 /* PA3 */
#define MGX_PIN_TEMP 13 /* PA6 */
#define MGX_PIN_SUPPLY_OK 14 /* PA7 */
#define MGX_PIN_WD_PULSE 17 /* PB2 */
#define MGX_PIN_TX_EN 18 /* PA8 */
#define MGX_PIN_UART_TX 19 /* PA9 */
#define MGX_PIN_HEART 20 /* PC6 */
#define MGX_PIN_UART_RX 21 /* PA10 */
#define MGX_PIN_LTE_EN 22 /* PA11 */
#define MGX_PIN_FAULT_IN 23 /* PA12 */
#define MGX_PIN_SWDIO 24 /* PA13 */
#define MGX_PIN_SWCLK 25 /* PA14 */
#define MGX_PIN_PERMIT 26 /* PA15 */
#define MGX_PIN_RUN_REQ 27 /* PB3 */
#define MGX_PIN_AUX_FB 28 /* PB4 */
#define MGX_PIN_MODE_AUTO 29 /* PB5 */
#define MGX_PIN_START_N 30 /* PB6 */
#define MGX_PIN_STOP_OK 31 /* PB7 */
#define MGX_PIN_SCL 32 /* PB8 */
#endif
#ifdef T3
#define MGX_PIN_SDA 1 /* PB9 */
#define MGX_PIN_RESET_N 2 /* PC14 */
#define MGX_PIN_TYPE 3 /* PC15 */
#define MGX_PIN_V33 4 /* VDD */
#define MGX_PIN_GND 5 /* VSS */
#define MGX_PIN_NRST 6 /* NRST */
#define MGX_PIN_ADC_V1 7 /* PA0 */
#define MGX_PIN_ADC_I1 8 /* PA1 */
#define MGX_PIN_LTE_TX 9 /* PA2 */
#define MGX_PIN_LTE_RX 10 /* PA3 */
#define MGX_PIN_ADC_V3 11 /* PA4 */
#define MGX_PIN_ADC_I3 12 /* PA5 */
#define MGX_PIN_TEMP 13 /* PA6 */
#define MGX_PIN_SUPPLY_OK 14 /* PA7 */
#define MGX_PIN_ADC_V2 15 /* PB0 */
#define MGX_PIN_ADC_I2 16 /* PB1 */
#define MGX_PIN_WD_PULSE 17 /* PB2 */
#define MGX_PIN_TX_EN 18 /* PA8 */
#define MGX_PIN_UART_TX 19 /* PA9 */
#define MGX_PIN_HEART 20 /* PC6 */
#define MGX_PIN_UART_RX 21 /* PA10 */
#define MGX_PIN_LTE_EN 22 /* PA11 */
#define MGX_PIN_FAULT_IN 23 /* PA12 */
#define MGX_PIN_SWDIO 24 /* PA13 */
#define MGX_PIN_SWCLK 25 /* PA14 */
#define MGX_PIN_PERMIT 26 /* PA15 */
#define MGX_PIN_RUN_REQ 27 /* PB3 */
#define MGX_PIN_AUX_FB 28 /* PB4 */
#define MGX_PIN_MODE_AUTO 29 /* PB5 */
#define MGX_PIN_START_N 30 /* PB6 */
#define MGX_PIN_STOP_OK 31 /* PB7 */
#define MGX_PIN_SCL 32 /* PB8 */
#endif
#ifdef RX
#define MGX_PIN_UPS_SDA 1 /* PB9 */
#define MGX_PIN_V33 4 /* VDD */
#define MGX_PIN_GND 5 /* VSS */
#define MGX_PIN_NRST 6 /* NRST */
#define MGX_PIN_LTE_TX 9 /* PA2 */
#define MGX_PIN_LTE_RX 10 /* PA3 */
#define MGX_PIN_CHARGE_N 11 /* PA4 */
#define MGX_PIN_WD_PULSE 12 /* PA5 */
#define MGX_PIN_SOUND 13 /* PA6 */
#define MGX_PIN_STOP_N 14 /* PA7 */
#define MGX_PIN_START_N 15 /* PB0 */
#define MGX_PIN_MUTE_N 16 /* PB1 */
#define MGX_PIN_LTE_EN 17 /* PB2 */
#define MGX_PIN_UART_TX 19 /* PA9 */
#define MGX_PIN_HEART 20 /* PC6 */
#define MGX_PIN_UART_RX 21 /* PA10 */
#define MGX_PIN_ALARM 22 /* PA11 */
#define MGX_PIN_SWDIO 24 /* PA13 */
#define MGX_PIN_SWCLK 25 /* PA14 */
#define MGX_PIN_UPS_SCL 32 /* PB8 */
#endif
