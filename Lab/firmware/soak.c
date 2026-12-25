/* Virtual time only. No target I/O. Exercise the production inhibition invariant. */
#include "runtime.c"
#include "controller.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 Controller fleet[20]={0};
#ifdef T3
 const unsigned ids[]={2,4,5,6,7,11,13,14,15,16,20,21,22,23,24,25,27,28,29,30};
#else
 const unsigned ids[]={1,3,8,9,10,12,17,18,19,26};
#endif
 unsigned n=sizeof(ids)/sizeof(ids[0]),wraps=0;
 for(unsigned k=0;k<1296000;k++){
  U t=0xff000000u+100u*k;
  if(t<100)wraps++;
  for(unsigned i=0;i<n;i++){
   unsigned id=ids[i];
   if(k&&!(k%180000))fleet[i]=(Controller){0};
   Profile disabled={.config={.id=id,.installation=MONITOR},.maxAge=250,.maxGap=150};
   Scan scan={.valid=31};
   Feedback in={.now=t,.frameStamp=t-(k%197?0:501),.order=1,.supply=!!(k%919),.chainOk=true,
    .auxValid=true,.stopOk=!!(k%53),.boardOk=true,.epoch=1+k/180000,.valid=7,.remote=true,
    .mv={230000,230000,230000}};
   Request request={.command={id,k+1,in.epoch,(k+i)%7}};
   control_cycle(&fleet[i],&disabled,&scan,in,request);
   assert(!fleet[i].panel.runRequest&&!fleet[i].panel.permit);
  }
 }
 assert(wraps==1);
 printf("PASS %u inhibited profiles x 36 virtual hours, %u cycles, 7 state resets each, tick rollover and repeated requests\n",n,n*1296000);
}
