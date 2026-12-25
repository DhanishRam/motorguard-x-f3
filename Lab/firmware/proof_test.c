#include "stop_observer.h"
#include <stdio.h>
#include <assert.h>
static StopScan scan(unsigned t,unsigned v,unsigned a){
 uint32_t ms=0xffffff00u+50*t;
 return (StopScan){ms,ms,0xfffffffau+t,1,v,a,true,true,false,t==11};
}
static bool trial(unsigned valid,unsigned proved,int request){
 StopObserver p={0};bool result=false;
 for(unsigned i=0;i<=12;i++){
  StopScan x=scan(i,valid,proved);x.request=request;
  result=stop_observe(&p,x);
  if(i<12)assert(!result);
 }
 return result;
}
int main(void){
 unsigned positives=0;
 for(unsigned v=0;v<256;v++)for(unsigned a=0;a<256;a++){
  bool result=trial(v,a,0);
  assert(result==(a==255&&v==255));positives+=result;
 }
 assert(positives==1);
 for(unsigned k=0;k<32;k++)for(unsigned when=0;when<=15;when++){
  StopObserver p={0};
  for(unsigned i=0;i<32;i++){
   StopScan x=scan(i,255,255);
   if(i==when){
    if(k<8)x.valid^=1u<<k;
    else if(k<16)x.proved^=1u<<(k-8);
    else switch(k){
     case 16:x.healthy=false;break;case 17:x.demand=false;break;
     case 18:x.request=true;break;case 19:x.stamp-=50;break;
     case 20:x.stamp++;break;case 21:x.epoch=0;break;
     case 22:x.valid|=256;break;case 23:x.proved|=256;break;
     case 24:x.serial--;break;case 25:x.serial++;break;
     case 26:x.epoch++;break;case 27:x.now=x.stamp+=101;break;
     case 28:x.now=x.stamp-=50;break;case 29:p=(StopObserver){0};break;
     case 30:x.stamp-=51;break;case 31:x.stamp+=80;break;
    }
   }
   bool y=stop_observe(&p,x);
   if(i<when)assert(y==(i>=12));
   else if(when>0||k<24||k>=30)assert(!y);
  }
 }
 for(unsigned t=0;t<2;t++){
  StopObserver p={0};
  for(unsigned i=0;i<100;i++){
   StopScan x=scan(i,255,255);x.ack=t;assert(!stop_observe(&p,x));
  }
 }
 unsigned v,a,r;
 while(scanf("%u%u%u",&v,&a,&r)==3)printf("%u\n",(unsigned)trial(v,a,r));
 return 0;
}
