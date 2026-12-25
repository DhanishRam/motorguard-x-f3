/* F1 portable decision core. No peripheral or actuator access. Panel time in ms.
   Tank samples and thresholds are in hundredths of a percent.
   One sampled event per tick. Inputs must be conditioned, range checked and timestamped
   upstream. All state is zero on boot except restored trip and cycle history. */
#include <stdint.h>
#include <stdbool.h>
typedef uint32_t U;
enum { MONITOR, TRIP_ONLY, FULL };
enum { IDLE, MANUAL, AUTO, REMOTE };
enum { NONE, START, ARM, STOP, RESET, RSTART, RSTOP, BEAT };
enum { TEMP=1, SOURCE=2, TANK=4, FLOW=8, PRESSURE=16 };
enum { SUPPLY=1, OVERLOAD=2, STALL=4, HOT=8, DRY=16, BAD_FLOW=32, BAD_PRESS=64,
       CONTACT=128, PHASE=256, SEQUENCE=512, IMBALANCE=1024, SENSOR=2048, INTERLOCK=4096,
       LOW_PRESS=65536, CT_RECHECK=131072 };
typedef struct { U id, seq, epoch, type; } Event;
#if defined(S1) || defined(T3)
typedef struct {
 U id, installation, required, timeout, minRest, maxStarts, settle, prime;
 int low, high;
} Config;
typedef struct {
 U now, epoch, faults, invalid;
 int tank;
 bool power, ready, localStop, sourceOk, permitRemote, automatic, current, aux, measured, ctProof;
} Input;
typedef struct {
 U mode, trip, warning, lastBeat, changed, rest, lastSeq, starts[64], count, epoch;
 bool armed, above, powered, observed, runRequest, tripRequest, permit, confirmed, electricalIdle;
} Panel;
static void drop(Panel *p,U now,bool suspend) {
 if(p->mode){p->changed=p->rest=now;}
 p->mode=IDLE;
 if(suspend)p->armed=p->above=false;
}
void step(Panel *p,Config c,Input x,Event e) {
 U n=x.now;
 bool priorConfirmed=p->confirmed;
 p->permit=p->runRequest=p->tripRequest=p->confirmed=p->electricalIdle=false;
 if(!x.power || !p->powered || p->epoch!=x.epoch) {
  /* Never lower the command high-water mark across a same-epoch outage. */
  if(p->epoch!=x.epoch)p->lastSeq=0;
  if(e.epoch==x.epoch&&e.id==c.id&&e.seq>p->lastSeq)p->lastSeq=e.seq;
  drop(p,n,true);p->rest=p->changed=n;p->powered=x.power;p->epoch=x.epoch;
  p->observed=false;
  return;
 }
 U f=x.faults;
#ifdef S1
 f &= ~(PHASE|SEQUENCE|IMBALANCE);
#endif
 U need=c.required|SOURCE|(x.automatic?TANK:0);
 p->warning=x.invalid & ~need;
 if((x.invalid&need)||!x.measured||(x.automatic&&(x.tank<0||x.tank>10000))) f|=SENSOR;
 if(!x.sourceOk)f|=DRY;
 bool cfg=x.ready && x.epoch && c.minRest && p->count<=64 && p->mode<=REMOTE && c.id && c.installation<=FULL && c.timeout && c.maxStarts && c.maxStarts<=64
     && c.low>=0 && c.low<c.high && c.high<=10000 && c.settle && c.prime>=c.settle;
 if(!cfg)f|=INTERLOCK;
 bool full=c.installation==FULL;
 /* Monitor and trip-only installations observe a starter they do not command.
    Give each observed current rise its own prime interval, including after idle. */
 bool running=full?p->mode!=IDLE:x.current;
 if(!full && p->observed!=running)p->changed=n;
 p->observed=x.current;
 /* Once confirmed, a commanded run gets no second pickup grace interval. */
 if(x.measured && ((full&&priorConfirmed)||n-p->changed>=c.settle) &&
    (x.current!=running || x.aux!=running))f|=CONTACT;
 /* High pressure (BAD_PRESS) remains active at rest and during startup.
    Only low pressure and missing delivery are suppressed during prime. */
 if(!running || n-p->changed<c.prime)f &= ~(BAD_FLOW|LOW_PRESS);
 if(f&LOW_PRESS)f=(f&~LOW_PRESS)|BAD_PRESS;
 bool fresh=e.id==c.id && e.epoch==x.epoch && e.seq>p->lastSeq;
 U cmd=fresh?e.type:NONE;
 if(fresh)p->lastSeq=e.seq;
 bool timeout=p->mode==REMOTE && (!x.permitRemote || n-p->lastBeat>=c.timeout);
 bool stop=x.localStop || cmd==STOP || cmd==RSTOP || timeout ||
           (x.automatic && x.tank>=c.high && p->mode && p->mode!=AUTO) || (!x.automatic && p->armed);
 p->trip|=f;
 if(p->trip || stop || !full){
  drop(p,n,true);
  /* After unequal phase presence, all-zero readings at rest cannot prove
     that all channels recovered. A separate successful reference test is
     required before a later local reset. Keep the underlying trip latched. */
  if(!f && !stop && x.measured && !x.current && !x.aux){
   if(x.ctProof && cmd==NONE && (p->trip&CT_RECHECK))
    p->trip=(p->trip&~CT_RECHECK)|SENSOR;
   else if(cmd==RESET && !(p->trip&CT_RECHECK))p->trip=0;
  }
  p->tripRequest=c.installation==TRIP_ONLY && p->trip;
 }else{
  if(cmd==RESET&&!p->mode)p->armed=p->above=false;
  if(p->mode==REMOTE && cmd==BEAT)p->lastBeat=n;
  if(x.automatic && cmd==ARM && !p->mode){p->armed=true;p->above=false;}
  if(p->armed && x.tank>c.low)p->above=true;
  if(p->mode==AUTO && x.tank>=c.high)drop(p,n,false);
  U j=0;
  for(U i=0;i<p->count;i++)if(n-p->starts[i]<3600000)p->starts[j++]=p->starts[i];
  p->count=j;
  if(cmd!=RESET && !p->mode && !x.aux && !x.current && n-p->rest>=c.minRest && j<c.maxStarts){
   if(p->armed && x.tank<=c.low && p->above){p->mode=AUTO;p->above=false;}
   if(!p->armed && (!x.automatic || x.tank<c.high) && cmd==START)p->mode=MANUAL;
   if(!p->armed && (!x.automatic || x.tank<c.high) && cmd==RSTART && x.permitRemote){p->mode=REMOTE;p->lastBeat=n;}
   if(p->mode){p->starts[p->count++]=n;p->changed=n;}
  }
 }
 p->permit=cfg && !p->trip && !stop && (cmd!=RESET || p->mode) && (full || c.installation==TRIP_ONLY);
 p->runRequest=full && p->mode && p->permit;
 /* Electrical indication only. Never use this bit to establish isolation. */
 bool credible=cfg && x.measured && !(f&INTERLOCK) && !(p->trip&(CT_RECHECK|INTERLOCK));
 p->confirmed=credible && (p->runRequest || !full) && x.current && x.aux;
 p->electricalIdle=credible && !p->runRequest && !x.current && !x.aux;
}
#elif defined(RX)
typedef struct {U selected,pending,alert,seq,epoch;bool wake,buzzer,led;} Receiver;
void alarm_rx(Receiver *r,U id){r->alert=id;r->wake=r->buzzer=r->led=true;}
/* Caller owns the slot array. Only paired identities may be inserted during provisioning. */
typedef struct {U id,stamp,alarm,flags;int16_t tenths[5];} Slot;
bool receive(Receiver *r,Slot *table,U count,const Slot *sample){
 if(!sample->id)return false;
 for(U i=0;i<count;i++){
  if(table[i].id!=sample->id)continue;
  if(sample->stamp<=table[i].stamp)return false;
  if(sample->alarm && sample->alarm!=table[i].alarm)alarm_rx(r,sample->id);
  table[i]=*sample;
  return true;
 }
 return false;
}
void mute_rx(Receiver *r){r->buzzer=false;}
Event buttons(Receiver *r,U id,U epoch,bool start,bool confirm,bool stop,bool allowed){
 U type=NONE;
 if(r->selected!=id || r->epoch!=epoch){r->pending=0;r->selected=id;r->epoch=epoch;}
 if(stop && id){type=RSTOP;r->pending=0;}
 else if(!allowed || !id)r->pending=0;
 else if(start)r->pending=id;
 else if(confirm && r->pending==id){type=RSTART;r->pending=0;}
 return (Event){id,++r->seq,epoch,type};
}
#else
#error choose S1 T3 or RX
#endif
#ifdef TEST
#include <assert.h>
#include <stdio.h>
#include <time.h>
int main(void){
#ifdef RX
 Receiver r={0};
 assert(buttons(&r,1,1,true,false,false,true).type==NONE);
 alarm_rx(&r,2);assert(r.selected==1 && r.alert==2 && r.buzzer && r.led && r.wake);
 mute_rx(&r);assert(!r.buzzer && r.led);
 assert(buttons(&r,1,1,false,true,false,true).type==RSTART);
 assert(buttons(&r,1,1,true,true,true,true).type==RSTOP);
 buttons(&r,1,1,true,false,false,true);
 assert(buttons(&r,2,1,false,true,false,true).type==NONE);
 Slot nodes[64]={0};
 for(U i=0;i<64;i++)nodes[i].id=i+1;
 U counts[]={4,10,30,64};
 for(U j=0;j<4;j++){
  U n=counts[j];
  clock_t before=clock();
  for(U round=1;round<=10000;round++){
   for(U i=0;i<n;i++){
    Slot msg={.id=i+1,.stamp=j*10000+round,.alarm=(i+1==n && (round&1))};
    assert(receive(&r,nodes,n,&msg));
   }
  }
  double ms=1000.0*(clock()-before)/CLOCKS_PER_SEC;
  assert(r.alert==n && r.selected==2);
  printf("%u nodes: %u slot bytes, %.3f ms per 10000 host sweeps, last alert %u\n",n,(unsigned)(n*sizeof(Slot)),ms,r.alert);
 }
 assert(!receive(&r,nodes,64,&nodes[0]));
 puts("RX PASS - selection, alarm wake, mute, confirmation, stop priority");
#else
 Config c={9,FULL,31,8000,2000,4,2000,5000,2500,9000};
 Panel p={0};
 Input x={.epoch=7,.power=true,.measured=true,.ready=true,.sourceOk=true,.permitRemote=true};
 #define tick(t,k) do{x.now=(t)*1000;step(&p,c,x,(Event){9,t,7,k});}while(0)
 tick(1,START);assert(!p.runRequest && !p.permit); tick(1,START);assert(!p.runRequest);
 tick(3,RSTART);assert(p.runRequest && p.permit && !p.confirmed);
 x.current=x.aux=true;tick(6,BEAT);assert(p.confirmed);
 tick(14,BEAT);assert(!p.runRequest && !p.electricalIdle);
 x.current=x.aux=false;tick(17,NONE);assert(p.electricalIdle);
 tick(18,START);x.current=x.aux=true;tick(30,NONE);assert(p.confirmed);
 x.faults=OVERLOAD;tick(31,START);assert(p.trip && !p.runRequest && !p.permit);
 x.faults=0;x.current=x.aux=false;tick(35,START);assert(p.trip);
 tick(36,RESET);assert(!p.trip && !p.runRequest);
 x.automatic=true;x.tank=1500;tick(37,ARM);assert(!p.runRequest);
 x.tank=2501;tick(38,NONE);assert(!p.runRequest);
 x.tank=2500;tick(39,NONE);assert(p.mode==AUTO);
 x.tank=9000;x.current=x.aux=true;tick(42,NONE);assert(!p.runRequest && p.armed);
 x.current=x.aux=false;x.tank=1500;tick(43,NONE);assert(!p.runRequest);
 tick(45,NONE);assert(p.runRequest);tick(46,STOP);assert(!p.armed);
 x.power=false;tick(47,NONE);x.power=true;tick(49,START);assert(!p.runRequest);
 x.automatic=false;tick(60,START);assert(!p.runRequest && p.count==4);
 x.invalid=FLOW;tick(61,NONE);assert(p.trip&SENSOR);
 for(U m=0;m<=TRIP_ONLY;m++){
  c.installation=m;tick(64+m,START);assert(!p.runRequest && !p.permit && p.tripRequest==(m==TRIP_ONLY));
 }
 c.installation=FULL;p=(Panel){0};x.invalid=0;tick(70,NONE);
 x.faults=PHASE|SEQUENCE|IMBALANCE;tick(74,START);
 #ifdef T3
 assert(p.trip==x.faults && !p.runRequest);
 #else
 assert(!p.trip && p.runRequest);
 #endif
 x.faults=0;tick(75,RESET);tick(78,NONE);
 #ifdef S1
 assert(p.trip&CONTACT);
 #endif
 for(U m=0;m<=TRIP_ONLY;m++){
  c.installation=m;p=(Panel){0};x.faults=BAD_FLOW|LOW_PRESS;
  tick(80,NONE);tick(90,NONE);assert(!p.trip && p.electricalIdle && !p.tripRequest);
  x.current=x.aux=true;tick(91,NONE);tick(95,NONE);
  assert(!p.trip && p.confirmed && !p.runRequest);
  tick(96,NONE);assert(p.trip==(BAD_FLOW|BAD_PRESS) && p.tripRequest==(m==TRIP_ONLY));
  x.current=x.aux=false;x.faults=BAD_PRESS;tick(97,RESET);assert(p.trip);
  x.faults=BAD_FLOW|LOW_PRESS;tick(98,RESET);assert(!p.trip && !p.tripRequest);
 }
 puts("Panel PASS - precise tank thresholds, idle hydraulic checks, observed prime and persistent high pressure");
 puts("Panel PASS - timeout, feedback, trip/reset, water cycle, stop, rate, modes, phase");
#endif
 return 0;
}
#endif



