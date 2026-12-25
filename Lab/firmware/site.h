/* Little endian diagnostic record, slot at EEPROM 0x100. No approval bit. */
typedef struct { Profile site;FieldConfig field;U microUnitsPerCount[6]; } Installation;
static bool load_site(Transfer io,Installation *out){
 static const uint8_t phases[31]={0,1,3,1,3,3,3,3,1,1,1,3,1,3,3,3,3,1,1,1,3,3,3,3,3,3,1,3,3,3,3};
#ifdef T3
 const U ph=3;
#else
 const U ph=1;
#endif
 *out=(Installation){0};
 uint8_t b[256];
 for(U i=0;i<256;i+=64)if(!io(256+i,b+i,64,false))return false;
 if(rtu_crc(b,256)||take32(b)!=0x3147584d)return false;
 U w[63];
 for(U i=0;i<63;i++)w[i]=take32(b+i*4);
 if(!w[1]||w[1]>30||phases[w[1]]!=ph||w[2]!=ph||w[3]>1||w[61]||w[62]||b[252]||b[253])return false;
 Installation t={0};
 Profile *p=&t.site;
 *p=(Profile){.config={w[1],MONITOR,w[3]?31:27,w[4],w[5],w[6],w[7],w[8],w[9],w[10]},
  .tankMode=w[3],.approved=true,.voltageMin=w[11],.voltageMax=w[12],.currentOn=w[13],
  .currentMax=w[14],.currentStall=w[15],.startingMs=w[16],.maxSpread=w[17],.maxRun=w[18],
  .maxAge=w[19],.maxGap=w[20],.drainLimit=w[21],.hot=w[22],.sourceMin=w[23],
  .flowMin=w[24],.pressureMin=w[25],.pressureMax=w[26]};
 if(!valid_profile(p)||w[4]>60000||w[5]>86400000||w[21]>w[18]||w[12]>1000000||w[15]>1000000||w[17]>1000000)return false;
 for(U i=0;i<6;i++){
  U g=w[27+i];
  if(i%3<ph?(!g||g>100000000):g!=0)return false;
  t.microUnitsPerCount[i]=g;
 }
 for(U i=0;i<5;i++){
  U *a=w+33+4*i;
  if(!a[3]||a[3]>20000||a[2]>32767-a[3]||(int)a[0]<-100000||(int)a[1]>100000||(int)a[0]>=(int)a[1])return false;
  p->loop[i]=(Calibration){a[0],a[1],a[2],a[3],true,true};
 }
 if(p->loop[0].low>p->hot||p->loop[1].low>p->sourceMin||p->loop[3].low>p->flowMin||
 p->loop[4].low>p->pressureMin||p->loop[0].high<p->hot||p->loop[1].high<p->sourceMin||p->loop[3].high<p->flowMin||
 p->loop[4].high<p->pressureMax||(p->tankMode&&(p->loop[2].low>0||p->loop[2].high<10000)))return false;
 t.field=(FieldConfig){w[53],w[54],w[55],w[56],w[57],w[58],w[59]};
 if(w[59]>2||w[60]!=1||(ph==3&&w[54])||w[56]>10000||w[57]>10000)return false;
 p->approved=false; /* Structural validity never grants authority. */
 *out=t;return true;
}
