#ifndef MGX_STOP_OBSERVER_H
#define MGX_STOP_OBSERVER_H
#include <stdint.h>
#include <stdbool.h>
/* Diagnostic evidence only. No output for permission, reset or access.
   Each bit is an affirmative, separately qualified observation on one
   synchronous scan. Invalid, missing or stale observations MUST lose valid. */
enum { OPEN_A=1, OPEN_B=2, ZERO_I=4, DEAD_V1=8, DEAD_V2=16,
       STILL=32, PRESSURE_RELEASED=64, LOCAL_ISOLATOR=128, REQUIRED_PROOF=255 };
typedef struct {uint32_t now,stamp,serial,epoch,valid,proved;
 bool healthy,demand,request,ack;} StopScan;
typedef struct {uint32_t last,stamp,serial,epoch,since;
 bool tracked,released,acknowledged;} StopObserver;
static inline bool stop_observe(StopObserver *p,StopScan x){
 /* Illustrative timing contract. Require fresh sequence and sample time,
    continuous observations and a local release-press-release after dwell. */
 bool valid=x.epoch && x.healthy && x.demand && !x.request &&
   x.now-x.stamp<50 && x.valid==REQUIRED_PROOF && x.proved==REQUIRED_PROOF;
 if(!valid){*p=(StopObserver){0};return false;}
 if(p->tracked && (p->epoch!=x.epoch || x.now-p->last>100 ||
    x.now==p->last || x.stamp==p->stamp || x.stamp-p->stamp>150 ||
    x.serial-p->serial!=1)){
  *p=(StopObserver){0};return false;
 }
 if(!p->tracked){
  *p=(StopObserver){.tracked=true,.since=x.now,.epoch=x.epoch};
 }
 p->last=x.now;p->stamp=x.stamp;p->serial=x.serial;
 if(x.now-p->since<500){p->released=p->acknowledged=false;return false;}
 if(!x.ack)p->released=true;
 else if(p->released){p->acknowledged=true;p->released=false;}
 return p->acknowledged&&!x.ack;
}
#endif
