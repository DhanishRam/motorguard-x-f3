/* Panel task. No GPIO writes. Calibrated quantities use hundredths, except
   tank (hundredths of a percent), current (mA), voltage (mV) and time (ms).
   Only pass commands from a verified session or a debounced local edge. */
enum { CONTINUOUS, DURATION, VOLUME };
enum { JOB_IDLE, JOB_ACTIVE, JOB_DRAIN, JOB_DONE, JOB_INCOMPLETE };
enum { TARGET_MET=1, USER_STOP, POWER_LOST, PROTECTION, CONTACT_LOST, TANK_LIMIT, TIME_LIMIT };
typedef struct { Event command; U unit,amount; } Request;
typedef struct {
 Config config;
 Calibration loop[5];
 U voltageMin,voltageMax,currentOn,currentMax,currentStall,startingMs,maxSpread;
 U maxRun,maxAge,maxGap,drainLimit;
 int hot,sourceMin,flowMin,pressureMin,pressureMax;
 bool tankMode,approved;
} Profile;
typedef struct {
 U now,epoch,frameStamp,valid;
 U mv[3],ma[3];
 int order;
 bool supply,chainOk,stopOk,aux,auxValid,remote,boardOk,channelTest;
} Feedback;
typedef struct {
 U state,unit,amount,reason,began,confirmedMs,stopping;
 uint64_t water,tail; /* hundredths of L/min times ms. Divide by 6000000 for litres. */
 bool complete,started;
} Delivery;
typedef struct {
 Panel panel;Delivery job;Sample measured[5];
 U last,priorFlow,cuts,failures,gaps,firstFault,lossAt,recoveredAt;
 uint64_t runMs,water;
 bool seen,flowGood;
} Controller;
static bool valid_profile(const Profile *cfg){
 const Config *c=&cfg->config;
 return cfg->approved&&c->id&&c->installation<=FULL&&c->minRest&&c->maxStarts&&c->maxStarts<=64&&
 c->settle&&c->prime>=c->settle&&c->timeout&&c->low>=0&&c->low<c->high&&c->high<=10000&&
 cfg->voltageMin&&cfg->voltageMin<cfg->voltageMax&&cfg->currentOn&&cfg->currentOn<cfg->currentMax&&
 cfg->currentMax<cfg->currentStall&&cfg->startingMs&&cfg->startingMs<=c->prime&&cfg->maxSpread&&
 cfg->maxRun>c->prime&&cfg->maxRun<=86400000&&cfg->maxAge&&cfg->maxAge<=5000&&cfg->maxGap&&
 cfg->maxGap<=cfg->maxAge&&cfg->drainLimit>=c->settle&&cfg->flowMin>0&&cfg->sourceMin>=0&&
 cfg->pressureMin>0&&cfg->pressureMax>cfg->pressureMin&&cfg->hot>0;
}
static bool valid_request(Request r,U cap){
 return (r.unit==CONTINUOUS&&!r.amount)||(r.unit==DURATION&&r.amount&&r.amount<=cap)||
        (r.unit==VOLUME&&r.amount&&r.amount<=100000);
}
static void control_cycle(Controller *d,const Profile *cfg,const Scan *s,Feedback h,Request r){
 Panel *q=&d->panel;
 Delivery *job=&d->job;
 U n=h.now,dt=d->seen?n-d->last:0;
 bool gap=dt>cfg->maxGap,first=!d->seen,was=q->runRequest,active=job->state==JOB_ACTIVE;
 bool interrupted=!h.supply||q->epoch!=h.epoch;
 if(!first&&q->powered&&!h.supply){d->cuts++;d->lossAt=n;}
 if(!first&&!q->powered&&h.supply)d->recoveredAt=n;
 d->seen=true;d->last=n;
 for(unsigned i=0;i<5;i++){
  d->measured[i]=measurement(cfg->loop[i],s->code[i],s->stamp[i],n,cfg->maxAge,(s->valid>>i)&1);
 }
 const Sample *v=d->measured;
 U invalid=invalid_mask(v);
 if(!cfg->tankMode)invalid&=~TANK;
 bool flowOk=!(invalid&FLOW)&&v[3].value>=0;
 if(!flowOk)invalid|=FLOW;
 bool interval=!gap&&!interrupted&&flowOk&&d->flowGood;
 if(active||job->state==JOB_DRAIN){
  if(!interval){if(job->complete)d->gaps++;job->complete=false;}
  else{
   uint64_t delta=(uint64_t)d->priorFlow*dt;
   job->water+=delta;d->water+=delta;
   if(!active)job->tail+=delta;
  }
  if(active&&q->confirmed&&!gap&&!interrupted){job->confirmedMs+=dt;d->runMs+=dt;}
 }
 d->flowGood=flowOk;d->priorFlow=flowOk?(U)v[3].value:0;
 U faults=0,carrying=0,min=UINT32_MAX,max=0;
#ifdef T3
 const unsigned phases=3;
#else
 const unsigned phases=1;
#endif
 for(unsigned i=0;i<phases;i++){
  if(h.mv[i]<cfg->voltageMin||h.mv[i]>cfg->voltageMax)faults|=SUPPLY;
  if(h.mv[i]<min)min=h.mv[i];
  if(h.mv[i]>max)max=h.mv[i];
  if(h.ma[i]>=cfg->currentOn)carrying|=1u<<i;
  if(h.ma[i]>=cfg->currentStall)faults|=STALL;
  else if(h.ma[i]>cfg->currentMax&&(!was||n-q->changed>=cfg->startingMs))faults|=OVERLOAD;
 }
#ifdef T3
 if(!min)faults|=PHASE;
 if(h.order!=1)faults|=SEQUENCE;
 if(max-min>cfg->maxSpread)faults|=IMBALANCE;
 if(h.valid==7&&carrying&&carrying!=7&&min)faults|=CT_RECHECK;
#endif
 int current=current_state(h.valid,carrying,h.auxValid);
 bool frameOk=n-h.frameStamp<cfg->maxAge&&current>=0;
 if(!h.chainOk||!h.boardOk||gap||!h.epoch)faults|=INTERLOCK;
 if(!(invalid&TEMP)&&v[0].value>=cfg->hot)faults|=HOT;
 if(flowOk&&v[3].value<cfg->flowMin)faults|=BAD_FLOW;
 if(!(invalid&PRESSURE)){
  if(v[4].value>cfg->pressureMax)faults|=BAD_PRESS;
  if(v[4].value<cfg->pressureMin)faults|=LOW_PRESS;
 }
 U reason=0;
 if(active){
  if(interrupted)reason=POWER_LOST;
  else if(!h.stopOk)reason=USER_STOP;
  else if(job->unit==DURATION&&job->confirmedMs>=job->amount)reason=TARGET_MET;
  else if(job->unit==VOLUME&&job->water>=(uint64_t)job->amount*6000000u)reason=TARGET_MET;
  else if(n-job->began>=cfg->maxRun){reason=TIME_LIMIT;faults|=32768;}
 }
 Event e=r.command;
 if(e.type==RSTART&&!valid_request(r,cfg->maxRun))e.type=NONE;
 if(e.type==BEAT&&(!active||job->unit!=r.unit||job->amount!=r.amount))e.type=NONE;
 if(job->state==JOB_DRAIN&&e.type!=STOP&&e.type!=RSTOP)e.type=NONE;
 Config c=cfg->config;c.required=TEMP|SOURCE|FLOW|PRESSURE;
 Input x={.now=n,.epoch=h.epoch,.power=h.supply,.ready=valid_profile(cfg),
  .localStop=!h.stopOk||reason||job->state==JOB_DRAIN,.sourceOk=!(invalid&SOURCE)&&v[1].value>=cfg->sourceMin,
  .permitRemote=h.remote,.automatic=cfg->tankMode,.tank=v[2].value,.invalid=invalid,
  .faults=faults,.measured=frameOk,.current=current==1,.aux=h.aux,.ctProof=h.channelTest};
 /* Uncommissioned readings do not establish real motor faults. */
 if(!x.ready){x.faults=INTERLOCK;x.sourceOk=true;x.measured=false;}
 bool automatic=q->mode==AUTO,remote=q->mode==REMOTE;
 bool keepCycle=job->state==JOB_DRAIN&&q->armed&&job->reason==TANK_LIMIT&&h.stopOk&&
   !interrupted&&h.supply&&e.type!=STOP&&e.type!=RSTOP;
 step(q,c,x,e);
 if(keepCycle&&!q->trip)q->armed=true;
 if(q->trip&&!d->firstFault)d->firstFault=q->trip&(~q->trip+1u);
 if(!q->trip)d->firstFault=0;
 if(!was&&q->runRequest){
  *job=(Delivery){.state=JOB_ACTIVE,.began=n,.complete=true};
  if(q->mode==REMOTE){job->unit=r.unit;job->amount=r.amount;}
 }
 if(q->confirmed&&job->state==JOB_ACTIVE)job->started=true;
 if(active&&!q->runRequest){
  if(!job->started)d->failures++;
  job->state=JOB_DRAIN;job->stopping=n;
  if(!reason&&q->trip)reason=PROTECTION;
  if(!reason&&cfg->tankMode&&v[2].value>=c.high)reason=TANK_LIMIT;
  if(!reason&&remote&&(!h.remote||n-q->lastBeat>=c.timeout))reason=CONTACT_LOST;
  job->reason=reason?reason:USER_STOP;
  if(automatic&&job->reason!=TANK_LIMIT)q->armed=false;
 }
 if(job->state==JOB_DRAIN){
  bool ended=q->electricalIdle&&flowOk&&!v[3].value;
  if(interrupted||ended||n-job->stopping>=cfg->drainLimit){
   if(!ended||interrupted||!job->started)job->complete=false;
   job->state=job->complete?JOB_DONE:JOB_INCOMPLETE;
   if(!ended&&!interrupted){q->trip|=CONTACT;q->permit=false;q->armed=false;}
  }
 }
}
