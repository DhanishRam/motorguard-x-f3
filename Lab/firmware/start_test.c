/* Offline synthetic boundary experiment, no register import or actuation.
   Inputs are integer milliamperes and ms. Artificial ratios only. */
#include "runtime.c"
#include "controller.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 unsigned v,scale,multiple,duration,fault;
 while(scanf("%u%u%u%u%u",&v,&scale,&multiple,&duration,&fault)==5){
  Controller d={0};Scan s={.valid=31,.code={3000,1000,5000,200,200}};
  Profile c={.config={1,FULL,27,2000,100,8,300,2000,2500,9000},.approved=true,
   .voltageMin=900*v,.voltageMax=1100*v,.currentOn=scale/5,.currentMax=scale*2,
   .currentStall=scale*10,.startingMs=1000,.maxSpread=20000,.maxRun=10000,
   .maxAge=300,.maxGap=200,.drainLimit=500,.hot=8500,.sourceMin=100,
   .flowMin=50,.pressureMin=100,.pressureMax=600};
  for(unsigned i=0;i<5;i++)c.loop[i]=(Calibration){0,10000,0,10000,true,true};
  Feedback h={.epoch=1,.order=1,.supply=true,.chainOk=true,.stopOk=true,.auxValid=true,
   .boardOk=true,.mv={1000*v,1000*v,1000*v},
#ifdef T3
   .valid=7
#else
   .valid=1
#endif
  };
  Request req={{1,0,1,0},CONTINUOUS,0};
  int first=-1;U cause=0;
  for(int t=-100;t<=2200;t+=20){
   h.now=h.frameStamp=0xffffff00u+t;
   for(int i=0;i<5;i++)s.stamp[i]=h.now;
   req.command.seq++;req.command.type=t==0?START:NONE;
   if(t>0){
    h.aux=true;
    for(int i=0;i<3;i++)h.ma[i]=scale*((unsigned)t<=duration?multiple:1);
    if(t==100)switch(fault){
     case 1:h.valid=0;break;
     case 2:h.frameStamp-=300;break;
     case 3:h.mv[0]=v*800;break;
     case 4:h.stopOk=false;break;
     case 5:h.ma[0]=0;break;
    }
   }
   control_cycle(&d,&c,&s,h,req);
   if(t==0)assert(d.panel.runRequest);
   if(t>0&&!d.panel.runRequest&&first<0){first=t;cause=d.panel.trip;}
   if(first>=0)assert(!d.panel.runRequest);
  }
  printf("%d %u\n",first,cause);
 }
}
