#include "controller.h"
/* Integer ratios convert RMS counts * 256 to mV or mA after calibration.
   No field profile in this repository has commissioned ratios. */
#include "site.h"
static Installation installation;
static Controller controller;
static U frameAt;
static bool haveFrame;
typedef struct {U stamp,trip,flags,cuts,restored,quality,accepted,sequence;} PanelTrace;
__attribute__((section(".trace"),used)) static volatile PanelTrace trace;
static U electrical(int q,U gain,bool *ok){
 if(q<0||!gain){*ok=false;return 0;}
 uint64_t value=((uint64_t)q*gain+128000)/256000;
 if(value>UINT32_MAX){*ok=false;return 0;}
 return (U)value;
}
static U local_edge(U now,U keys){
 static U seen,at;
 static bool released;
 if(seen!=keys){seen=keys;at=now;return NONE;}
 if(now-at<40)return NONE;
 if(!keys){released=true;return NONE;}
 if(!released)return NONE;
 released=false;
 return keys==1?START:keys==2?RESET:keys==4?ARM:NONE;
}
static volatile FieldStatus optionalStatus;
static void panel_task(U now,bool retained){
 U a=GPIOA->IDR,b=GPIOB->IDR,c=GPIOC->IDR;
 bool type=(c&(1u<<15))!=0;
#ifdef T3
 const U phases=3;bool boardOk=type;
#else
 const U phases=1;bool boardOk=!type;
#endif
 Feedback h={.now=now,.epoch=1,.frameStamp=frameAt,.order=rotation,.supply=!!(a&(1u<<7)),
  .chainOk=retained&&!(a&(1u<<12)),.stopOk=!!(b&(1u<<7)),.aux=!!(b&(1u<<4)),.auxValid=true,
  .boardOk=boardOk,.remote=supervision(adc.code[5],now-adc.stamp[5],adc.valid&32)==1};
 for(U i=0;i<phases;i++){
  bool ok=haveFrame&&!dropped;
  h.mv[i]=electrical(counts_q8[i],installation.microUnitsPerCount[i],&ok);
  h.ma[i]=electrical(counts_q8[i+3],installation.microUnitsPerCount[i+3],&ok);
  if(ok)h.valid|=1u<<i;
 }
 U keys=(!(b&64)?1u:0u)|(!(c&(1u<<14))?2u:0u);
 if(keys==1&&(b&32)&&installation.site.tankMode)keys=4;
 Request r={.command={installation.site.config.id,trace.sequence+1,1,local_edge(now,keys)}};
 optionalStatus=field_status(&gateway,installation.field,now);
 /* No independently qualified external stop supervision on F3. Even a
    mistakenly populated site profile must stay inhibited on this target. */
 if(installation.site.config.installation!=MONITOR)h.chainOk=false;
 if(installation.field.zone&&!optionalStatus.path)h.chainOk=false;
 control_cycle(&controller,&installation.site,&adc,h,r);
 const Panel *panel=&controller.panel;
 trace=(PanelTrace){now,panel->trip,(U)panel->runRequest|((U)panel->permit<<1)|((U)h.supply<<2)|
  ((U)h.boardOk<<3),controller.cuts,controller.recoveredAt,invalid_mask(controller.measured),h.valid,r.command.seq};
 /* Diagnostic target provides no actuator backend. */
 if(panel->runRequest||panel->permit)fault();
}

