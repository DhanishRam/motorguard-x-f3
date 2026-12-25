#include "ports.c"
#include "modem.h"
#ifdef RX
#define MGX_RADIO
#include "rx_budget.h"
#endif
#include <assert.h>
#include <stdio.h>
static Radio r;
static void feed(unsigned n,const char *s){while(*s)radio_byte(&r,n,*s++);}
int main(void){
 const char *ok[]={"AT\r\nOK\r\n","SIM7600\r\nOK\r\n","+CPIN: READY\r\nOK\r\n","+CSQ: 19,99\r\nOK\r\n","+CEREG: 0,5\r\nOK\r\n"};
 for(unsigned i=0;i<5;i++){
  assert(same(radio_poll(&r,100*i),modem_probe(i)));feed(100*i,ok[i]);
 }
 assert(r.registered&&r.sim&&r.rssi==19);
 feed(500,"+CEREG: 0\r\n");assert(!r.registered);
 assert(!radio_poll(&r,5100));assert(radio_poll(&r,10400));feed(10400,"+CPIN: SIM PIN\r\nOK\r\n");
 assert(!r.registered&&!r.sim&&r.failures==1);
 assert(radio_poll(&r,13400));assert(!radio_poll(&r,15900));assert(r.failures==2);
 for(int i=0;i<140;i++)radio_byte(&r,15900,'A');
 feed(15900,"OK\n");assert(!r.registered&&r.failures==3);
 r=(Radio){.probe=3,.waiting=true};feed(1,"+CSQ: 99,99\nOK\n");assert(r.rssi==-1);
 assert(radio_poll(&r,101));feed(102,"+CEREG: 0,15\nOK\n");assert(!r.registered&&r.failures==1);
 r=(Radio){0};
 for(unsigned i=0;i<50000;i++){
  unsigned now=0xfffffff0u+i*200001u;radio_fail(&r,now);
  unsigned wait=3000u<<(i<6?i:6);
  assert(r.delay==wait&&!radio_poll(&r,now+wait-1));
  assert(radio_poll(&r,now+wait)&&!r.registered);
 }
 r=(Radio){.probe=4,.sim=true,.waiting=true,.consecutive=7};
 feed(17,"+CEREG: 0,1\nOK\n");assert(r.registered&&!r.consecutive);
#ifdef RX
 for(unsigned i=0;i<2;i++){
  unsigned t=i?0xfffffff0u:0u;
  r=(Radio){.probe=4,.sim=true,.waiting=true};
  feed(t,"+CEREG: 0,1\nOK\n");
  Radio q=r;
  assert(fresh_registration(&r,t+9999)&&!fresh_registration(&r,t+10000));
  assert(!rx_poll(&r,t+99999,false)&&rx_poll(&r,t+100000,false));
  assert(rx_poll(&q,t+10000,true));
  assert(!fresh_registration(&q,t+10001)&&!fresh_registration(&r,t+100001));
  r=q;feed(t+10001,"ERROR\n");assert(!r.registered);
  assert(!rx_poll(&r,t+13000,true)&&rx_poll(&r,t+13001,false));
  r=(Radio){.probe=4,.sim=true,.waiting=true};
  feed(t,"+CEREG: 0,1\nOK\n");feed(t+1,"+CEREG: 0\n");
  assert(!r.registered&&rx_poll(&r,t+10000,false));
 }
 puts("PASS RX quiet refresh, invalidation, priority, loss and backoff across wrap");
#endif
 puts("PASS 50000 capped backoffs across wrap and registration reset");
 puts("PASS modem probes, SIM PIN lock, roaming, registration loss, signal unknown, malformed response, timeout and overflow");
}
