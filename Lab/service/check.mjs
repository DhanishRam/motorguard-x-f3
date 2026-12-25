import assert from 'node:assert/strict';
import {setTimeout as wait} from 'node:timers/promises';
import {lab,wasm} from './lab.mjs';
import {Panel,channels,validTarget} from './panel.mjs';
import {acquire} from './sampling.mjs';
import {assess,demoLimits} from './modules.mjs';
const fresh=(kind='S1',record={})=>{
 const p=new Panel(kind==='S1'?1:2,kind,wasm(kind),record);
 p.tick(1000);p.tick(2250);
 return p;
};
function advance(p,n,beat=false){
 for(let i=0;i<n;i++)p.tick(p.now+250,beat?'beat':'');
}
function set(p,k,v,index){return k==='stop'?p.tick(p.now,k):p.apply(p.now,k,v,index)}
function start(p,target=0,unit='run'){p.tick(p.now,'start',{target,unit});assert.ok(p.run)}
for(const [unit,target] of [['L',0],['min',11],['L',2.5],['run',1],['other',1],['min',NaN]])
 assert.ok(!validTarget({unit,target}));
for(const kind of ['S1','T3']){
 const p0=fresh(kind);start(p0);advance(p0,2);set(p0,'issue','consentStale');
 assert.ok(!p0.run&&!p0.eligible&&!p0.status().permission);
 const t=acquire(p0.fw,400,[400,400,400],[8,8,8],true);
 assert.equal(t.order,-1);
 assert.ok(acquire(p0.fw,230,[230],[80]).bad);
 console.log('PASS '+kind+' sampled RMS, reverse phase order fixture, clipping and stale consent');
 for(const q of ['missing','stale','below','above','uncalibrated']){
  for(const i of [0,1,2,3,4]){
   const p=fresh(kind);
   set(p,'mode','fill');
   assert.ok(p.values.every(v=>v.q==='good'));
   start(p);advance(p,2);set(p,'quality',q,i);
   assert.equal(p.values[i].q,q);
   assert.equal(p.r.first,channels[i]);assert.ok(!p.run);
   assert.equal(p.values.filter(v=>v.v!==null).length,4);
   assert.equal(set(p,'reset'),'blocked');
   set(p,'quality','good',i);advance(p,4);set(p,'reset');assert.equal(p.r.trip,0);
  }
 }
 const p=fresh(kind);
 set(p,'mode','direct');set(p,'quality','missing',2);
 assert.equal(p.values[2].q,'unused');
 set(p,'loss',true);set(p,'local');advance(p,20);assert.ok(p.bits&2);
 set(p,'localStop');p.tick(p.now,'start');assert.ok(!p.run);
 const restored=fresh(kind,structuredClone(p.r));
 assert.equal(restored.r.mode,'direct');assert.ok(!restored.run);
 console.log('PASS '+kind+' 5 simultaneous inputs × 5 fault types, local reset, unused tank, offline manual, Stop priority, restart');
}
for(const coast of [0,500])for(const flow of [12,120,600]){
 const p=fresh();p.expectedCoastMs=coast;set(p,'flow',flow);start(p,5,'L');
 advance(p,1,true);const calibrated=p.values[3].v;advance(p,129,true);
 const job=p.r.last;
 assert.equal(job.reason,coast?'coastStop':'target');
 if(coast)assert.ok(Math.abs(job.litres-5)<0.05 && !p.r.failed);
 assert.ok(Math.abs(job.litres-(job.ms+500)*calibrated/60000)<1e-8);
 assert.ok(Math.abs(job.after-calibrated/120)<1e-8);
 console.log('SIM '+coast+' ms compensation, '+flow+' L/min, 5 L target, '+job.litres.toFixed(3)+' L synthetic total, '+job.after.toFixed(3)+' L after request');
}
{
 for(const [estimate,litres] of [[250,5.5],[750,4.5]]){
   const p=fresh();p.expectedCoastMs=estimate;set(p,'flow',120);start(p,5,'L');advance(p,24,true);
   assert.equal(p.r.last.litres,litres);
   console.log('SIM 120 L/min with '+estimate+' ms estimated versus 500 ms actual coast delivers '+litres+' L');
 }
 const p=fresh();start(p,1,'min');
 assert.equal(p.bits&2,0);advance(p,240,true);assert.ok(p.run);
 advance(p,5,true);assert.equal(p.r.last.ms,60000);assert.equal(p.r.last.reason,'target');
 const q=fresh();set(q,'local');advance(q,2410);
 assert.equal(q.r.first,'limit');assert.ok(!q.run);
 const a=fresh();start(a,5,'min');advance(a,40);assert.equal(a.r.last.reason,'lease');
 const b=fresh();start(b,5,'min');advance(b,10);set(b,'stop');advance(b,4);assert.equal(b.r.last.reason,'stop');
 console.log('PASS confirmed timer, early stop, remote lease expiry and independent run ceiling');
}
{
 const p=fresh('T3');set(p,'arm');set(p,'tank',24);advance(p,4);assert.ok(p.run);
 set(p,'loss',true);advance(p,40);assert.ok(p.run);set(p,'tank',91);advance(p,10);
 assert.ok(!p.run && p.bits&8);set(p,'tank',20);assert.ok(p.run);
 set(p,'issue','hot');assert.equal(p.r.first,'hot');set(p,'issue','dry');assert.equal(p.r.first,'hot');
 set(p,'issue','normal');advance(p,4);set(p,'reset');assert.ok(!p.run && !(p.bits&8));
 set(p,'arm');advance(p,8);assert.ok(!p.run);set(p,'tank',50);set(p,'tank',24);assert.ok(p.run);
 console.log('PASS independent tank cycle, hysteresis, retained first fault and fresh demand after reset');
}
for(const [issue,reason] of [['failedStart','contact'],['feedback','contact'],['dry','dry'],['hot','hot'],
 ['phaseLoss','phaseLoss'],['sequence','sequence'],['imbalance','imbalance'],['noFlow','noFlow'],
 ['pressureLow','pressureFault'],['pressureHigh','pressureFault'],['supplyLow','supplyLow'],['supplyHigh','supplyHigh'],['stall','stall'],
 ['protection','interlock'],['watchdog','watchdog'],['overload','overload']]){
 const p=fresh('T3');start(p,2,'min');set(p,'issue',issue);advance(p,28,true);
 assert.equal(p.r.first,reason,issue);assert.ok(!p.run);
 if(issue==='failedStart')assert.equal(p.r.failed,1);
}
{
 const p=fresh();start(p);advance(p,4);set(p,'issue','stuck');set(p,'stop');advance(p,15);
 assert.equal(p.r.first,'contact');assert.equal(p.bits&4,0);
 const q=fresh();start(q);advance(q,2);q.tick(q.now+2000);assert.equal(q.r.first,'watchdog');
 for(const access of ['monitor','tripOnly']){
  const x=fresh();set(x,'access',access);set(x,'local');assert.ok(!x.run);
  set(x,'issue','hot');assert.equal(x.status().tripOnly,access==='tripOnly');
 }
 console.log('PASS failed start, stuck feedback, power/phase/supply/water faults, watchdog and installation permissions');
}
{
 const p=fresh();start(p,200,'L');advance(p,5);set(p,'quality','missing',3);advance(p,5);
 assert.equal(p.r.last.complete,false);assert.equal(p.r.gaps,1);
 const q=fresh();start(q,4,'min');advance(q,3);set(q,'loss',true);set(q,'power',false);
 assert.ok(!q.online && !q.run);set(q,'loss',false);assert.equal(q.status().alarm,'outage');
 set(q,'backup',false);assert.ok(!q.online);set(q,'power',true);advance(q,12);assert.ok(!q.run);
 assert.ok(q.r.events.some(e=>e.code==='restored'));assert.equal(q.r.cuts,1);
 start(q);advance(q,4);set(q,'reboot');advance(q,10);assert.ok(!q.run);assert.equal(q.r.last.reason,'reboot');
 console.log('PASS missing volume samples, power cut, depleted backup, delayed reporting, restore and reboot');
}
{
 const p=fresh();set(p,'meter','connected');start(p);advance(p,12);
 assert.ok(p.r.paired>0 && p.r.energy>0);set(p,'meter','gap');const kwh=p.r.energy;
 advance(p,8);assert.equal(p.r.energy,kwh);assert.ok(p.run);
 set(p,'meter','meterReset');advance(p,3);assert.ok(p.r.energy>kwh);
 for(const x of ['tamper','cable','vibration','capacitor','sand','adviceStale']){set(p,'diag',x);assert.ok(p.run)}
  const z=fresh();set(z,'branch','zoneB');set(z,'valve','openB');set(z,'zone',true);start(z);
  assert.equal(set(z,'branch','zoneA'),'blocked');set(z,'valve','open');assert.ok(!z.run && z.r.first==='valve');
  const m={stamp:0,selected:'zoneB',zoneA:false,zoneB:true,valveLink:true,speedRms:7,microfarads:28,
    rain:10,soil:30,kWh:15,sandMgL:25,sandSpecific:true,loopClosed:false};
  const ok=assess('S1',m,0,demoLimits),stale=assess('T3',m,1000,demoLimits);
  assert.ok(ok.path && ok.vibration && ok.capacitor && ok.advice.review && ok.sand && ok.tamper && ok.meter===15);
  assert.ok(!stale.path && stale.advice===null && stale.meter===null && stale.sand===null);
  for(const kind of ['S1','T3']){
   const missing=assess(kind,{stamp:0},0,demoLimits);
   assert.deepEqual(missing,{meter:null,tamper:null,vibration:null,capacitor:null,advice:null,sand:null,path:false});
   for(const age of [-1,1000,Infinity,NaN])assert.deepEqual(assess(kind,m,age,demoLimits),missing);
  }
  console.log('PASS all seven optional inputs missing, future, stale and invalid time on both panels');
  const other=assess('T3',{...m,sandSpecific:false},0,demoLimits);
  assert.equal(other.sand,null);assert.equal(other.capacitor,null);
  console.log('PASS decoded options, stale suppression, S1 capacitor scope, sand specificity, zone B and wrong route');
  for(const v of ['noPath','lostValve','stuckValve']){
   const q=fresh();set(q,'valve','open');set(q,'zone',true);start(q);set(q,'valve',v);
   assert.equal(q.r.first,'valve');assert.ok(!q.run);
 }
 console.log('PASS matched energy/water intervals, meter gaps/reset, optional diagnostics and valve interlock');
}
for(const n of [4,10,30,64]){
 const rx=wasm('RX'),all=Array.from({length:n},(_,i)=>new Panel(i+1,i%2?'S1':'T3',wasm(i%2?'S1':'T3')));
 for(let j=1;j<=40;j++)for(const p of all){
  p.tick(j*250);
  assert.ok(rx.update(p.id,j,p.id===n?1:0,p.bits));
 }
 assert.equal(rx.alert(),n);assert.equal(rx.update(n,40,1,0),0);
 console.log('PASS '+n+' simulated panel models × 40 RX sweeps, duplicate rejected (in process)');
}
const app=await lab();
try{
 assert.equal(app.protocol,'TLSv1.3');
 await assert.rejects(app.connect('unpaired',()=>{}));
 await wait(2300);
 const packet=app.packet('S1','start',{unit:'L',target:100});
 assert.equal(await app.send(packet),'ACCEPTED');
 assert.equal(await app.send(packet),'REPLAY');
 assert.equal(await app.command('S1','beat',{unit:'L',target:200}),'DENIED');
 assert.equal(await app.send({...app.packet('S1','start'),pump:'T3'}),'OFFLINE');
 assert.equal(await app.send({...app.packet('S1','start'),operator:'RX02'}),'DENIED');
 assert.equal(await app.send({...app.packet('T3','start'),issued:Date.now()-3000}),'EXPIRED');
 assert.equal(await app.send({...app.packet('T3','start'),epoch:0}),'DENIED');
 assert.equal(await app.command('S1','stop'),'ACCEPTED');
 app.acl.delete('S1');assert.equal(await app.command('S1','start'),'DENIED');
 app.connected=false;assert.equal(await app.command('T3','start'),'OFFLINE');
 assert.ok(!app.peers.T3.run);
 console.log('PASS TLS 1.3, unpaired identity, replay, altered renewal, wrong pump/operator, expiry, stale epoch, revocation, offline rejection');
}finally{app.close()}
