#include "runtime.c"
#include "meter.h"
#include "field.h"
#include <assert.h>
#include <stdio.h>
static void seal(uint8_t *b){
 uint16_t c=rtu_crc(b,7);b[7]=c;b[8]=c>>8;
}
static void fields(void){
 Field f={0};FieldConfig c={500,400,40,4000,3000,20,1};
 uint8_t b[25]={2,4,20};
 U w[]={0x4d01,65535,63,22,600,300,2600,1000,30,50};
 for(unsigned i=0;i<10;i++){b[3+2*i]=w[i]>>8;b[4+2*i]=w[i];}
 uint16_t crc=rtu_crc(b,23);b[23]=crc;b[24]=crc>>8;
 assert(field_read(&f,10,2,b,25));
 FieldStatus y=field_status(&f,c,100);
 assert(y.advice&&y.path&&(y.alerts&19)==19);
#ifdef S1
 assert(y.alerts&CAPACITOR);
#else
 assert(!(y.valid&CAPACITOR));
#endif
 c.zone=2;assert(!field_status(&f,c,100).path);
 f.flags=30;assert(!field_status(&f,c,100).path);
 assert(!field_status(&f,c,960).valid);
 assert(!field_read(&f,900,2,b,25)&&!f.valid);
 b[5]=b[6]=0;b[10]=10;
 crc=rtu_crc(b,23);b[23]=crc;b[24]=crc>>8;
 assert(field_read(&f,1000,2,b,25)&&!(f.valid&SAND)&&field_status(&f,c,1050).path);
 b[24]^=1;assert(!field_read(&f,1100,2,b,25)&&!field_status(&f,c,1100).path);
 assert(field_request(2,b)&&b[5]==10&&!rtu_crc(b,8));
 puts("PASS six gateway functions, zone A/B, stuck valves, stale frame, serial wrap and sand specificity");
}
int main(void){
 fields();
 uint8_t b[9]={1,4,4,0x3f,0xc0};uint64_t e;uint32_t ratio;
 seal(b);assert(import_mWh(1,b,9,&e)&&e==1500000);
 assert(!import_mWh(2,b,9,&e)&&!import_mWh(1,b,8,&e));
 b[8]^=1;assert(!import_mWh(1,b,9,&e));
 b[3]=0x7f;seal(b);assert(!import_mWh(1,b,9,&e));
 b[3]=0xbf;seal(b);assert(!import_mWh(1,b,9,&e));
 b[3]=b[4]=0;seal(b);assert(import_mWh(1,b,9,&e)&&!e);
 assert(!energy_request(0,b)&&!energy_request(248,b)&&energy_request(1,b));
 assert(b[1]==4&&b[3]==72&&b[5]==2&&!rtu_crc(b,8));
 Meter m={0};
 energy_point(&m,10,5000,0,0,true);
 energy_point(&m,1010,6000,6000000,0,true);
 assert(specific_energy(&m,1010,&ratio)&&ratio==1000);
 assert(!specific_energy(&m,3511,&ratio));
 energy_point(&m,2010,7000,6000000,0,true);
 assert(!specific_energy(&m,2010,&ratio));
 energy_point(&m,3010,100,7000000,0,true);
 assert(m.resets==1&&!m.paired);
 energy_point(&m,4010,105,7000010,1,true);assert(!m.paired);
 energy_point(&m,8010,110,7000100,1,true);assert(!m.paired);
 energy_point(&m,9010,120,7000200,1,false);assert(!m.baseline);
 assert(m.matchedMWh==1000&&m.matchedWater==6000000);
 puts("PASS SDM import kWh, CRC, invalid station, signed/NaN, reset, zero water, stale, matched intervals and gap isolation");
}
