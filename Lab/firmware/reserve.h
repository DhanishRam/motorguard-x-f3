/* RX diagnostic UI only. No cell/charger commands, no change to alarm delivery. */
typedef struct {uint32_t activity,stamp;unsigned level,good,keys;bool valid,dim;} Reserve;
enum { NORMAL_BUDGET, LOW_BUDGET, CRITICAL_BUDGET, UNKNOWN_BUDGET };
static void reserve_sample(Reserve *r,Battery b,uint32_t now){
 if(!b.valid||b.percent>100||!b.mv){r->valid=false;r->good=0;return;}
 bool continuous=r->valid&&now-r->stamp<12000u;
 uint32_t elapsed=now-r->stamp;
 r->valid=true;r->stamp=now;
 unsigned goal=b.percent<=8?CRITICAL_BUDGET:b.percent<=20?LOW_BUDGET:NORMAL_BUDGET;
 if(!continuous){r->good=0;if(goal>r->level)r->level=goal;return;}
 if(goal>=r->level){r->level=goal;r->good=0;return;}
 if(b.percent<(r->level==CRITICAL_BUDGET?13:25)){r->good=0;return;}
 if(elapsed>=4000u && ++r->good>=3){r->level--;r->good=0;}
}
static unsigned reserve_state(const Reserve *r,uint32_t now){
 return r->valid&&now-r->stamp<12000u?r->level:UNKNOWN_BUDGET;
}
/* Rising edges prevent a wedged switch retaining full brightness forever. */
static unsigned reserve_update(Reserve *r,uint32_t now,unsigned keys,bool alarm){
 const uint32_t delay[]={15000,10000,8000,15000};
 if((keys&~r->keys)||alarm)r->activity=now;
 r->keys=keys;
 bool target=!alarm&&now-r->activity>=delay[reserve_state(r,now)];
 if(target==r->dim)return 0;
 r->dim=target;
 return target?12:95;
}
