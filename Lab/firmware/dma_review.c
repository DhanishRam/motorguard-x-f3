/* Host-only DMA boundary exercise. Buffers belong to foreground until released.
   No peripheral setup, no motoring interface. */
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include <math.h>
typedef struct { uint32_t sequence,stamp; bool synced; double rms[6]; } Burst;
static bool consume(Burst *s,const uint16_t *raw,unsigned scans,unsigned channels,uint32_t seq,uint32_t now,uint32_t at,bool overrun){
 bool prior=s->synced;s->synced=false;
 if(!raw||overrun||scans!=64||(channels!=2&&channels!=6)||now-at>=80||
    (prior&&(seq-s->sequence!=1||at-s->stamp<15||at-s->stamp>40)))return false;
 Burst next={.sequence=seq,.stamp=at,.synced=true};
 const unsigned slot[]={0,3,2,5,1,4};
 for(unsigned i=0;i<channels;i++){
  uint64_t total=0,ss=0;
  for(unsigned j=0;j<64;j++){
   uint32_t x=raw[j*channels+i];
   if(x<=8||x>=4087)return false;
   total+=x;ss+=(uint64_t)x*x;
  }
  if(total<64*1800||total>64*2300)return false;
  next.rms[slot[i]]=sqrt((double)(64*ss-total*total))/64;
 }
 *s=next;return true;
}
int main(void){
 uint16_t x[384];Burst b={0};
 for(unsigned j=0;j<64;j++)for(unsigned i=0;i<6;i++)x[j*6+i]=2048+(j%2?1:-1)*(int)(i+1);
 for(unsigned i=0;i<500000;i++){
  uint32_t t=0xfffe0000u+20*i;
  assert(consume(&b,x,64,6,0xfffffff0u+i,t+1,t,false));
  assert(b.rms[0]==1&&b.rms[3]==2&&b.rms[5]==4&&b.rms[1]==5);
 }
 assert(!consume(&b,x,64,6,b.sequence,b.stamp+20,b.stamp+20,false));
 assert(!consume(&b,x,64,2,1,80,0,false));
 assert(!consume(&b,x,64,6,1,30,20,true));
 for(int i=0;i<64;i++)assert(!consume(&b,x,i,6,1,20,20,false));
 for(int i=0;i<384;i++){uint16_t v=x[i];x[i]=4095;assert(!consume(&b,x,64,6,1,20,20,false));x[i]=v;}
 for(int i=0;i<128;i++)x[i]=0;
 assert(!consume(&b,x,64,2,1,1,0,false));
 puts("PASS host DMA consumer 500000 six-channel frames, wrap, duplicate, overrun, stale, 64 short counts, 384 clip positions, low rail");
}
