#include "runtime.c"
#include "controller.h"
#include <stdio.h>
#include <assert.h>
static Controller d;
static Profile c;
static Feedback h;
static Scan s;
static Request r;
static void cycle(U dt,U cmd,bool motor,int flow){
 h.now+=dt;h.frameStamp=h.now;
 for(unsigned i=0;i<3;i++)h.ma[i]=motor?5000:0;
 h.aux=motor;s.code[3]=flow;
 for(unsigned i=0;i<5;i++)s.stamp[i]=h.now;
 r.command.type=cmd;r.command.seq++;
 control_cycle(&d,&c,&s,h,r);
}
static void boot(void){
 d=(Controller){0};s=(Scan){.valid=31,.code={3000,1000,5000,0,200}};
 c=(Profile){.config={1,FULL,27,2000,100,8,300,600,2500,9000},.approved=true,
  .voltageMin=200000,.voltageMax=250000,.currentOn=500,.currentMax=7000,.currentStall=15000,
  .startingMs=200,.maxSpread=20000,.maxRun=10000,.maxAge=300,.maxGap=200,.drainLimit=500,
  .hot=8500,.sourceMin=100,.flowMin=50,.pressureMin=100,.pressureMax=600};
 for(unsigned i=0;i<5;i++)c.loop[i]=(Calibration){0,10000,0,10000,true,true};
 h=(Feedback){.epoch=1,.order=1,.supply=true,.chainOk=true,.stopOk=true,.auxValid=true,.remote=true,
  .boardOk=true,.mv={230000,230000,230000},
#ifdef T3
  .valid=7
#else
  .valid=1
#endif
 };
 r=(Request){{1,0,1,0},CONTINUOUS,0};
 cycle(0,START,false,0);assert(!d.panel.runRequest);
}
#include "site_test.h"
int main(void){site_test();
 boot();r.unit=VOLUME;r.amount=1;cycle(100,RSTART,false,0);
 assert(d.panel.runRequest);cycle(100,NONE,true,6000);
 for(int i=0;i<10;i++)cycle(100,NONE,true,6000);
 assert(!d.panel.runRequest&&d.job.reason==TARGET_MET&&d.job.water==6000000);
 cycle(100,NONE,false,0);assert(d.job.tail==600000&&d.job.state==JOB_DONE);
 boot();r.unit=DURATION;r.amount=500;cycle(100,RSTART,false,0);
 cycle(100,NONE,false,0);cycle(100,NONE,true,200);
 for(int i=0;i<4;i++)cycle(100,NONE,true,200);
 assert(d.panel.runRequest);cycle(100,NONE,true,200);assert(!d.panel.runRequest&&d.job.confirmedMs==500);
 boot();cycle(100,START,false,0);s.valid&=~FLOW;cycle(100,NONE,true,500);
 assert(d.panel.trip&SENSOR);assert(!d.job.complete&&!d.panel.runRequest);
 boot();cycle(100,START,false,0);cycle(100,NONE,true,500);h.supply=false;cycle(50,NONE,false,0);
 assert(d.cuts==1&&d.job.state==JOB_INCOMPLETE&&d.job.reason==POWER_LOST);
 h.supply=true;cycle(100,START,false,0);cycle(100,NONE,false,0);assert(!d.panel.runRequest);
 boot();cycle(100,RSTART,false,0);r.unit=VOLUME;r.amount=2;
 for(int i=0;i<20;i++)cycle(100,BEAT,true,500);
 assert(!d.panel.runRequest&&d.job.reason==CONTACT_LOST);
 boot();cycle(100,RSTART,false,0);h.stopOk=false;cycle(100,BEAT,true,500);assert(!d.panel.runRequest);
 boot();cycle(100,START,false,0);cycle(200,NONE,false,0);cycle(100,NONE,false,0);
 assert(d.failures==1&&d.panel.trip&CONTACT);
 boot();c.approved=false;cycle(100,START,false,0);assert(d.panel.trip&INTERLOCK);
 boot();c.tankMode=true;cycle(100,ARM,false,0);s.code[2]=2000;cycle(100,NONE,false,0);
 assert(d.panel.runRequest);cycle(100,NONE,true,500);s.code[2]=9100;cycle(100,NONE,true,500);
 cycle(100,NONE,false,0);assert(d.panel.armed&&!d.panel.runRequest);
 cycle(100,NONE,false,0);s.code[2]=2000;cycle(100,NONE,false,0);assert(d.panel.runRequest);
 boot();s.valid&=~TANK;cycle(100,START,false,0);assert(d.panel.runRequest);
 boot();c.tankMode=true;s.valid&=~TANK;cycle(100,ARM,false,0);assert(d.panel.trip&SENSOR);
 boot();cycle(100,START,false,0);cycle(201,NONE,true,500);assert(d.panel.trip&INTERLOCK);
 boot();r.unit=VOLUME;r.amount=0;cycle(100,RSTART,false,0);assert(!d.panel.runRequest);
 boot();h.boardOk=false;cycle(100,START,false,0);assert(!d.panel.runRequest);
 boot();s.code[4]=701;cycle(100,START,false,0);assert(d.panel.trip&BAD_PRESS);
 boot();h.mv[0]=190000;cycle(100,START,false,0);assert(d.panel.trip&SUPPLY);
#ifdef T3
 boot();h.order=-1;cycle(100,START,false,0);assert(d.panel.trip&SEQUENCE);
 boot();cycle(100,START,false,0);h.now+=50;h.frameStamp=h.now;h.ma[1]=1000;
 control_cycle(&d,&c,&s,h,r);assert(d.panel.trip&CT_RECHECK);
#endif
 puts("PASS device controller, manual, remote, duration, flow integration and tail, tank rearm, loss, gaps, stop, feedback and profile inhibition");
}

