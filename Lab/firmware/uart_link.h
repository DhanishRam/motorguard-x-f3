/* Diagnostic USART2 transport for the virtual ARM bench only.
 * The raw stream replaces the modem in this build. Never mix it with AT.
 * The foreground makes bounded progress even under TX backpressure. */
#pragma once
_Static_assert(MGX_PIN_LTE_TX==9 && MGX_PIN_LTE_RX==10,"F3 USART2 routing");
static uint8_t incoming_frame[WIRE_SIZE],outgoing_frame[WIRE_SIZE];
static unsigned buffered,sending=WIRE_SIZE;
static U fragment_at,tx_at,wire_errors;
#ifdef RX
static WireSeen rx_seen[2];
static bool active_slot[2];
#else
static U wire_seq,wire_sent_at;
__attribute__((section(".wire"),used)) static volatile U confirmed_frame;
#endif
static void uart_message(U now){
 uint8_t *p=incoming_frame;
#ifdef RX
 if(sending!=WIRE_SIZE || !(p[5]&8) || !wire_accept(rx_seen,p,now))return;
 U id=p[4],trip=take32(p+20);
 active_slot[id-1]=true;
 update(id,take32(p+12),trip||!(p[5]&1),p[6]);
 for(unsigned i=0;i<WIRE_SIZE;i++)outgoing_frame[i]=p[i];
 wire_receipt(outgoing_frame,battery.valid?battery.percent:WIRE_UNKNOWN);
 sending=0;tx_at=now;
 /* Explicit diagnostic labels. Never infer isolation or a running state. */
 field(sendbyte,0,48,480,48,47104,id==1?"S1 HOLD ":"T3 HOLD ");
 word(sendbyte,(p[5]&1)?"SUPPLY SENSED":"NO SUPPLY SIGNAL");
 word(sendbyte," TRIP ");decimal(sendbyte,trip);finish(sendbyte);
#else
 if(now-wire_sent_at<250 && wire_seq!=confirmed_frame &&
    wire_matches(outgoing_frame,p)){
  confirmed_frame=wire_seq;
 }
#endif
}
static void uart_service(U now){
 if(wire_errors!=serialFault){
  wire_errors=serialFault;tail=head;buffered=0;
 }
 if(buffered&&now-fragment_at>=50)buffered=0;
 for(unsigned budget=0;budget<128&&tail!=head;budget++){
  uint8_t ch=ring[tail++];fragment_at=now;
  if(!buffered&&ch!='M')continue;
  if(buffered==1&&ch!='G'){buffered=ch=='M';continue;}
  incoming_frame[buffered++]=ch;
  if(buffered==WIRE_SIZE){
   if(wire_valid(incoming_frame)){uart_message(now);buffered=0;}
   else{
    /* Preserve a possible next sync after a missing byte. */
    unsigned i=1;
    while(i<WIRE_SIZE&&incoming_frame[i]!='M')i++;
    buffered=WIRE_SIZE-i;
    for(unsigned j=0;j<buffered;j++)incoming_frame[j]=incoming_frame[j+i];
   }
  }
 }
#ifdef RX
 for(unsigned i=0;i<2;i++){
  WireSeen *s=&rx_seen[i];
  if(active_slot[i]&&now-s->at>=1450){
   field(sendbyte,0,48,480,48,47104,i?"T3 OFFLINE - UNKNOWN":"S1 OFFLINE - UNKNOWN");
   finish(sendbyte);active_slot[i]=false;
  }
 }
#else
 if(sending==WIRE_SIZE&&now-wire_sent_at>=250&&trace.sequence&&wire_seq<UINT32_MAX){
  uint8_t *p=outgoing_frame;
  for(unsigned i=0;i<WIRE_SIZE;i++)p[i]=0;
  p[0]='M';p[1]='G';p[2]=1;p[3]=WIRE_SIZE;p[4]=LOCAL_WIRE_ID;
  p[5]=8|((trace.flags>>2)&1u);p[6]=trace.flags&12u;
  put32(p+8,1);put32(p+12,++wire_seq);put32(p+16,trace.stamp);
  put32(p+20,trace.trip);p[29]=WIRE_UNKNOWN;
  /* No calibrated site. Mark every process and phase measurement missing. */
  for(unsigned i=50;i<62;i++)p[i]=255;
  wire_checksum(p);
  sending=0;tx_at=wire_sent_at=now;
 }
#endif
 if(sending<WIRE_SIZE&&now-tx_at>=50)sending=WIRE_SIZE;
 for(unsigned i=0;i<16&&sending<WIRE_SIZE&&(USART2->ISR&USART_ISR_TXE_TXFNF);i++)
  USART2->TDR=outgoing_frame[sending++];
}
