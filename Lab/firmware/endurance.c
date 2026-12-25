/* Fixed horizon even on deficit. SOC is bounded and never used to mask a miss. */
#include "ports.c"
#include "reserve.h"
#include "rx_budget.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 const char *loads[]={"scheduled","weak","search","continuous","sustained_alarm"};
 unsigned regular[]={10,20,45,100,100},retry[]={30,50,90,100,100};
 const char *policies[]={"unrestricted","batch","tail10","forced"};
 double packs[]={44.4,108,360};
 puts("Wh,Network,Wakes_h,Gauge,Traffic,Load_pct,Overhead_W,Bright_s,Radio_s,Priority_s,Output_Wh,Input_Wh,Left_Wh,Empty_h");
 for(unsigned j=0;j<3;j++)for(unsigned l=0;l<5;l++)for(unsigned w=3;w<=12;w*=2)
 for(unsigned bad=0;bad<=1;bad++)for(unsigned p=0;p<4;p++)for(unsigned h=100;h<=120;h+=20){
  double nominal=packs[j],start=nominal*.75*.8,left=start,overhead=.06,load=0;
  Reserve s={0};unsigned bright=0,radio=0,urgent=0,tail=0;
  double empty=0;
  for(unsigned t=0;t<86400;t++){
   uint32_t now=0xfff00000u+t*1000u;
   bool alarm=l==4||(t%3600>=1760&&t%3600<1770);
   bool key=t%(3600/w)==0;
   if(t%5==0)reserve_sample(&s,(Battery){.valid=!bad,.mv=12000,.percent=left>0?(uint8_t)(100*left/start):0},now);
   reserve_update(&s,now,key,alarm);
   bool priority=alarm||key;
   bool demand=t%100<(t%3600<600?retry[l]:regular[l]);
   bool active=priority||(demand&&(p==0||optional_work(t*1000u,priority)));
   if(p==2&&active)tail=t+10;
   if((p==2&&t<=tail)||p==3)active=true;
   assert(!priority||(active&&!s.dim));
   bright+=!s.dim;radio+=active;urgent+=priority;
   double watts=(.22+(l==4?.14:.09)+(s.dim?.08:1.8)+(active?2.:.22))*h/100;
   load+=watts/3600;
   double used=(watts/.78+overhead)/3600;
   if(!empty&&left<=used)empty=(t+left/used)/3600;
   left-=used;
  }
  printf("%.1f,%s,%u,%s,%s,%u,%.2f,%u,%u,%u,%.8f,%.8f,%.8f,%.8f\n",nominal,loads[l],w,bad?"missing":"ideal",policies[p],h,overhead,bright,radio,urgent,load,start-left,left,empty);
 }
}
