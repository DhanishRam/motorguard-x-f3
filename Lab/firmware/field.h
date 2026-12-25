/* F1 optional field gateway contract. FC04 0x0100, ten registers.
   Values are qualified by the gateway. Stale position feedback never permits flow. */
enum { LOOP=1, VIBRATION=2, CAPACITOR=4, WEATHER=8, SAND=16, ZONES=32 };
typedef struct {
 U stamp,serial,valid,flags,speed,cap,moisture,rain,sand,sourceAge;
 bool seen;
} Field;
typedef struct {U speed,nominal,tolerance,soil,rain,sand,zone;} FieldConfig;
typedef struct {U valid,alerts;bool path,advice;} FieldStatus;
static bool field_request(U addr,uint8_t b[8]){
 if(!addr||addr>247||!b)return false;
 b[0]=addr;b[1]=4;b[2]=1;b[3]=0;b[4]=0;b[5]=10;
 uint16_t crc=rtu_crc(b,6);b[6]=crc;b[7]=crc>>8;
 return true;
}
static bool field_read(Field *f,U now,U addr,const uint8_t *b,U len){
 f->valid=0;
 if(!b||!addr||addr>247||len!=25||b[0]!=addr||b[1]!=4||b[2]!=20||rtu_crc(b,len))return false;
 U w[10];for(int i=0;i<10;i++)w[i]=(U)b[3+2*i]*256+b[4+2*i];
 uint16_t distance=(uint16_t)(w[1]-f->serial);
 if(w[0]!=0x4d01||(w[2]&~63u)||(w[3]&~31u)||w[9]>=1000||
    (f->seen&&(!distance||distance>=32768)))return false;
 if(w[6]>10000||w[7]>10000)w[2]&=~WEATHER;
 if(!(w[3]&16))w[2]&=~SAND;
#ifdef T3
 w[2]&=~CAPACITOR;
#endif
 *f=(Field){now,w[1],w[2],w[3],w[4],w[5],w[6],w[7],w[8],w[9],true};
 return true;
}
static FieldStatus field_status(const Field *f,FieldConfig c,U now){
 FieldStatus y={0};
 if(!f->seen||f->sourceAge>=1000||now-f->stamp>=1000-f->sourceAge)return y;
 y.valid=f->valid;
 if(!c.speed)y.valid&=~VIBRATION;
 if(!c.nominal||c.tolerance>=c.nominal)y.valid&=~CAPACITOR;
 if(!c.sand)y.valid&=~SAND;
 if(!c.soil||!c.rain||c.soil>10000||c.rain>10000)y.valid&=~WEATHER;
 if((y.valid&LOOP)&&!(f->flags&1))y.alerts|=LOOP;
 if((y.valid&VIBRATION)&&f->speed>c.speed)y.alerts|=VIBRATION;
 if((y.valid&CAPACITOR)&&(f->cap>c.nominal?f->cap-c.nominal:c.nominal-f->cap)>c.tolerance)y.alerts|=CAPACITOR;
 if((y.valid&SAND)&&f->sand>c.sand)y.alerts|=SAND;
 y.advice=(y.valid&WEATHER)&&f->moisture<c.soil&&f->rain<c.rain;
 y.path=(y.valid&ZONES)&&(c.zone==1||c.zone==2)&&(f->flags&2)&&((f->flags>>2)&3)==c.zone;
 return y;
}
