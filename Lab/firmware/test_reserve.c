#include "ports.c"
#include "reserve.h"
#include <stdio.h>
#include <assert.h>
int main(void){
 for(unsigned base=0;base<2;base++){
  uint32_t t=base?0xfffff000u:0u;
  Reserve s={.activity=t};Battery b={.valid=true,.mv=14800,.percent=75};
  assert(reserve_state(&s,t)==UNKNOWN_BUDGET);
  reserve_sample(&s,b,t);
  assert(reserve_state(&s,t+11999)==NORMAL_BUDGET&&reserve_state(&s,t+12000)==UNKNOWN_BUDGET);
  assert(!reserve_update(&s,t+14999,0,false)&&reserve_update(&s,t+15000,0,false)==12);
  t+=16000;b.percent=20;reserve_sample(&s,b,t);
  assert(reserve_state(&s,t)==LOW_BUDGET&&reserve_update(&s,t,1,false)==95);
  b.percent=8;reserve_sample(&s,b,t+5000);
  assert(!reserve_update(&s,t+7999,1,false)&&reserve_update(&s,t+8000,1,false)==12);
  assert(reserve_update(&s,t+8001,1,true)==95);
  b.percent=12;
  for(unsigned i=0;i<10;i++){t+=5000;reserve_sample(&s,b,t);assert(s.level==CRITICAL_BUDGET);}
  b.percent=13;
  for(unsigned i=1;i<=3;i++){t+=5000;reserve_sample(&s,b,t);assert(s.level==(i<3?CRITICAL_BUDGET:LOW_BUDGET));}
  b.percent=24;
  for(unsigned i=0;i<8;i++){t+=5000;reserve_sample(&s,b,t);assert(s.level==LOW_BUDGET);}
  b.percent=25;
  for(unsigned i=0;i<3;i++){t+=5000;reserve_sample(&s,b,t);}
  assert(s.level==NORMAL_BUDGET);
  for(unsigned i=0;i<=100;i++){
   Reserve q={0};b.percent=i;reserve_sample(&q,b,t);
   assert(q.level==(i<=8?2u:i<=20?1u:0u));
   reserve_sample(&q,(Battery){0},t+5000);assert(reserve_state(&q,t+5000)==UNKNOWN_BUDGET);
  }
 }
 puts("PASS RX 101 SOC levels, stale, bad gauge, recovery threshold, held switch, alarm override and timer rollover");
}
