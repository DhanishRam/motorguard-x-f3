#include "runtime.c"
#include <assert.h>
#include <stdio.h>
int main(void){
 Screen v={1,9,81,0,{440,124,720,0,0},true,false,true,false};
 uint8_t p[]={103,1,44,1,33,1,255,255,255};
 dispatch(v,1000,1,NULL,0);v.armed=pending()!=0;assert(v.armed);
 dispatch(v,1200,0,p,9);p[5]=0;
 assert(dispatch(v,1350,0,p,9).command==RSTART);
 assert(dispatch(v,1351,0,p,9).command==NONE);
 dispatch(v,2000,1,NULL,0);p[5]=1;dispatch(v,2200,0,p,9);p[5]=0;
 assert(dispatch(v,2300,2,p,9).command==RSTOP);assert(!pending());
 dispatch(v,2400,0,NULL,0);dispatch(v,3000,1,NULL,0);
 p[5]=1;dispatch(v,10900,0,p,9);p[5]=0;
 assert(dispatch(v,11000,0,p,9).command==NONE);
 puts("PASS physical start + touchscreen confirmation, timeout, duplicate release and simultaneous STOP");
}
