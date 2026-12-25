/* Run the same display policy as the RX target. Programmed load scenarios only. */
#include "ports.c"
#include "reserve.h"
#include <stdio.h>
#include <assert.h>
int main(void){
 const char *loads[]={"scheduled","weak","search","continuous"};
 unsigned regular[]={10,20,45,100},retry[]={30,50,90,100};
 puts("Pack,Network,Wakes_h,Gauge,Policy,Hours,Bright_s,Remaining_Wh,Result");
 for(int pack=0;pack<2;pack++)for(unsigned l=0;l<4;l++)for(unsigned wakes=3;wakes<=12;wakes*=2)
 for(int bad=0;bad<=1;bad++)for(int adaptive=0;adaptive<=1;adaptive++){
  double start=44.4*(pack?.78*.75*.80:.85*.80*.90),left=start;
  Reserve s={0};unsigned t=0,bright=0,last=0;
  for(;t<86400&&left>0;t++){
   uint32_t tick=0xfff00000u+t*1000u;
   bool alarm=t%3600>=1760&&t%3600<1770;
   bool key=t%(3600/wakes)==0;
   if(key||alarm)last=t;
   if(t%5==0)reserve_sample(&s,(Battery){.valid=!bad,.mv=14800,.percent=(uint8_t)(100*left/start)},tick);
   reserve_update(&s,tick,key,alarm);
   bool lit=adaptive?!s.dim:t-last<30;
   assert(!alarm||lit);
   bright+=lit;
   bool radio=t%100<(t%3600<600?retry[l]:regular[l]);
   left-=(.22+.09+(lit?1.8:.08)+(radio?2.:.22))/3600.;
  }
  printf("%s,%s,%u,%s,%s,%.5f,%u,%.5f,%s\n",pack?"degraded":"reference",loads[l],wakes,bad?"missing":"ideal",adaptive?"adaptive":"fixed30",t/3600.,bright,left>0?left:0.,left>=0?"Within":"Miss");
 }
}
