/* E1 RX. Send complete commands through a buffered UART sink. */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
typedef void (*Tx)(uint8_t);
typedef struct {
 unsigned pump,epoch,battery,alarm; int tenth[5];
 bool fresh,running,eligible,armed;
} Screen;
enum Touch { NO_TOUCH, LEFT_KEY, RIGHT_KEY, YES_KEY, BACK_KEY, QUIET_KEY };
static void word(Tx tx,const char *s){while(*s)tx((uint8_t)*s++);}
static void endcmd(Tx tx){tx(255);tx(255);tx(255);}
static void command(Tx tx,const char *s){word(tx,s);endcmd(tx);}
static void decimal(Tx tx,unsigned n){
 char a[10];unsigned i=0;
 do{a[i++]=(char)('0'+n%10);n/=10;}while(n);
 while(i)tx(a[--i]);
}
static void field(Tx tx,unsigned x,unsigned y,unsigned w,unsigned h,unsigned bg,const char *label){
 word(tx,"xstr ");decimal(tx,x);tx(',');decimal(tx,y);tx(',');decimal(tx,w);tx(',');decimal(tx,h);
 word(tx,",0,65535,");decimal(tx,bg);word(tx,",1,1,1,\"");word(tx,label);
}
static void finish(Tx tx){tx('"');endcmd(tx);}
static bool values_ok(const Screen *v){
 if(!v->fresh||!v->epoch||v->pump<1||v->pump>64)return false;
 for(unsigned i=0;i<5;i++)if(v->tenth[i]<(i?0:-999)||v->tenth[i]>(i==2?1000:99999))return false;
 return true;
}
static bool confirming(const Screen *v){
 return values_ok(v)&&v->eligible&&v->armed&&!v->running&&!v->alarm;
}
static bool hindi;
#define L(en,hi) (hindi?(hi):(en))
void screen_draw(Tx tx,const Screen *v,bool wake){
 static const char *const metric[]={"Motor ","Source ","Tank ","Flow ","Pressure "};
 static const char *const hi[]={"Motor ","Srot ","Tanki ","Bahaav ","Dabaav "};
 static const char *const unit[]={" C"," m"," %"," L/min"," bar"};
 if(wake){command(tx,"sleep=0");command(tx,"dim=95");command(tx,"sendxy=1");command(tx,"cls 0");}
 field(tx,0,0,80,48,4516,L("< PREV","< PICH"));finish(tx);
 field(tx,80,0,320,48,2186,"MGX   PUMP ");decimal(tx,v->pump);word(tx,L("     BAT ","  BATTERY "));
 if(v->battery<=100){decimal(tx,v->battery);tx('%');}else word(tx,"--");
 finish(tx);field(tx,400,0,80,48,4516,L("NEXT >","AAGE >"));finish(tx);
 bool good=values_ok(v);
 field(tx,0,48,480,48,v->alarm?47104:good?806:16904,
   !v->fresh?L("OFFLINE - STATE UNKNOWN","OFFLINE - STHITI AGYAAT"):v->alarm?L("ALARM - CHECK PANEL","CHETAVANI - PANEL DEKHE"):!good?L("DATA INVALID","GALAT DATA"):v->running?L("RUNNING","CHALU"):L("STOPPED","BAND"));
 if(v->alarm){word(tx,"  #");decimal(tx,v->alarm);}finish(tx);
 for(unsigned i=0;i<5;i++){
   field(tx,(i%2)*240,96+(i/2)*54,i==4?480:240,54,i%2?2186:2249,L(metric[i],hi[i]));
   if(good){int n=v->tenth[i];if(n<0){tx('-');n=-n;}
    decimal(tx,(unsigned)n/10);tx('.');decimal(tx,(unsigned)n%10);word(tx,unit[i]);}
   else word(tx,"--");
   finish(tx);
 }
 if(confirming(v)){
  field(tx,0,258,240,62,16904,L("CANCEL","RADD"));finish(tx);
  field(tx,240,258,240,62,806,L("CONFIRM START ","CHALU PAKKA "));decimal(tx,v->pump);finish(tx);
 }else{
  field(tx,0,258,480,62,v->alarm?47104:2186,v->alarm?L("MUTE ALARM","AWAAZ BAND"):!good?L("START LOCKED","START BAND"):v->running?L("USE PHYSICAL STOP","STOP BUTTON DABAYE"):v->eligible?L("PRESS START TO ARM","START DABAYE"):L("START LOCKED","START BAND"));finish(tx);
 }
}
/* Only awake press + release pairs on the same target count. */
enum Touch touch_frame(const Screen *v,const uint8_t *p,size_t n){
 if(!p||n!=9||p[0]!=0x67||p[5]>1||p[6]!=255||p[7]!=255||p[8]!=255)return NO_TOUCH;
 unsigned x=p[1]*256u+p[2], y=p[3]*256u+p[4];
 if(x>=480||y>=320)return NO_TOUCH;
 if(y<48)return x<80?LEFT_KEY:x>=400?RIGHT_KEY:NO_TOUCH;
 if(y<258)return NO_TOUCH;
 if(v->alarm)return QUIET_KEY;
 if(!confirming(v))return NO_TOUCH;
 return x<240?BACK_KEY:YES_KEY;
}
typedef struct {unsigned id,epoch,ms;enum Touch key;} Finger;
enum Touch touch_pair(Finger *f,const Screen *v,const uint8_t *p,size_t n,unsigned ms){
 enum Touch k=touch_frame(v,p,n),old=f->key;f->key=NO_TOUCH;
 if(k==NO_TOUCH)return NO_TOUCH;
 if(p[5]){*f=(Finger){v->pump,v->epoch,ms,k};return NO_TOUCH;}
 return old==k&&v->pump==f->id&&v->epoch==f->epoch&&ms-f->ms<1500?k:NO_TOUCH;
}
#ifdef TEST
#include <stdio.h>
#include <assert.h>
static FILE *file;
static void putbyte(uint8_t b){int r=fputc(b,file);assert(r!=EOF);}
static void sample(const char *path,Screen *v){
 file=fopen(path,"wb");assert(file);screen_draw(putbyte,v,true);assert(!fclose(file));
}
int main(void){
 Screen v={1,19,86,0,{440,124,720,0,0},true,false,true,false};
 Finger f={0};uint8_t p[]={103,1,44,1,33,1,255,255,255};
 sample("out/idle.uart",&v);assert(!touch_frame(&v,p,9));
 v.armed=true;sample("out/confirm.uart",&v);
 assert(!touch_pair(&f,&v,p,9,10));p[5]=0;assert(touch_pair(&f,&v,p,9,60)==YES_KEY);
 assert(!touch_pair(&f,&v,p,9,62));p[5]=1;touch_pair(&f,&v,p,9,70);
 v.epoch++;p[5]=0;assert(!touch_pair(&f,&v,p,9,80));
 v.fresh=false;assert(!touch_frame(&v,p,9));sample("out/offline.uart",&v);
 v.fresh=true;v.tenth[2]=1001;assert(!touch_frame(&v,p,9));v.tenth[2]=720;
 v.alarm=4;sample("out/trip.uart",&v);assert(touch_frame(&v,p,9)==QUIET_KEY);
 p[8]=0;assert(!touch_frame(&v,p,9));p[8]=255;p[0]=104;assert(!touch_frame(&v,p,9));
 hindi=true;sample("out/hindi.uart",&v);puts("PASS RX serial screens, stale data, alarm, range, malformed touch, epoch and duplicate release");
}
#endif
