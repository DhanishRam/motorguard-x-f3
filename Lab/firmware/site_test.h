#include "field.h"
#include "site.h"
static uint8_t record[256];
static bool fixture(uint16_t pos,uint8_t *b,unsigned n,bool wr){
 if(wr||pos<256||pos+n>512)return false;
 for(U i=0;i<n;i++)b[i]=record[pos-256+i];
 return true;
}
static void seal(void){U crc=rtu_crc(record,254);record[254]=crc;record[255]=crc>>8;}
static void site_test(void){
 U w[63]={0x3147584d,1,1,1,2000,100,8,300,600,2500,9000,200000,250000,500,7000,15000,200,20000,10000,300,200,500,8500,100,50,100,600,1000,0,0,1000};
#ifdef T3
 w[2]=3;w[28]=w[29]=w[31]=w[32]=1000;
#endif
 for(U i=0;i<5;i++){w[34+4*i]=10000;w[36+4*i]=10000;}
 w[60]=1;
 Installation t;
 for(U id=1;id<=30;id++){
  w[1]=id;
  for(U i=0;i<63;i++)put32(record+4*i,w[i]);
  seal();
  bool single=id==1||id==3||id==8||id==9||id==10||id==12||id==17||id==18||id==19||id==26;
  bool ok=load_site(fixture,&t);
  assert(ok==(single==(w[2]==1))&&!t.site.approved&&!valid_profile(&t.site));
  if(ok){
   assert(t.site.config.id==id&&t.site.config.installation==MONITOR);
   for(U i=0;i<2048;i++){record[i/8]^=1u<<(i%8);assert(!load_site(fixture,&t));record[i/8]^=1u<<(i%8);}
   for(U j=0;j<5;j++){
    U off=4*(33+4*j);
    put32(record+off,9999);seal();assert(!load_site(fixture,&t)&&!t.site.approved);
    put32(record+off,0);put32(record+off+4,1);seal();assert(!load_site(fixture,&t));
    put32(record+off+4,10000);seal();assert(load_site(fixture,&t)&&!t.site.approved);
   }
   put32(record+27*4,0);seal();assert(!load_site(fixture,&t));
   put32(record+27*4,1000);put32(record+36*4,0);seal();assert(!load_site(fixture,&t));
  }
 }
 assert(field_request(1,record)&&!field_read(&(Field){0},0,1,record,8));
 assert(!field_status(&(Field){0},(FieldConfig){0},0).path);
 puts("PASS 30 phase checks, record corruption, invalid gains and both calibration endpoints, all inhibited");
}
