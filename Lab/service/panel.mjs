import {guidance} from './farmer.mjs';
// F1 host-only simulation. No hardware, network or actuator access here.
// Controller time is monotonic milliseconds. Wall timestamps are for retained records.
import {acquire} from './sampling.mjs';
import {fixture} from './modules.mjs';
export const channels = ['temperature','source','tank','flow','pressure'];
const spans = [120, 50, 100, 1000, 10];
const qualities = ['unused','uncalibrated','stale','below','above','good'];
export const permissions = ['monitor','tripOnly','full'];
export const faults = ['normal','hot','dry','noFlow','pressureLow','pressureHigh','overload',
  'supplyLow','supplyHigh','stall','consentStale','currentMissing','currentStale','currentClip','bypassLive','proofLost','partialCurrent','auxStale','phaseLoss','sequence','imbalance','failedStart','stuck','feedback','protection','watchdog'];
export const diagnostics = ['absent','healthy','tamper','cable','vibration','capacitor','sand','adviceStale'];
export const valves = ['absent','open','openB','stuckValve','noPath','lostValve'];
export const units = ['run','min','L'];
export const MAX_SECONDS = 600;
export function validTarget({unit,target}) {
  return Number.isSafeInteger(target) && ((unit==='run' && target===0) ||
    (unit==='min' && target>=1 && target<=MAX_SECONDS/60) ||
    (unit==='L' && target>=1 && target<=100000));
}
const CT_RECHECK=131072;
const command = {local:1,arm:2,localStop:3,reset:4,start:5,stop:6,beat:7};
const causes = {1:'supplyLow',2:'overload',4:'stall',8:'hot',16:'dry',32:'noFlow',
  64:'pressureFault',128:'contact',256:'phaseLoss',512:'sequence',1024:'imbalance',
  2048:'sensor',4096:'interlock',8192:'valve',16384:'watchdog',32768:'limit'};
const byBit = bits => Object.keys(causes).find(b => bits & b);
const blank = () => ({unit:'run',target:0});
export class Panel {
  constructor(id,kind,fw,stored={},now=0,save=()=>{}) {
    Object.assign(this,{id,kind,fw,save,now,seq:0,bits:0,power:true,backup:true,loss:false,
      tank:55,flow:120,issue:'normal',meter:'absent',diag:'absent',valve:'absent',
      quality:channels.map(()=> 'good'),run:false,external:false,actual:false,aux:false,previousFlow:null,
      holdUntil:now+2000,stopUntil:0,coast:0,expectedCoastMs:500,energy:0,priorEnergy:null,epoch:0});
    this.r={mode:kind==='S1'?'direct':'fill',access:'full',permit:true,zone:false,branch:'zoneA',starts:[],
      trip:0,first:null,events:[],hours:0,litres:0,energy:0,paired:0,gaps:0,cuts:0,
      failed:0,last:null,active:null,serviceAt:1,epoch:0,...stored};
    if(this.r.active){
      this.r.last={...this.r.active,reason:'reboot',complete:false};
      this.r.active=null;
      this.r.gaps++;
    }
    this.epoch=++this.r.epoch;
    fw.restore(this.r.trip);
    this.note('boot');
    this.tick(now);
  }
  note(code,detail=''){
    this.r.events.unshift({at:Date.now(),code,detail});
    this.r.events.length=Math.min(64,this.r.events.length);
    this.dirty=true;
  }
  get online(){return !this.loss && (this.power || this.backup)}
  get alarm(){return !this.power?'outage':this.r.first}
  get eligible(){
    return this.power && this.r.permit && this.remoteOk && this.r.access==='full' && !this.r.trip &&
      !this.r.active && !(this.bits & 8) && !!(this.bits & 4) &&
      (this.r.mode==='direct' || this.values?.[2]?.q==='good' && this.values[2].v<90) && this.r.starts.length<8 &&
      this.now>=this.holdUntil;
  }
  // The only entry point for local simulator controls. Service commands never enter here.
  apply(now,op,value,index) {
    const r=this.r;
    if(op==='ctTest'){
      // Simulation only. Apply two synthetic signals with the motor off.
      this.tick(now);
      if(!(r.trip&CT_RECHECK)||!this.feedbackValid||this.currentPresent||!this.power||this.run||this.aux||this.actual||this.external)return 'blocked';
      for(const level of [0,8]){
        const a=[level,this.issue==='partialCurrent'?0:level,level];
        const result=acquire(this.fw,400,[400,400,400],a);
        if(result.bad||result.is.some(v=>!Number.isFinite(v)||Math.abs(v-level)>0.1))return 'blocked';
      }
      this.tick(now,'ctTest');
      if(r.trip&CT_RECHECK)return 'blocked';
      this.note('ctTest');this.save(r);
      return 'changed';
    }
    if(['local','arm','localStop','reset'].includes(op)){
      if(op!=='reset' && r.access!=='full')return 'blocked';
      this.tick(now,op);
      if(op==='local')return this.run && this.bits>>5===1?'accepted':'blocked';
      if(op==='arm')return this.bits&8?'armed':'blocked';
      if(op==='reset')return r.trip || !(this.bits&4) || !this.power?'blocked':'reset';
      return 'localStop';
    }
    if(op==='mode'||op==='access'||op==='zone'||op==='branch'){
      if(!this.power || !(this.bits&4) || this.bits&8 || r.active) return 'blocked';
      if(op==='mode' && !['direct','fill'].includes(value))return 'invalid';
      if(op==='access' && !permissions.includes(value))return 'invalid';
      if(op==='zone' && typeof value!=='boolean')return 'invalid';
      if(op==='branch' && !['zoneA','zoneB'].includes(value))return 'invalid';
      r[op]=value;
    } else if(op==='external' && typeof value==='boolean'){
      // Measured input from an independent simulated starter, never a RUN request.
      if(r.access==='full' || !this.power)return 'blocked';
      this.external=value;
    } else if(op==='power' && typeof value==='boolean'){
      if(this.power===value)return 'unchanged';
      if(!value) {this.external=false;r.cuts++;this.note(this.backup?'outage':'unreported')}
      else {this.note('restored');this.epoch=++r.epoch;this.holdUntil=now+2000}
      this.power=value;
    } else if(op==='reboot'){
      this.epoch=++r.epoch;
      this.holdUntil=now+2000;
      this.note('reboot');
    } else if(op==='quality' && Number.isInteger(index) && index>=0 && index<5 &&
              [...qualities.slice(1),'missing'].includes(value))this.quality[index]=value;
    else if(op==='tank' && Number.isFinite(value) && value>=0 && value<=100)this.tank=value;
    else if(op==='flow' && Number.isFinite(value) && value>=1 && value<=1000)this.flow=value;
    else if(op==='issue' && faults.includes(value))this.issue=value;
    else if(op==='meter' && ['absent','connected','gap','meterReset'].includes(value)){
      if(value==='meterReset'){this.energy=0;this.priorEnergy=null;this.meter='connected'}
      else this.meter=value;
    } else if(op==='diag' && diagnostics.includes(value) &&
          !(value==='capacitor' && this.kind!=='S1'))this.diag=value;
    else if(op==='valve' && valves.includes(value))this.valve=value;
    else if(['loss','backup','permit'].includes(op) && typeof value==='boolean'){
      if(op==='permit')r.permit=value;
      else this[op]=value;
    } else if(op==='service' && !r.active && this.power){
      r.serviceAt=r.hours+1;
    } else return 'invalid';
    if(op!=='power' && op!=='reboot')this.note(op,op==='quality'?channels[index]+' '+value:String(value));
    this.tick(now,op==='reboot'?'reboot':'');
    return 'changed';
  }
  read(now,dt){
    const issue=this.issue, three=this.kind==='T3', r=this.r;
    const motor=this.power && ((this.run && issue!=='failedStart') ||
      (r.access!=='full' && this.external) || (this.actual && issue==='stuck'));
    this.actual=motor;
    this.aux=issue==='feedback'?!motor:motor;
    const wet=this.power && (motor || now<this.coast);
    const flow=wet && issue!=='noFlow'?this.flow:0;
    // The coast end is known only in this synthetic fixture. Clip the interval
    // at that boundary instead of counting the entire gap until the next poll.
    const flowMs=r.active?.reason && this.coast && !motor ?
      Math.max(0,Math.min(dt,this.coast-(now-dt))) : dt;
    if(r.mode==='fill' && this.previousFlow>0)
      this.tank=Math.min(100,this.tank+this.previousFlow*flowMs/600000); // 1000 L synthetic tank
    const raw=[issue==='hot'?96:43,issue==='dry'?0.3:12.4,this.tank,flow,
      issue==='pressureHigh'?8:issue==='pressureLow'?0.1:wet?2.8:0];
    this.values=raw.map((v,i)=>{
      const q=i===2 && r.mode==='direct'?'unused':this.quality[i];
      const age=q==='stale'?2400:8*(4-i);
      const count=q==='above'?16001:q==='below'?3199:Math.round(3200+12800*v/spans[i]);
      const reading=this.fw.sample(count,spans[i]*100,age,q==='unused'?0:q==='uncalibrated'?1:2);
      if(q==='missing')return {q,age:null,v:null};
      return {q:reading<0?qualities[-1-reading]:'good',age,v:reading<0?null:reading/100};
    });
    const nominal=three?400:230;
    this.remoteOk=this.fw.supervision(r.permit?24000:0,issue==='consentStale'?250:16,1)===1;
    this.upsOk=this.fw.supervision(this.backup?24000:0,8,1)===1;
    this.tamperOk=this.fw.supervision(['tamper','cable'].includes(this.diag)?0:24000,0,1)===1;
    this.volts=Array(three?3:1).fill(this.power?nominal*(issue==='supplyLow'?0.65:issue==='supplyHigh'?1.25:1):0);
    this.amps=this.volts.map(v=>v && motor?(issue==='stall'?46:issue==='overload'?26:8):0);
    if(three && issue==='phaseLoss'){this.volts[1]=0;this.amps[1]=0}
    if(three && issue==='imbalance')this.volts[2]*=0.8;
    if(three && issue==='partialCurrent')this.amps[1]=0;
    if(issue==='bypassLive'){this.amps.fill(0);this.aux=false;}
    if(issue==='currentClip')this.amps[0]=90;
    const reading=acquire(this.fw,nominal,this.volts,this.amps,issue==='sequence');
    this.volts=reading.vs;this.amps=reading.is;
    // Fixture only. Null means unavailable, which cannot prove zero current.
    if(issue==='currentMissing'||issue==='currentStale')this.amps[three?1:0]=null;
    let valid=0,carrying=0;
    for(let i=0;i<this.amps.length;i++){
      const a=this.amps[i];
      if(Number.isFinite(a)&&a>=0){valid|=1<<i;if(a>0.5)carrying|=1<<i}
    }
    const evidence=this.fw.current_state(valid,carrying,issue==='auxStale'?0:1);
    this.feedbackValid=evidence>=0&&!reading.bad;
    this.currentPresent=evidence===1;
    this.feedbackProblem=this.feedbackValid?null:issue==='auxStale'?'auxStale':
      this.amps.some(a=>a===null)?'currentMissing':evidence<0?'partialCurrent':'sensor';
    const [temperature,source,,water,pressure]=this.values.map(s=>s.v);
    const invalid=this.values.reduce((m,s,i)=>s.q==='good'||s.q==='unused'?m:m|(1<<i),0);
    let f=0;
    if(this.volts.some(v=>v<nominal*.85 || v>nominal*1.15))f|=1;
    if(!this.feedbackValid)f|=2048;
    if(this.feedbackProblem==='partialCurrent' && !(f&256) && !this.volts.includes(0))f|=CT_RECHECK;
    if(this.amps.some(a=>a>40))f|=4;
    else if(this.amps.some(a=>a>18))f|=2;
    if(temperature>85)f|=8;
    if(source!==null && source<1)f|=16;
    if(water!==null && water<0.5)f|=32;
    if(pressure!==null && pressure<0.5)f|=65536;
    if(pressure!==null && pressure>6)f|=64;
    if(three && this.volts.includes(0))f|=256;
    if(three && this.power && !(f&256) && !reading.bad && reading.order!==1)f|=512;
    if(three && Math.max(...this.volts)-Math.min(...this.volts)>nominal*.1)f|=1024;
    // Synthetic downstream detector. Neither observation exists on the F3 board.
    const loadSide=issue==='proofLost'?null:issue==='bypassLive'?nominal:0;
    if(issue==='protection'||loadSide!==0)f|=4096;
    this.optional=fixture(this,now);
    if(r.zone && !this.optional.path)f|=8192;
    if(issue==='watchdog' || dt>=1500 && (this.run || this.previousMotor || r.active))f|=16384;
    if(three && f&256)f&=~1;
    else if(three && f&1024)f&=~1;
    return {water,invalid,f,flowMs};
  }
  integrate(dt,water,flowMs){
    const r=this.r, job=r.active;
    const interval=this.previousFlow!==null && water!==null && dt<1500;
    const litres=interval?this.previousFlow*flowMs/60000:0;
    const powered=this.previousMotor;
    const kWh=powered?2.5*dt/3600000:0;
    if(this.meter==='connected')this.energy+=kWh;
    // Pair deltas only across adjacent valid samples of both instruments.
    if(interval && this.meter==='connected' && this.priorEnergy!==null &&
       this.energy>=this.priorEnergy && this.power){
      r.energy+=this.energy-this.priorEnergy;
      r.paired+=litres;
    }
    this.priorEnergy=this.meter==='connected'?this.energy:null;
    if(this.previousConfirmed && dt<1500)r.hours+=dt/3600000;
    r.litres+=litres;
    if(job){
      if(!interval || !this.power){
        if(job.complete)r.gaps++;
        job.complete=false;
      }
      job.litres+=litres;
      if(job.reason)job.after+=litres;
      if(this.previousConfirmed)job.ms+=dt;
    }
    this.previousFlow=water;
    this.previousMotor=this.actual;
  }
  tick(now,op='',spec=blank()){
    if(!Number.isSafeInteger(now)||now<this.now)throw Error('invalid clock');
    const dt=now-this.now;
    this.now=now;
    const r=this.r, fw=this.fw, prev=this.run;
    const {water,invalid,f,flowMs}=this.read(now,dt);
    this.integrate(dt,water,flowMs);
    r.starts=r.starts.filter(t=>Date.now()-t<3600000);
    let job=r.active, reason='', faults=f;
    if(op==='start' && (!this.eligible||!validTarget(spec)))op='';
    if(op==='local' && (job || this.bits&8))op='';
    if(op==='arm' && (job || r.mode!=='fill'))op='';
    if(op==='localStop'){this.stopUntil=this.holdUntil=now+2000;this.note('localStop')}
    if(op==='stop'||op==='localStop')reason=op;
    if(op==='reboot')reason='reboot';
    if(!this.power)reason='outage';
    if(job && prev){
      if(job.ms>=MAX_SECONDS*1000 && !(job.unit==='min' && job.target===MAX_SECONDS/60))faults|=32768;
      if(job.unit==='min' && job.ms>=job.target*60000 || job.unit==='L' && job.litres>=job.target)
        reason ||= 'target';
      // Test fixture only. Never assume a physical shutoff delay without calibration.
      if(!reason && job.unit==='L' && job.complete && this.actual && this.aux &&
         water>0 && !faults && !invalid && job.litres+water*this.expectedCoastMs/60000>=job.target){
        reason='coastStop';
        if(!job.started){job.started=true;this.note('running')}
      }
      if(reason==='target'||reason==='coastStop')op='stop';
      if(r.mode==='fill' && this.values[2].v>=90)reason ||= 'fullTank';
    }
    const flags=(+this.power)|2|((now<this.stopUntil || (!prev && r.starts.length>=8))?4:0)|
      8|(this.remoteOk?16:0)|(r.mode==='fill'?32:0)|(this.currentPresent?64:0)|
      (this.aux?128:0)|(this.feedbackValid?256:0)|(op==='ctTest'?2048:0)|(permissions.indexOf(r.access)<<9);
    this.bits=fw.tick(now,this.id,this.epoch,++this.seq,command[op]||0,
      invalid,faults,Math.round((this.values[2].v??0)*100),flags,8000);
    this.run=!!(this.bits&1);
    const trip=fw.trip();
    if(trip && !r.trip){
      const bad=this.values.findIndex(v=>!['unused','good'].includes(v.q));
      r.first=trip&2048 && bad>=0 ? channels[bad] : causes[byBit(trip)] || 'interlock';
      if(r.first==='sensor' && this.feedbackProblem)r.first=this.feedbackProblem;
      if(r.first==='supplyLow' && this.volts.some(v=>v>(this.kind==='T3'?400:230)*1.15))r.first='supplyHigh';
      this.note('trip',r.first);
    }
    if(r.trip && !trip){r.first=null;this.note('reset')}
    if(r.trip!==trip)this.dirty=true;
    r.trip=trip;
    if(this.run && !prev){
      r.starts.push(Date.now());
      const source=['idle','local','auto','remote'][this.bits>>5];
      const target=source==='remote'?spec:blank();
      job=r.active={unit:target.unit,target:target.target,source,litres:0,ms:0,after:0,
        complete:true,reason:'',started:false};
      this.note('requested',source+' '+target.target+' '+target.unit);
    }
    if(job && this.bits&2 && !job.started){job.started=true;this.note('running')}
    if(prev && !this.run && job){
      job.reason=trip?r.first:reason || 'lease';
      if(!job.started)r.failed++;
      if(!this.power || reason==='reboot')job.complete=false;
      this.coast=this.actual && this.power ? now+500 : 0;
      this.holdUntil=Math.max(this.holdUntil,now+2000);
      this.note('dropped',job.reason);
    }
    if(job && job.reason && ((this.bits&4 && now>=this.coast && water===0) ||
        !this.power || reason==='reboot' || !this.actual && water===null)){
      if(!(this.bits&4))job.complete=false;
      r.last=job;
      r.active=null;
      this.note(this.bits&4?'stopped':'unknown',job.reason);
    }
    this.previousConfirmed=!!(this.bits&2);
    if(this.dirty || ((job || this.previousConfirmed) && now-(this.saved||0)>=1000)){
      this.save(r);this.dirty=false;this.saved=now;
    }
    return this.bits;
  }
  status(){
    const r=this.r;
    return {actions:guidance(this),epoch:this.epoch,bits:this.bits,alarm:this.alarm,trip:r.trip,eligible:this.eligible,
      values:this.power?this.values:null,volts:this.power?this.volts:null,amps:this.power?this.amps:null,
      mode:r.mode,access:r.access,feedbackValid:this.feedbackValid,permission:this.remoteOk,power:this.power,backup:this.upsOk,tamperOk:this.tamperOk,
      last:r.last,job:r.active,hours:r.hours,litres:r.litres,gaps:r.gaps,failed:r.failed,cuts:r.cuts,
      service:r.hours>=r.serviceAt,energy:r.energy,paired:r.paired,meter:this.meter,diag:this.diag,
      valve:this.valve,zone:r.zone,branch:r.branch,advice:this.optional.advice,tripOnly:!!this.fw.tripOnly(),events:r.events.slice(0,12)};
  }
}

