/* SIM7600 read-only diagnostics. Registration is distinct from a data session. */
typedef struct {
 char line[100];unsigned length,probe,waitAt,delay,failures;
 unsigned consecutive;
 bool waiting,field,sim,registered,discard;
 int rssi;
} Radio;
static bool same(const char *a,const char *b){
 while(*a&&*a==*b){a++;b++;}
 return *a==*b;
}
static const char *prefix(const char *a,const char *b){
 while(*b)if(*a++!=*b++)return NULL;
 while(*a==' ')a++;
 return a;
}
static int number_field(const char **s){
 int x=0,n=0;
 while(**s>='0'&&**s<='9'){
  if(++n>2)return -1;
  x=x*10+*(*s)++-'0';
 }
 return n?x:-1;
}
static void radio_fail(Radio *r,unsigned now){
 r->failures++;r->registered=r->sim=r->waiting=r->field=false;
 r->rssi=-1;r->probe=0;r->length=0;r->waitAt=now;if(r->consecutive<7)r->consecutive++;
 r->delay=3000u<<(r->consecutive-1); /* 3..192 s, registration resets */
 
}
static const char *radio_poll(Radio *r,unsigned now){
 if(r->waiting&&now-r->waitAt>=2500)radio_fail(r,now);
 if(r->waiting||now-r->waitAt<r->delay)return NULL;
 r->length=0;r->waiting=true;r->field=false;r->waitAt=now;
 return modem_probe(r->probe);
}
static void radio_line(Radio *r,unsigned now){
 const char *s=r->line,*a;
 if(same(s,"ERROR")||prefix(s,"+CME ERROR:")||same(s,"RDY")||same(s,"NORMAL POWER DOWN")){
  radio_fail(r,now);return;
 }
 if((a=prefix(s,"+CEREG:"))){
  int n=number_field(&a);
  if(*a!=','||n<0||n>5||r->probe!=4||!r->waiting){
   if(n!=1&&n!=5)r->registered=false;
   return;
  }
  a++;int stat=number_field(&a);
  if((*a&&*a!=',')||stat<0||stat>5){radio_fail(r,now);return;}
  r->field=(stat==1||stat==5);if(!r->field)r->registered=false;
 }
 if(!r->waiting)return;
 if(r->probe==2&&prefix(s,"+CPIN:")){
  if(!same(s,"+CPIN: READY")){radio_fail(r,now);return;}
  r->field=true;
 }
 if(r->probe==3&&(a=prefix(s,"+CSQ:"))){
  int signal=number_field(&a);
  if(*a!=','||signal<0||(signal>31&&signal!=99)){radio_fail(r,now);return;}
  a++;int ber=number_field(&a);
  if(*a||ber<0||(ber>7&&ber!=99)){radio_fail(r,now);return;}
  r->rssi=signal==99?-1:signal;r->field=true;
 }
 if(!same(s,"OK"))return;
 if(r->probe>=2&&!r->field){radio_fail(r,now);return;}
 if(r->probe==2)r->sim=true;
 r->waiting=false;r->delay=100;r->waitAt=now;
 if(r->probe==4){r->registered=r->sim;r->consecutive=0;r->delay=10000;r->probe=2;}
 else r->probe++;
}
static void radio_byte(Radio *r,unsigned now,uint8_t ch){
 if(ch=='\r'||ch=='\n'){
  if(!r->discard&&r->length){r->line[r->length]=0;radio_line(r,now);}
  r->discard=false;r->length=0;return;
 }
 if(r->discard)return;
 if(ch<32||ch>126||r->length+1>=sizeof(r->line)){
  radio_fail(r,now);r->discard=true;return;
 }
 r->line[r->length++]=(char)ch;
}
