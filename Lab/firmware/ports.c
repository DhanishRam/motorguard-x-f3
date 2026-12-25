/* F1, pure protocol and conversion functions. No live hardware access. */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#if defined(S1) || defined(T3)
typedef struct { uint8_t addr, config[3]; } Conversion;
typedef enum { UNFITTED, BAD_CONFIG, STALE, BELOW, ABOVE, GOOD } Quality;
typedef struct { int32_t low,high; uint16_t zero,span; bool fitted,calibrated; } Calibration;
typedef struct { Quality status; int32_t value; uint32_t stamp; } Sample;
/* Array order J21..25, J28 remote, UPS, tamper. Write register 1, then poll conversion complete and
 * verify mux before reading register 0. Single shot, FS 4.096 V, 128 SPS. */
bool ads_request(unsigned i,Conversion *out){
 if(!out||i>=8)return false;
 *out=(Conversion){i<4?0x48:0x49,{1,(uint8_t)(0xc3+16*(i%4)),0x83}};
 return true;
}
/* J28 3.3 V via 1k/10k -> 3.0 V nominal. 125 uV/count. Lab thresholds
 * for testing only. Neither ambiguity nor failed acquisition grants consent. */
#ifdef __wasm__
__attribute__((export_name("supervision")))
#endif
int supervision(int code,uint32_t age,int read_ok){
 if(!read_ok||age>=250||code<0||code>26400)return -1;
 if(code<=4000)return 0;
 return code>=20000?1:-1;
}
Sample measurement(Calibration c, int16_t count, uint32_t stamp,uint32_t now,uint32_t max_age,bool ok){
 Sample s={.stamp=stamp,.status=UNFITTED};
 if(!c.fitted)return s;
 s.status=BAD_CONFIG;
 if(!c.calibrated||!c.span||c.high<=c.low||c.high>100000||c.low< -100000||c.span>20000||!max_age)return s;
 s.status=STALE;
 if(!ok || now-stamp>=max_age)return s;
 int32_t delta=(int32_t)count-c.zero;
 if(delta<0){s.status=BELOW;return s;}
 if(delta>c.span){s.status=ABOVE;return s;}
 s.status=GOOD;
 s.value=c.low+(int32_t)(((int64_t)delta*(c.high-c.low)+c.span/2)/c.span);
 return s;
}
uint8_t invalid_mask(const Sample a[5]){
 uint8_t m=0;
 for(unsigned i=0;i<5;i++)if(a[i].status!=GOOD)m|=1u<<i;
 return m;
}
#elif defined(RX)
typedef struct {uint16_t mv;int16_t ma;uint8_t percent;bool valid;} Battery;
static uint16_t le16(const uint8_t *b){return b[0]+256u*b[1];}
/* UPS E 0x2D read-only. ID at 0x00. Data block 0x20..0x25. */
Battery gauge(uint8_t id,const uint8_t *buf,size_t n,bool fresh){
 if(id!=10 || n!=6 || !buf || !fresh || !le16(buf) || le16(buf+4)>100)return (Battery){0};
 return (Battery){le16(buf),(int16_t)le16(buf+2),buf[4],true};
}
enum { IGNORE,PREVIOUS,NEXT,CONFIRM,CANCEL,MUTE };
unsigned nextion_event(const uint8_t *b,size_t n){
 if(!b||n!=7||b[0]!=0x65||b[3]!=0||b[4]!=255||b[5]!=255||b[6]!=255)return IGNORE;
 if(b[1]==0 && b[2]==1)return PREVIOUS;
 if(b[1]==0 && b[2]==2)return NEXT;
 if(b[1]==1 && b[2]==1)return CONFIRM;
 if(b[1]==1 && b[2]==2)return CANCEL;
 if(b[1]==2 && b[2]==1)return MUTE;
 return IGNORE;
}
/* Only fixed commands and bounded numeric values. No untrusted UI strings. */
size_t hmi_number(uint8_t *out,size_t n,unsigned field,int value){
 if(!out||n<20||field>9||value< -999999||value>999999)return 0;
 const char label[]="n0.val=";
 unsigned i=0;
 for(;i<7;i++)out[i]=(uint8_t)label[i];
 out[1]='0'+field;
 if(value<0){out[i++]='-';value=-value;}
 int d=100000;while(d>1 && value<d)d/=10;
 while(d){out[i++]=(uint8_t)('0'+value/d);value%=d;d/=10;}
 for(unsigned j=0;j<3;j++)out[i++]=255;
 return i;
}
#endif
/* Read-only startup diagnostic sequence. Never emits a control or data command. */
const char *modem_probe(unsigned i){
 static const char *const q[]={"AT\r","ATI\r","AT+CPIN?\r","AT+CSQ\r","AT+CEREG?\r"};
 return i<sizeof(q)/sizeof(q[0])?q[i]:NULL;
}
#ifdef TEST
#include <stdio.h>
#include <assert.h>
#include <string.h>
int main(void){
 assert(modem_probe(0)&&modem_probe(4)&&!modem_probe(5));
#ifdef RX
 uint8_t buf[]={0x40,0x38,0x0c,0xfe,66,0},evt[]={0x65,1,1,0,255,255,255},msg[20];
 Battery b=gauge(10,buf,6,true);
 assert(b.valid && b.mv==14400 && b.ma==-500 && b.percent==66);
 assert(!gauge(10,buf,6,false).valid && !gauge(11,buf,6,true).valid);
 buf[4]=105;assert(!gauge(10,buf,6,true).valid);
 assert(nextion_event(evt,7)==CONFIRM);evt[3]=1;assert(!nextion_event(evt,7));
 evt[3]=0;evt[1]=2;assert(nextion_event(evt,7)==MUTE);
 evt[5]=0;assert(!nextion_event(evt,7));
 assert(hmi_number(msg,20,4,-123)==14&&!memcmp(msg,"n4.val=-123\xff\xff\xff",14));
 assert(!hmi_number(msg,20,10,42));
 puts("PASS UPS identity, signed current, invalid status, Nextion events and output framing");
#else
 Conversion c;
 Sample a[5];Calibration cal={0,1000,3200,12800,true,true};
 for(unsigned i=0;i<5;i++){
  assert(ads_request(i,&c) && c.addr==(i<4?72:73) && c.config[1]==195+(i%4)*16);
  a[i]=measurement(cal,3200+3200*i,1,2,3,true);
  assert(a[i].status==GOOD && a[i].value==(int)i*250);
 }
 assert(!invalid_mask(a)&&!ads_request(8,&c));
 for(unsigned i=5;i<8;i++)assert(ads_request(i,&c)&&c.addr==73&&c.config[1]==195+(i%4)*16);
 assert(supervision(24000,249,1)==1 && supervision(24000,250,1)==-1);
 assert(supervision(24000,10,0)==-1 && supervision(0,0,1)==0 && supervision(16000,0,1)==-1);
 assert(supervision(-1,0,1)==-1 && supervision(26401,0,1)==-1);
 puts("PASS J28 mux channels, high, low, missing, ambiguous, stale, out of range");
 a[4]=measurement(cal,0,2,2,3,true);
 assert(a[4].status==BELOW && invalid_mask(a)==16);
 assert(measurement(cal,20000,1,2,3,true).status==ABOVE);
 assert(measurement(cal,4000,1,4,3,true).status==STALE);
 cal.calibrated=false;assert(measurement(cal,4000,1,2,3,true).status==BAD_CONFIG);
 cal.fitted=false;assert(measurement(cal,4000,1,2,3,true).status==UNFITTED);
 puts("PASS 5 converters/mux selections, calibration endpoints, under/over, stale, absence");
#endif
 return 0;
}
#endif

