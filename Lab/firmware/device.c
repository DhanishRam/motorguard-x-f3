/* STM32G030K8, reset HSI16. Diagnostic build. No actuation or remote start. */
#include "vendor/stm32g030xx.h"
#include "runtime.c"
static volatile uint32_t ms;
#ifndef RX
#include "acquire.h"
#endif
#ifndef MGX_VIRTUAL_UART
#include "modem.h"
#ifdef RX
#define MGX_RADIO
#include "rx_budget.h"
#endif
#endif
static volatile uint8_t ring[256],head,tail;
static volatile unsigned serialFault;
static void modem_irq(void){
 U status=USART2->ISR;
 if(status&(USART_ISR_ORE|USART_ISR_FE|USART_ISR_NE)){
  USART2->ICR=USART_ICR_ORECF|USART_ICR_FECF|USART_ICR_NECF;serialFault++;
 }
 if(status&USART_ISR_RXNE_RXFNE){
  uint8_t ch=USART2->RDR,next=(uint8_t)(head+1);
  if(next==tail)serialFault++;
  else{ring[head]=ch;head=next;}
 }
}
extern uint32_t _stack,_data,_edata,_src,_bss,_end;

static void systick(void){ms++;}
static void fault(void){NVIC_SystemReset();for(;;){}}
#ifndef RX
static void meter_irq(void);
#endif
void Reset_Handler(void);
__attribute__((section(".vectors"),used))
const uintptr_t vectors[48]={(uintptr_t)&_stack,(uintptr_t)Reset_Handler,
 [2 ... 14]=(uintptr_t)fault,[15]=(uintptr_t)systick,[16 ... 31]=(uintptr_t)fault,
#ifdef RX
 [32]=(uintptr_t)fault,
#else
 [32]=(uintptr_t)capture,
#endif
 [33 ... 42]=(uintptr_t)fault,
#ifdef RX
 [43]=(uintptr_t)fault,
#else
 [43]=(uintptr_t)meter_irq,
#endif
 [44]=(uintptr_t)modem_irq,[45 ... 47]=(uintptr_t)fault};
static void mode(GPIO_TypeDef *g,unsigned pin,unsigned m){
 g->MODER=(g->MODER&~(3u<<(pin*2)))|(m<<(pin*2));
}
static void low(GPIO_TypeDef *g,unsigned pin){g->BSRR=1u<<(pin+16);mode(g,pin,1);}
static void af(GPIO_TypeDef *g,unsigned pin,unsigned f){
 unsigned i=pin/8,s=4*(pin%8);
 g->AFR[i]=(g->AFR[i]&~(15u<<s))|(f<<s);mode(g,pin,2);
}
#ifdef RX
#define WD_PORT GPIOA
#define WD_PIN 5
#else
#define WD_PORT GPIOB
#define WD_PIN 2
#endif
static void pins(void){
 RCC->IOPENR|=RCC_IOPENR_GPIOAEN|RCC_IOPENR_GPIOBEN|RCC_IOPENR_GPIOCEN;
 (void)RCC->IOPENR;
#ifndef RX
 low(GPIOB,3);low(GPIOA,15);low(GPIOA,8);
 mode(GPIOA,7,0);mode(GPIOA,12,0);mode(GPIOC,14,0);mode(GPIOC,15,0);
 for(unsigned k=4;k<=7;k++)mode(GPIOB,k,0);
#else
 mode(GPIOA,7,0);mode(GPIOB,0,0);mode(GPIOB,1,0);
#endif
 low(WD_PORT,WD_PIN);
 GPIOB->OTYPER|=(1u<<8)|(1u<<9);
 af(GPIOB,8,6);af(GPIOB,9,6);
 af(GPIOA,2,1);af(GPIOA,3,1);af(GPIOA,9,1);af(GPIOA,10,1);
 RCC->APBENR1|=RCC_APBENR1_I2C1EN|RCC_APBENR1_USART2EN;
 RCC->APBENR2|=RCC_APBENR2_USART1EN;
 (void)RCC->APBENR2;
 USART2->BRR=139;
#ifdef RX
 USART1->BRR=1667;
#else
 USART1->BRR=833;
#endif
 USART1->CR1=USART2->CR1=USART_CR1_RE|USART_CR1_TE|USART_CR1_UE;
 USART2->CR1|=USART_CR1_RXNEIE_RXFNEIE;
 NVIC_SetPriority(USART2_IRQn,2);NVIC_EnableIRQ(USART2_IRQn);
 I2C1->TIMINGR=0x30421115u;
 I2C1->CR1=I2C_CR1_PE;
}
static bool waitbus(uint32_t bit,uint32_t start){
 for(unsigned n=0;n<90000;n++){
  uint32_t status=I2C1->ISR;
  if(status&(I2C_ISR_NACKF|I2C_ISR_BERR|I2C_ISR_ARLO|I2C_ISR_OVR))break;
  if(status&bit)return true;
  if(ms-start>=10)break;
 }
 I2C1->CR1=0;__NOP();__NOP();__NOP();I2C1->CR1=I2C_CR1_PE;
 return false;
}
static bool readreg(unsigned addr,unsigned reg,unsigned prefix,uint8_t *buf,unsigned n){
 if(!n||n>64||!buf||addr>127||!prefix||prefix>2)return false;
 uint32_t start=ms;
 if(I2C1->ISR&I2C_ISR_BUSY)return false;
 I2C1->ICR=I2C_ICR_STOPCF|I2C_ICR_NACKCF;
 I2C1->CR2=(addr<<1)|(prefix<<16)|I2C_CR2_START;
 while(prefix){if(!waitbus(I2C_ISR_TXIS,start))return false;I2C1->TXDR=(reg>>(8*--prefix))&255;}
 if(!waitbus(I2C_ISR_TC,start))return false;
 I2C1->CR2=(addr<<1)|(n<<16)|I2C_CR2_START|I2C_CR2_RD_WRN|I2C_CR2_AUTOEND;
 while(n--){if(!waitbus(I2C_ISR_RXNE,start))return false;*buf++=I2C1->RXDR;}
 return waitbus(I2C_ISR_STOPF,start);
}
static bool memory(uint16_t reg,uint8_t *buf,unsigned n,bool wr){
 if(!n||!buf||n>64u-(reg&63u)||reg>=JOURNAL_END)return false;
 if(!wr)return readreg(0x50,reg,2,buf,n);
 if(reg<JOURNAL_START||(I2C1->ISR&I2C_ISR_BUSY))return false;
 U start=ms;
 I2C1->ICR=I2C_ICR_STOPCF|I2C_ICR_NACKCF;
 I2C1->CR2=(0x50u<<1)|((n+2)<<16)|I2C_CR2_AUTOEND|I2C_CR2_START;
 for(U i=0;i<n+2;i++){
  if(!waitbus(I2C_ISR_TXIS,start))return false;
  I2C1->TXDR=i==0?reg>>8:i==1?reg&255:buf[i-2];
 }
 if(!waitbus(I2C_ISR_STOPF,start))return false;
 start=ms;
 while(ms-start<6){}
 return true;
}
#ifndef RX
static bool converter(uint8_t addr,uint8_t reg,uint8_t *buf,bool wr){
 if(addr!=0x48&&addr!=0x49)return false;
 if(!wr)return readreg(addr,reg,1,buf,2);
 if(reg!=1||I2C1->ISR&I2C_ISR_BUSY)return false;
 uint32_t start=ms;
 I2C1->ICR=I2C_ICR_STOPCF|I2C_ICR_NACKCF;
 I2C1->CR2=(addr<<1)|(3u<<16)|I2C_CR2_AUTOEND|I2C_CR2_START;
 for(unsigned i=0;i<3;i++){if(!waitbus(I2C_ISR_TXIS,start))return false;I2C1->TXDR=i?buf[i-1]:reg;}
 return waitbus(I2C_ISR_STOPF,start);
}
static Scan adc;
#include "field.h"
static Field gateway;
#include "panel_task.h"
#include "meter_uart.h"
static volatile uint8_t channels;
#else
#include "reserve.h"
static volatile Battery battery;
static void sendbyte(uint8_t b){
 uint32_t start=ms;
 while(!(USART1->ISR&USART_ISR_TXE_TXFNF))if(ms-start>3)return;
 USART1->TDR=b;
}
#endif
static volatile uint32_t retainedTrip;
#ifndef MGX_VIRTUAL_UART
static volatile uint32_t modemBytes,networkState;
static Radio radio={.delay=1500,.rssi=-1};
#else
#include "uart_link.h"
#endif
static void service(void){
 Journal j;
 bool readable=recover_state(memory,&j);
 retainedTrip=readable?j.trip:UINT32_MAX;
#ifndef RX
 controller.panel.trip=readable?j.trip:INTERLOCK;
 if(readable){
  controller.runMs=(uint64_t)j.seconds*1000;
  controller.water=(uint64_t)j.litres*6000000;
  controller.cuts=j.losses;
 }
 U savedAt=ms;
 if(!load_site(memory,&installation)){
 installation.site.config.installation=MONITOR;
 installation.site.maxGap=100;
 installation.site.maxAge=250;
 }
 U decisionAt=ms-20;
 bool missedDecision=false; /* Sticky until reset, even after normal work resumes. */
#endif
 uint32_t wd=ms,last=ms-5000;
#ifndef MGX_VIRTUAL_UART
 uint32_t serialErrors=0;
#endif
 for(;;){
  uint32_t now=ms;
#ifdef MGX_VIRTUAL_UART
  uart_service(now);
#ifdef RX
  unsigned keys=((~GPIOA->IDR>>7)&1u)|((~GPIOB->IDR&3u)<<1);
#endif
#else
  if(serialErrors!=serialFault){serialErrors=serialFault;tail=head;radio_fail(&radio,now);}
  for(unsigned k=0;k<128&&tail!=head;k++){
   radio_byte(&radio,now,ring[tail]);tail++;modemBytes++;
  }
#ifdef RX
  unsigned keys=((~GPIOA->IDR>>7)&1u)|((~GPIOB->IDR&3u)<<1);
  const char *q=rx_poll(&radio,now,keys||rx.buzzer||rx.led);
  networkState=radio.sim|(fresh_registration(&radio,now)<<1)|((unsigned)(radio.rssi+1)<<8);
#else
  const char *q=radio_poll(&radio,now);
  networkState=radio.sim|(radio.registered<<1)|((unsigned)(radio.rssi+1)<<8);
  #endif
  if(q){
   while(*q){uint32_t start=ms;while(!(USART2->ISR&USART_ISR_TXE_TXFNF))if(ms-start>2)fault();USART2->TDR=*q++;}
  }
#endif
#ifdef RX
  static U heldAt;
  static Reserve budget;

  unsigned brightness=reserve_update(&budget,now,keys,rx.buzzer||rx.led);
  if(brightness){command(sendbyte,brightness==12?"dim=12":"dim=95");now=ms;}
  static bool down,changed;
  if(GPIOB->IDR&2){down=false;changed=false;}
  else if(!down){down=true;heldAt=now;}
  else if(!changed&&now-heldAt>=2000){hindi=!hindi;changed=true;last=now-5000;}
  if(now-last>=5000){
   last=now;uint8_t id=0,data[6]={0};
   bool valid=readreg(0x2d,0,1,&id,1)&&readreg(0x2d,0x20,1,data,6);
   battery=gauge(id,data,6,valid);
   reserve_sample(&budget,battery,ms);
#ifndef MGX_VIRTUAL_UART
   Screen view={.battery=battery.valid?battery.percent:101,.pump=1,.fresh=false};
   screen_draw(sendbyte,&view,false);
#endif
  }
#else
  if(captured==64){
   __DMB();frameAt=completeAt;summarize();now=ms;
   haveFrame=now-frameAt<100u&&!dropped;
  }
  if(dropped||(haveFrame&&now-frameAt>=100u))haveFrame=false;
  /* Check the previous interval before replacing its timestamp. */
  now=ms;
  if(now-decisionAt>100u)missedDecision=true;
  if(now-decisionAt>=20u){decisionAt=now;panel_task(now,readable);}
  if(readable&&(controller.cuts!=j.losses||controller.panel.trip!=j.trip||now-savedAt>=60000)){
   uint64_t sec=controller.runMs/1000,lit=controller.water/6000000;
   Journal next={j.seq+1,controller.panel.trip,sec>UINT32_MAX?UINT32_MAX:(U)sec,
    lit>UINT32_MAX?UINT32_MAX:(U)lit,controller.cuts};
   if(next.trip!=j.trip||next.losses!=j.losses||next.seconds!=j.seconds||next.litres!=j.litres){
    if(commit_state(memory,next))j=next;
    else{readable=false;controller.panel.trip|=INTERLOCK;}
   }
   savedAt=now;
  }
  meter_task(ms);
  if(now-last>=2){
   last=now;scan_step(&adc,converter,now);channels=adc.valid;
   for(unsigned k=0;k<8;k++)if(now-adc.stamp[k]>=250)channels&=~(1u<<k);
  }
  if((GPIOB->ODR&(1u<<3))||(GPIOA->ODR&(1u<<15)))fault();
#endif
  uint32_t tick=ms;
#ifndef RX
  if(tick-decisionAt>100u)missedDecision=true;
#endif
  if(tick-wd>=200u){
   if(tick-wd>400u)continue; /* stalled foreground must not resume normal kicks */
#ifndef RX
   /* Recheck age at the watchdog output, after foreground I/O. */
   if(missedDecision||!haveFrame||dropped||tick-frameAt>=100u)continue;
#endif
   WD_PORT->ODR^=1u<<WD_PIN;wd=tick;
  }
 }
}
void Reset_Handler(void){
 uint32_t *src=&_src;
 for(uint32_t *d=&_data;d<&_edata;) *d++=*src++;
 for(uint32_t *d=&_bss;d<&_end;) *d++=0;
 pins();
 if(SysTick_Config(16000))fault();
#ifndef RX
 if(!analog_init())dropped++;
#endif
 service();
}
