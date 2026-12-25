/* No peripherals. Exercise real C logic with invented, explicitly synthetic inputs. */
#include "runtime.c"
#include <assert.h>
#include <stdio.h>
static const Config base={91,FULL,31,500,80,10,100,200,2500,9000};
static const Input idle={.now=1000,.epoch=7,.power=true,.sourceOk=true,.ready=true,.permitRemote=true,.measured=true};
static Panel init(void){
 Panel p={0};Input x=idle;x.now=1;
 step(&p,base,x,(Event){91,1,7,NONE});return p;
}
static unsigned issues;
static void check(bool ok,const char *name){printf("%s %s\n",ok?"PASS":"FAIL",name);issues+=!ok;}
int main(void){
 Input x=idle;Panel p=init();Config c=base;
 x.automatic=true;x.tank=5500;step(&p,c,x,(Event){91,2,7,ARM});
 x.tank=100;x.now+=100;step(&p,c,x,(Event){91,3,7,RESET});
 check(!p.runRequest&&!p.permit&&!p.armed&&!p.mode,"reset cannot cause tank restart");
 x=idle;p=init();step(&p,c,x,(Event){91,88,7,STOP});
 x.power=false;x.now++;step(&p,c,x,(Event){0});
 x.power=true;x.now++;step(&p,c,x,(Event){0});
 x.now+=250;step(&p,c,x,(Event){91,87,7,RSTART});
 check(!p.runRequest&&p.lastSeq>=88,"same-session replay after power loss");
 p=init();x=idle;x.ready=false;step(&p,c,x,(Event){0});
 check(!p.electricalIdle&&!p.confirmed,"unqualified stop evidence");
 p=init();x=idle;x.faults=INTERLOCK;step(&p,c,x,(Event){0});
 check(!p.electricalIdle,"interlock loss is unknown");
 p=init();x=idle;x.current=x.aux=true;c.installation=MONITOR;x.ready=false;step(&p,c,x,(Event){0});
 check(!p.confirmed,"unqualified running evidence");
 p=init();x=idle;c=base;step(&p,c,x,(Event){91,2,7,START});
 x.now+=10;x.aux=x.current=true;step(&p,c,x,(Event){0});assert(p.confirmed);
 x.now+=10;x.current=false;step(&p,c,x,(Event){0});
 check(!p.runRequest&&(p.trip&CONTACT),"lost current after prior run confirmation");
 p=init();x=idle;x.now=1000;p.mode=MANUAL;p.confirmed=true;p.runRequest=true;
 x.measured=false;x.aux=true;x.faults=CT_RECHECK;
 step(&p,c,x,(Event){0});
 check(!p.runRequest&&(p.trip&CT_RECHECK)&&(p.trip&SENSOR)&&!(p.trip&CONTACT),"missing evidence must not imply a known contact state");
 p=init();x=idle;c.minRest=0;step(&p,c,x,(Event){91,2,7,START});
 check(!p.permit&&!p.runRequest,"zero rest rejects request");
 p=init();x=idle;c=base;p.count=65; /* malformed retained state must fail closed */
 if(!issues){step(&p,c,x,(Event){91,2,7,START});check(!p.permit&&(p.trip&INTERLOCK),"out-of-range history count");}
 if(issues)return 1;
 unsigned tested=0;
 for(unsigned mode=0;mode<4;mode++)for(unsigned cmd=0;cmd<=BEAT;cmd++)for(unsigned mask=0;mask<4096;mask++){
  x=idle;p=init();c=base;p.mode=mode;p.runRequest=mode!=IDLE;p.armed=mode==AUTO;p.changed=800;p.lastBeat=990;
  p.lastSeq=11;x.power=mask&1;x.ready=mask&2;x.localStop=mask&4;x.sourceOk=mask&8;
  x.measured=mask&16;x.aux=mask&32;x.current=mask&64;x.permitRemote=mask&128;
  x.automatic=mask&256;x.tank=2000;x.invalid=mask&512?TEMP:0;x.faults=mask&1024?INTERLOCK:0;
  if(mask&2048)x.epoch++;
  step(&p,c,x,(Event){91,12,x.epoch,cmd});
  bool block=!x.power||!x.ready||x.localStop||!x.sourceOk||!x.measured||x.invalid||x.faults||x.epoch!=7||cmd==STOP||cmd==RSTOP;
  if(block)assert(!p.permit&&!p.runRequest&&!p.armed);
  if(!x.measured||!x.power||!x.ready||x.faults||x.epoch!=7)assert(!p.confirmed&&!p.electricalIdle);
  if(p.runRequest)assert(p.mode&&p.permit&&!p.trip);
  if(p.mode==REMOTE)assert(x.permitRemote);
  if(p.confirmed)assert(p.runRequest&&x.aux&&x.current);
  if(p.electricalIdle)assert(!p.runRequest&&!x.aux&&!x.current);
  if(cmd==RESET&&!mode)assert(!p.runRequest&&!p.armed);
  tested++;
 }
 printf("PASS %u mode, event and input combinations\n",tested);
}
