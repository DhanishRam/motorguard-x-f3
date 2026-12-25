/* SDM120 Modbus / SDM630 Modbus. Read import active energy only.
   The meter must use standard high-word-first IEEE 754 register order. */
typedef struct {
 uint64_t mWh,water,matchedMWh,matchedWater;
 uint32_t at,generation,gaps,resets;
 bool baseline,paired;
} Meter;
static bool energy_request(unsigned id,uint8_t frame[8]){
 if(!id||id>247||!frame)return false;
 frame[0]=id;frame[1]=4;frame[2]=0;frame[3]=0x48;frame[4]=0;frame[5]=2;
 uint16_t c=rtu_crc(frame,6);frame[6]=c;frame[7]=c>>8;
 return true;
}
static bool import_mWh(unsigned station,const uint8_t *b,unsigned n,uint64_t *result){
 if(!station||station>247||!result||!b||n!=9||b[0]!=station||b[1]!=4||b[2]!=4||rtu_crc(b,n))return false;
 uint32_t x=((uint32_t)b[3]<<24)|((uint32_t)b[4]<<16)|((uint32_t)b[5]<<8)|b[6];
 if(!x){*result=0;return true;}
 int exponent=(int)(x>>23)-150;
 if((x>>31)||exponent>6||exponent< -50)return false;
 uint64_t scaled=(uint64_t)((x&0x7fffffu)|0x800000u)*1000000u;
 if(exponent<0)*result=(scaled+(UINT64_C(1)<<(-exponent-1)))>>-exponent;
 else *result=scaled<<exponent;
 return true;
}
static void energy_gap(Meter *m){
 if(m->baseline)m->gaps++;
 m->baseline=m->paired=false;
}
static void energy_point(Meter *m,uint32_t now,uint64_t mWh,uint64_t water,uint32_t generation,bool flowValid){
 if(!flowValid){energy_gap(m);return;}
 m->paired=false;
 if(m->baseline){
  uint32_t dt=now-m->at;
  if(mWh<m->mWh||water<m->water){m->resets++;energy_gap(m);}
  else if(!dt||dt>2500||m->generation!=generation)energy_gap(m);
  else if(water>m->water){
   uint64_t de=mWh-m->mWh,dw=water-m->water;
   if(de<=UINT64_MAX-m->matchedMWh&&dw<=UINT64_MAX-m->matchedWater){
    m->matchedMWh+=de;m->matchedWater+=dw;m->paired=true;
   }else energy_gap(m);
  }
 }
 m->at=now;m->water=water;m->mWh=mWh;m->generation=generation;m->baseline=true;
}
/* Return thousandths of kWh per cubic metre, rounded. Never show stale ratios. */
static bool specific_energy(const Meter *m,uint32_t now,uint32_t *out){
 if(!out||!m->paired||!m->matchedWater||now-m->at>2500)return false;
 if(m->matchedMWh>(UINT64_MAX-m->matchedWater/2)/6000000)return false;
 uint64_t x=(m->matchedMWh*6000000+m->matchedWater/2)/m->matchedWater;
 if(x>UINT32_MAX)return false;
 *out=(uint32_t)x;return true;
}
