/* Byte-oriented drivers. Board adapter supplies I/O. No output or start operation. */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
typedef struct {uint32_t seq,trip,seconds,litres,losses;} Journal;
typedef bool (*Transfer)(uint16_t,uint8_t*,unsigned,bool);
static uint16_t rtu_crc(const uint8_t *p,unsigned n){
 uint16_t v=65535;
 while(n--){v^=*p++;for(int j=0;j<8;j++)v=(v&1)?(v>>1)^0xa001:v>>1;}
 return v;
}
static void put32(uint8_t *p,uint32_t x){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(x>>(8*i));}
static uint32_t take32(const uint8_t *p){
 uint32_t x=0;for(unsigned i=0;i<4;i++)x|=(uint32_t)p[i]<<(8*i);return x;
}
/* Each slot starts on a separate page. Transfer must wait for the write cycle. */
/* Pages 0..7 are reserved for legacy data and configuration. Only version 2
   records are read. No implicit migration or provisioning of empty devices. */
enum { JOURNAL_START=512, JOURNAL_SLOTS=32, JOURNAL_END=JOURNAL_START+64*JOURNAL_SLOTS };
static int slot_read(Transfer io,unsigned page,Journal *j){
 uint8_t b[24];
 if(!io(JOURNAL_START+page*64,b,sizeof b,false))return -1;
 /* A dirty slot may be a newer trip. Do not trust an older snapshot. */
 if(b[23]!=0xa5||b[20]!=2||rtu_crc(b,23)){
  if(b[0]!=0&&b[0]!=255)return -1;
  for(unsigned i=1;i<24;i++)if(b[i]!=b[0])return -1;
  return 0;
 }
 *j=(Journal){take32(b),take32(b+4),take32(b+8),take32(b+12),take32(b+16)};
 return (j->seq%JOURNAL_SLOTS)==page?1:-1;
}
bool recover_state(Transfer io,Journal *out){
 if(!io||!out)return false;
 Journal newest={0},v;uint32_t sequences[JOURNAL_SLOTS];unsigned n=0;
 for(unsigned i=0;i<JOURNAL_SLOTS;i++){
  int status=slot_read(io,i,&v);
  if(status<0)return false; /* An unreadable page could hide a later event. */
  if(!status)continue;
  if(!n||v.seq-newest.seq<JOURNAL_SLOTS)newest=v;
  sequences[n++]=v.seq;
 }
 if(!n)return false;
 for(unsigned i=0;i<n;i++)if(newest.seq-sequences[i]>=n)return false; /* a missing intermediate page is ambiguous */
 *out=newest;return true;
}
bool commit_state(Transfer io,Journal j){
 if(!io)return false;
 uint16_t off=JOURNAL_START+(j.seq%JOURNAL_SLOTS)*64;uint8_t b[24]={0},mark=0x5a;
 put32(b,j.seq);put32(b+4,j.trip);put32(b+8,j.seconds);put32(b+12,j.litres);put32(b+16,j.losses);b[20]=2;
 uint16_t crc=rtu_crc(b,21);b[21]=crc;b[22]=crc>>8;
 if(!io(off+23,&mark,1,true)||!io(off,b,23,true))return false;
 mark=0xa5;Journal r;
 return io(off+23,&mark,1,true)&&slot_read(io,j.seq%JOURNAL_SLOTS,&r)==1&&r.seq==j.seq&&r.trip==j.trip&&r.seconds==j.seconds&&r.litres==j.litres&&r.losses==j.losses;
}
#ifndef RX
/* Read-only Modbus RTU, function 04, one register. */
bool module_query(uint8_t addr,uint16_t reg,uint8_t *b,unsigned len){
 if(!addr||addr>247||len<8||!b)return false;
 b[0]=addr;b[1]=4;b[2]=reg>>8;b[3]=reg;b[4]=0;b[5]=1;
 uint16_t c=rtu_crc(b,6);b[6]=c;b[7]=c>>8;return true;
}
bool module_result(uint8_t addr,const uint8_t *b,unsigned n,uint32_t age,uint16_t *out){
 if(!b||!out||!addr||addr>247||n!=7||age>=1000||b[0]!=addr||b[1]!=4||b[2]!=2||rtu_crc(b,n))return false;
 *out=(b[3]<<8)|b[4];return true;
}
typedef struct {unsigned next;uint32_t since;bool waiting;int16_t code[8];uint32_t stamp[8];uint8_t valid;} Scan;
typedef bool (*Bus)(uint8_t,uint8_t,uint8_t*,bool);
bool scan_step(Scan *s,Bus io,uint32_t now){
 if(!s||!io||s->next>=8)return false;
 unsigned k=s->next;Conversion c;if(!ads_request(k,&c))return false;
 uint8_t b[2];bool good=false;
 if(!s->waiting){
  if(io(c.addr,1,c.config+1,true)){s->waiting=true;s->since=now;return false;}
 }else if(now-s->since<25&&io(c.addr,1,b,false)){
  if(!(b[0]&128))return false;
  if(b[0]==c.config[1]&&b[1]==c.config[2]&&io(c.addr,0,b,false)){
   s->code[k]=(int16_t)((b[0]<<8)|b[1]);s->stamp[k]=now;good=true;
  }
 }
 if(good)s->valid|=1u<<k;else s->valid&=~(1u<<k);
 s->waiting=false;s->next=(k+1)%8;return good;
}
#endif
#ifdef TRANSPORT_TEST
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint8_t mem[JOURNAL_END];static int budget;static unsigned unreadable;
static bool bus(uint16_t a,uint8_t *p,unsigned n,bool w){
 if(a<JOURNAL_START||a+n>sizeof mem||a==unreadable)return false;
 while(n--){if(w){if(budget--<=0)return false;mem[a++]=*p++;}else *p++=mem[a++];}
 return true;
}
#ifndef RX
static uint8_t cfg[2];
static bool mock(uint8_t a,uint8_t reg,uint8_t *b,bool w){
 assert(a==0x48||a==0x49);
 if(w)memcpy(cfg,b,2);else if(reg)memcpy(b,cfg,2);else {b[0]=16;b[1]=0;}return true;
}
#endif
int main(void){
 Journal r;assert(!recover_state(bus,&r));
 for(int i=0;i<=25;i++){
  memset(mem,0,sizeof mem);budget=25;assert(commit_state(bus,(Journal){0xffffffff,8,1,2,3}));
  budget=i;assert(commit_state(bus,(Journal){0,32,2,3,4})==(i==25));
  if(i>0&&i<25)assert(!recover_state(bus,&r));
  else assert(recover_state(bus,&r)&&r.trip==(i==25?32u:8u));
 }
 for(unsigned bit=0;bit<192;bit++){
  mem[JOURNAL_START+bit/8]^=1u<<(bit%8);assert(!recover_state(bus,&r));
  mem[JOURNAL_START+bit/8]^=1u<<(bit%8);
 }
 puts("PASS all 192 newest-record bit faults inhibit recovery");
 mem[JOURNAL_START+5]^=128;assert(!recover_state(bus,&r));
 memset(mem,0,sizeof mem);
 for(unsigned i=0;i<4096;i++){
  uint32_t seq=0xfffff800u+i;
  budget=25;assert(commit_state(bus,(Journal){seq,i,1,2,3}));
  assert(recover_state(bus,&r)&&r.seq==seq&&r.trip==i);
 }
 for(unsigned i=0;i<JOURNAL_SLOTS;i++){
  unreadable=JOURNAL_START+i*64;assert(!recover_state(bus,&r));
 }
 unreadable=0;
 uint8_t saved[24];memcpy(saved,mem+JOURNAL_START+64,24);
 memset(mem+JOURNAL_START+64,255,24);assert(!recover_state(bus,&r));
 memcpy(mem+JOURNAL_START+64,saved,24);assert(recover_state(bus,&r));
 budget=25;assert(commit_state(bus,(Journal){10000,0,0,0,0}));
 assert(!recover_state(bus,&r));
 puts("PASS v2 journal 4096 checkpoints, rollover, 32 page read faults and ambiguous history");
 puts("PASS journal, 26 interruption positions, rollover and corrupt newest slot");
#ifndef RX
 Scan s={0};for(unsigned j=0;j<8;j++){assert(!scan_step(&s,mock,j*10));assert(scan_step(&s,mock,j*10+9));assert(s.code[j]==4096);}
 assert(s.valid==255);scan_step(&s,mock,90);assert(!scan_step(&s,mock,120)&&s.valid==254);
 scan_step(&s,mock,130);cfg[0]^=16;assert(!scan_step(&s,mock,140)&&s.valid==252);
 uint8_t b[8]={1,4,2,0,99};uint16_t x=rtu_crc(b,5);
 b[5]=x;b[6]=x>>8;assert(module_result(1,b,7,10,&x)&&x==99);
 assert(!module_result(1,b,7,1000,&x)&&!module_result(2,b,7,0,&x));b[3]^=1;
 assert(!module_result(1,b,7,0,&x)&&module_query(1,0,b,8)&&!rtu_crc(b,8));
 puts("PASS eight ADC channels, timeout, mux mismatch, stale, wrong station and malformed RTU");
#endif
 return 0;
}
#endif
