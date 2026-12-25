/* Optional isolated RS485, 19200 8N1, single master. Station zero disables polling. */
#include "meter.h"
typedef struct {U station,accepted,rejected,readingLo,readingHi,perM3,usable,gatewayId,fieldFrames,fieldFaults;} MeterTrace;
__attribute__((section(".meter"),used)) static volatile MeterTrace meterView;
static Meter energy;
static volatile uint8_t query[8],reply[26],txN,rxN;
static volatile U lastByte;
static volatile bool transmitting,framing;
static void meter_irq(void){
 U st=USART1->ISR;
 if(st&(USART_ISR_ORE|USART_ISR_FE|USART_ISR_NE)){
  USART1->ICR=USART_ICR_ORECF|USART_ICR_FECF|USART_ICR_NECF;framing=true;
 }
 if(st&USART_ISR_RXNE_RXFNE){
  uint8_t ch=USART1->RDR;
  if(rxN&&ms-lastByte>=3)framing=true;
  lastByte=ms;
  if(rxN<26)reply[rxN++]=ch;else framing=true;
 }
 if(!transmitting)return;
 if(txN<8&&(st&USART_ISR_TXE_TXFNF)){
  USART1->TDR=query[txN++];
  if(txN==8)USART1->CR1=(USART1->CR1&~USART_CR1_TXEIE_TXFNFIE)|USART_CR1_TCIE;
 }else if(txN==8&&(st&USART_ISR_TC)){
  GPIOA->BSRR=1u<<24;
  USART1->CR1&=~USART_CR1_TCIE;
  USART1->CR1|=USART_CR1_RXNEIE_RXFNEIE;
  transmitting=false;
 }
}
static void meter_task(U now){
 const U deviceId=meterView.station,gatewayId=meterView.gatewayId;
 static U sent,station,previous,lastMeter,lastField,priorId;
 static bool fieldMode;
 if(priorId!=gatewayId){
  gateway=(Field){0};priorId=gatewayId;
  if(station&&fieldMode)framing=true;
 }
 bool conflict=gatewayId&&gatewayId==deviceId;
 if(conflict){gateway.valid=0;energy_gap(&energy);if(station)framing=true;}
 if(previous!=deviceId){
  previous=deviceId;
  energy=(Meter){0};meterView.readingLo=meterView.readingHi=0;
  if(station)framing=true;
 }
 if(station){
  if(now-sent>=250||framing||(!transmitting&&rxN&&now-lastByte>=3)){
   uint8_t data[26];
   NVIC_DisableIRQ(USART1_IRQn);
   USART1->CR1&=~(USART_CR1_TXEIE_TXFNFIE|USART_CR1_TCIE|USART_CR1_RXNEIE_RXFNEIE);
   GPIOA->BSRR=1u<<24;
   for(unsigned i=0;i<rxN;i++)data[i]=reply[i];
   uint64_t value;
   if(fieldMode){
    if(!framing&&!transmitting&&station==gatewayId&&now-sent<250&&
       field_read(&gateway,sent,station,data,rxN))meterView.fieldFrames++;
    else{gateway.valid=0;meterView.fieldFaults++;}
   }else if(!framing&&!transmitting&&station==deviceId&&now-sent<250&&
      import_mWh(station,data,rxN,&value)){
    meterView.accepted++;meterView.readingLo=(U)value;meterView.readingHi=(U)(value>>32);
    energy_point(&energy,now,value,controller.water,controller.gaps,
      controller.flowGood&&controller.panel.powered&&now-controller.last<=100);
   }else{energy_gap(&energy);meterView.rejected++;}
   transmitting=false;station=0;
  }
 }else if(!conflict&&now-sent>=300){
  uint8_t b[8];U id;
  if(deviceId&&now-lastMeter>=1000){
   fieldMode=false;id=deviceId;lastMeter=now;
   if(!energy_request(id,b))return;
  }else if(gatewayId&&now-lastField>=300){
   fieldMode=true;id=gatewayId;lastField=now;
   if(!field_request(id,b))return;
  }else{
   if(now-energy.at>2500){meterView.usable=0;meterView.perM3=0;}
   return;
  }
  for(unsigned i=0;i<8;i++)query[i]=b[i];
  txN=rxN=0;framing=false;transmitting=true;station=id;sent=now;
  USART1->RQR=USART_RQR_RXFRQ;
  USART1->ICR=USART_ICR_TCCF|USART_ICR_ORECF|USART_ICR_FECF|USART_ICR_NECF;
  GPIOA->BSRR=1u<<8;
  USART1->CR1|=USART_CR1_TXEIE_TXFNFIE;
  NVIC_SetPriority(USART1_IRQn,2);NVIC_EnableIRQ(USART1_IRQn);
 }
 U ratio=0;meterView.usable=specific_energy(&energy,now,&ratio);meterView.perM3=ratio;
}
