/* MGX/1, fixed-size diagnostic datagrams. Requires transport.c.
 * No control opcodes, no implicit structure layout, no key material. */
#pragma once
enum { WIRE_SIZE=64, WIRE_S1=1, WIRE_T3=2, WIRE_RX=3, WIRE_UNKNOWN=255 };
#if defined(S1)
#define LOCAL_WIRE_ID WIRE_S1
#elif defined(T3)
#define LOCAL_WIRE_ID WIRE_T3
#else
#define LOCAL_WIRE_ID WIRE_RX
#endif

static inline void wire_checksum(uint8_t *p){
 uint16_t crc=rtu_crc(p,62);
 p[62]=(uint8_t)crc;p[63]=(uint8_t)(crc>>8);
}
static inline bool wire_shape(const uint8_t *p){
 if(p[0]!='M'||p[1]!='G'||p[2]!=1||p[3]!=WIRE_SIZE||
    (p[4]!=WIRE_S1&&p[4]!=WIRE_T3)||(p[5]&0xf0)||p[7]>1||
    !take32(p+8)||!take32(p+12)||take32(p+20)>=262144u)return false;
 if(p[29]!=WIRE_UNKNOWN&&(!p[7]||p[29]>100))return false;
 static const uint32_t limit[5]={12000,5000,10000,100000,1000};
 for(unsigned i=0;i<5;i++){
  uint8_t q=p[24+i];uint32_t n=take32(p+30+4*i);
  if(q>6||(q==1&&i!=2)||(!(p[5]&1)&&q)||
     (q==6?n>limit[i]:n!=0))return false;
 }
 for(unsigned i=0;i<6;i++){
  unsigned v=p[50+2*i]+256u*p[51+2*i];
  if(v!=65535u&&(!(p[5]&1)||(p[4]==WIRE_S1&&i%3)||v>10000u))return false;
 }
 return true;
}
static inline bool wire_valid(const uint8_t *p){
 return rtu_crc(p,WIRE_SIZE)==0&&wire_shape(p);
}
typedef struct {uint32_t epoch,seq,at;} WireSeen;
static inline bool wire_accept(WireSeen seen[2],const uint8_t *p,uint32_t now){
 if(!wire_valid(p)||p[7])return false;
 WireSeen *s=seen+p[4]-1;
 uint32_t epoch=take32(p+8),seq=take32(p+12);
 if(epoch<s->epoch||(epoch==s->epoch&&seq<=s->seq))return false;
 *s=(WireSeen){epoch,seq,now};
 return true;
}
static inline void wire_receipt(uint8_t *p,uint8_t gauge){
 p[7]=1;p[29]=gauge;wire_checksum(p);
}
static inline bool wire_matches(const uint8_t *sent,const uint8_t *ack){
 if(!wire_valid(ack)||!ack[7]||sent[7]||sent[4]!=LOCAL_WIRE_ID)return false;
 for(unsigned i=0;i<62;i++)if(i!=7&&i!=29&&sent[i]!=ack[i])return false;
 return true;
}
#ifdef __wasm__
static uint8_t wire_box[WIRE_SIZE];
#define WIRE_EXPORT(name) __attribute__((export_name(#name)))
WIRE_EXPORT(wire_address) uintptr_t wire_address(void){return (uintptr_t)wire_box;}
#ifdef RX
static WireSeen wire_seen[2];
WIRE_EXPORT(wire_rx) unsigned wire_rx(unsigned id,uint32_t now,unsigned gauge){
 if((gauge>100&&gauge!=WIRE_UNKNOWN)||wire_box[4]!=id||
    !wire_accept(wire_seen,wire_box,now))return 0;
 wire_receipt(wire_box,(uint8_t)gauge);
 return WIRE_SIZE;
}
#else
static uint8_t wire_last[WIRE_SIZE];
WIRE_EXPORT(wire_tx) unsigned wire_tx(void){
 if(wire_box[7]||wire_box[4]!=LOCAL_WIRE_ID||!wire_shape(wire_box))return 0;
 wire_checksum(wire_box);
 for(unsigned i=0;i<WIRE_SIZE;i++)wire_last[i]=wire_box[i];
 return WIRE_SIZE;
}
WIRE_EXPORT(wire_ack) unsigned wire_ack(void){
 if(!wire_matches(wire_last,wire_box))return 0;
 wire_last[4]=0;return 1;
}
#endif
#endif
