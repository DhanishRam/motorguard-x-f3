/* MotorGuard X F1. Transport verifies mTLS identity, command lifetime and
 * session before delivering an event. Panel tick and timeout use monotonic
 * milliseconds. RX input receives seconds and RX dispatch takes milliseconds. */
#include "core.c"
#include "ports.c"
#include "transport.c"
#if defined(__wasm__) || defined(MGX_VIRTUAL_UART)
#include "telemetry.h"
#endif
#include "board_pins.h"
#ifdef RX
_Static_assert(MGX_PIN_STOP_N==14 && MGX_PIN_WD_PULSE==12 && MGX_PIN_START_N==15 && MGX_PIN_MUTE_N==16,"RX controls");
#else
_Static_assert(MGX_PIN_WD_PULSE==17 && MGX_PIN_PERMIT==26 && MGX_PIN_RUN_REQ==27 && MGX_PIN_TYPE==3 && MGX_PIN_SUPPLY_OK==14,"panel supervisor pins");
#endif
#ifdef __wasm__
void *memcpy(void *to,const void *from,size_t n){unsigned char *d=to;const unsigned char *s=from;while(n--)*d++=*s++;return to;}
void *memset(void *to,int v,size_t n){unsigned char *d=to;while(n--)*d++=(unsigned char)v;return to;}
#endif
#ifdef RX
#include "display.c"
static Receiver rx;
static U at;
static bool held;
static Slot pumps[64];
#ifdef __wasm__
__attribute__((export_name("update")))
#endif
U update(U id,U t,U alarm,U flags){
 if(!id||id>64||!t)return 0;
 pumps[id-1].id=id;
 Slot s={.id=id,.stamp=t,.alarm=alarm,.flags=flags};
 return receive(&rx,pumps,64,&s);
}
#ifdef __wasm__
__attribute__((export_name("input")))
#endif
U input(U now,U id,U epoch,U key,U allowed){
 /* Debounced 1=start 2=stop 3=confirm 4=cancel 5=ack 0=release */
 if(rx.pending && (now-at>=8 || !allowed || id!=rx.selected || epoch!=rx.epoch))rx.pending=0;
 if(!key){held=false;return 0;}
 if(key==5){mute_rx(&rx);rx.pending=0;return 0;}
 if(key==4){rx.pending=0;return 0;}
 if(held && key!=2)return 0;
 held=true;
 if(key==1)at=now;
 Event e=buttons(&rx,id,epoch,key==1,key==3,key==2,allowed && epoch);
 return e.type;
}
#ifdef __wasm__
__attribute__((export_name("pending")))
#endif
U pending(void){return rx.pending;}
#ifdef __wasm__
__attribute__((export_name("alert")))
#endif
U alert(void){return rx.alert;}
#ifdef __wasm__
__attribute__((export_name("ringing")))
#endif
U ringing(void){return rx.buzzer;}
/* Feed debounced switch edges and decoded display packets on one task.
 * Return navigation separately. Any physical STOP preempts touch. */
typedef struct { U command, target; int navigate; } Decision;
static Finger contact;
Decision dispatch(Screen v,U ms,U key,const uint8_t *packet,size_t n){
 U now=ms/1000, ok=values_ok(&v)&&v.eligible&&!v.running&&!v.alarm;
 Decision d={0,v.pump,0};
 if(key==2||key==5||key==4){
  contact.key=NO_TOUCH;
  d.command=input(now,v.pump,v.epoch,key,0);
  return d;
 }
 if(key==1){contact.key=NO_TOUCH;input(now,v.pump,v.epoch,1,ok);return d;}
 input(now,v.pump,v.epoch,0,ok);
 if(!packet)return d;
 v.armed=v.armed&&pending()==v.pump;
 enum Touch t=touch_pair(&contact,&v,packet,n,ms);
 if(t==YES_KEY)d.command=input(now,v.pump,v.epoch,3,ok);
 if(t==QUIET_KEY)input(now,v.pump,v.epoch,5,0);
 if(t==LEFT_KEY||t==RIGHT_KEY||t==BACK_KEY){
  input(now,v.pump,v.epoch,4,0);
  d.navigate=t==LEFT_KEY?-1:t==RIGHT_KEY?1:0;
 }
 return d;
}
#else
/* Validate a complete, fresh observation before accepting motor state.
 * Each bit represents one commissioning-qualified phase channel. Upstream
 * must determine presence from calibrated measurements with hysteresis.
 * Return -1 for unknown, 0 for all idle, 1 for all carrying current. */
#ifdef __wasm__
__attribute__((export_name("current_state")))
#endif
int current_state(U valid,U carrying,U aux_fresh){
#ifdef T3
 const U required=7;
#else
 const U required=1;
#endif
 if(aux_fresh!=1 || valid!=required || (carrying & ~valid))return -1;
 if(!carrying)return 0;
 return carrying==required?1:-1;
}
static Panel p;
static U bootAt;
static U lastNow;
static U minimumSeq;
/* Synthetic fixture only. No motor profile in the catalogue is commissioned. */
#ifdef __wasm__
__attribute__((export_name("tick")))
#endif
U tick(U now,U id,U epoch,U seq,U op,U sensors,U faults,int tank,U flags,U timeout){
 Config c={id,(flags>>9)&3,27,timeout,2000,8,3000,5000,2500,9000};
 Input x={.now=now,.epoch=epoch,.power=flags&1,.ready=flags&2,.localStop=flags&4,
   .sourceOk=flags&8,.permitRemote=flags&16,.automatic=flags&32,.current=flags&64,
   .aux=flags&128,.measured=flags&256,.ctProof=flags&2048,.invalid=sensors,.faults=faults,.tank=tank};
 if(!epoch||!id||now<lastNow||!timeout)x.ready=false;
 if(!p.powered || !x.power || epoch!=p.epoch){bootAt=now;minimumSeq=seq;}
 if(seq<=minimumSeq || now==bootAt)op=NONE;
 lastNow=now;
 step(&p,c,x,(Event){id,seq,epoch,op});
 return p.runRequest|p.confirmed<<1|p.electricalIdle<<2|p.armed<<3|p.permit<<4|p.mode<<5;
}
#ifdef __wasm__
__attribute__((export_name("trip")))
#endif
U trip(void){return p.trip;}
#ifdef __wasm__
__attribute__((export_name("warning")))
#endif
U warning(void){return p.warning;}
#ifdef __wasm__
__attribute__((export_name("count")))
#endif
U count(void){return p.count;}
/* Synthetic ADC scale. Status is 0..5 per ports.c, values are hundredths. */
#ifdef __wasm__
__attribute__((export_name("sample")))
#endif
int sample(int count,U high,U age,U validity) {
 Calibration c={0,(int32_t)high,3200,12800,validity!=0,validity!=1};
 Sample v=measurement(c,(int16_t)count,0,age,1500,true);
 return v.status==GOOD ? v.value : -1-(int)v.status;
}
#ifdef __wasm__
__attribute__((export_name("tripOnly")))
#endif
U tripOnly(void){return p.tripRequest;}
#ifdef __wasm__
__attribute__((export_name("restore")))
#endif
void restore(U latched){p.trip|=latched;}
/* RMS in 1/256 ADC counts. Subtract the exact sample mean via the
 * variance identity. At 1024 12-bit samples the scaled products fit in 64 bits.
 * Fractional arithmetic reduces truncation, it cannot improve ADC resolution. */
static int rms_q8(const uint16_t *v,U n){
 if(!v||n<2||n>1024)return -1;
 uint64_t sum=0,ss=0;
 for(U i=0;i<n;i++){
   U a=v[i]; if(a<=1||a>=4094)return -1;
   sum+=a; ss+=a*a;
 }
 uint64_t e=(n*ss-sum*sum)<<16;
 U lo=0,hi=4096*256;
 while(hi-lo>1){
   U m=(lo+hi)/2;uint64_t t=(uint64_t)m*n;
   if(t*t<=e)lo=m;else hi=m;
 }
 return (int)lo;
}
#ifdef __wasm__
__attribute__((export_name("rms")))
#endif
int rms(const uint16_t *v,U n){
 int q=rms_q8(v,n);return q<0?-1:q/256;
}
/* Six synchronised channels, one 64-sample cycle, 768 bytes.
 * Arbitrary partial cycles and non-coherent sampling are outside the fixture. */
static uint16_t frames[6][64];
#ifdef __wasm__
__attribute__((export_name("frame_address")))
#endif
uint16_t *frame_address(void){return frames[0];}
#ifdef __wasm__
__attribute__((export_name("frame_rms_q8")))
#endif
int frame_rms_q8(U channel){return channel<6?rms_q8(frames[channel],64):-1;}
#ifdef __wasm__
__attribute__((export_name("frame_rms")))
#endif
int frame_rms(U channel){return channel<6?rms(frames[channel],64):-1;}
#ifdef __wasm__
__attribute__((export_name("phase_order")))
#endif
int phase_order(void){
 int rise[3]={-1,-1,-1};
 for(int k=0;k<3;k++){
  if(frame_rms(k)<32)return 0;
  for(int j=0;j<64;j++){
   if(frames[k][(j+63)%64]<2048 && frames[k][j]>=2048){
    if(rise[k]!=-1)return 0;
    rise[k]=j;
   }
  }
  if(rise[k]<0)return 0;
 }
 int b=(rise[1]-rise[0]+64)%64,c=(rise[2]-rise[0]+64)%64;
 if(b>=19&&b<=24&&c>=40&&c<=45)return 1;
 if(c>=19&&c<=24&&b>=40&&b<=45)return -1;
 return 0;
}
#endif

