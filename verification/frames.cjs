// Offline check of integer sample handling through the actual control WASM.
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const root=path.join(__dirname,'..'),cases=JSON.parse(fs.readFileSync(0,'utf8').replace(/^\uFEFF/,''));
const firm={};
for (const b of ['S1','T3']) {
 const module=new WebAssembly.Module(fs.readFileSync(path.join(root,'Lab','out',b+'.wasm')));
 const f=firm[b]=new WebAssembly.Instance(module,{}).exports;
 assert.equal(f.frame_rms_q8(6),-1);
}
const output=[];let n=0,clip=0,forward=0,reverse=0,loss=0;
for(const c of cases){
 const f=firm[c.Board],data=new Uint16Array(f.memory.buffer,f.frame_address(),384);
 const phases=c.Board==='S1'?1:3;
 const vrms=6*c.Reference_V/c.VT_reference_V/Math.hypot(11,2*Math.PI*50*1e-7*10000);
 const counts=4096/3.3,pk=Math.SQRT2*counts;
 const real=c.CT_example_A!=='Unknown';
 const series=real?1800+Number(c.CT_source_ohm):null;
 const irms=real ? .333/Math.hypot(1+series/1800,2*Math.PI*50*1e-7*series)/c.CT_example_A:0;
 function frame(k,amp,a,mid=2048){
  const start=64*k;
  for(let j=0;j<64;j++){
   const v=Math.round(mid+pk*amp*Math.sin(a+j*2*Math.PI/64));
   data[start+j]=Math.max(0,Math.min(v,4095));
  }
  n++;
  const q=f.frame_rms_q8(k);
  assert.ok(q>=0);
  const stream=data.slice(start,start+64),mean=stream.reduce((s,v)=>s+v,0)/64;
  const ref=Math.sqrt(stream.reduce((s,v)=>s+(v-mean)**2,0)/64);
  assert.equal(q,Math.floor(ref*256));
  assert.equal(f.frame_rms(k),Math.floor(ref));
  return q/256;
 }
 let low=0,run=0,start=0,volt=0,old=0;
 for(let off=0;off<16;off++){
  const a=2*Math.PI*off/16+.011;
  for(let k=0;k<phases;k++){
   const angle=a-k*2*Math.PI/3;
   const raw=frame(k,vrms,angle);
   volt=Math.max(volt,Math.abs(raw/(vrms*counts)-1));
   if(real){
    for(const [mode,A] of [['low',c.Full_load_A*.25],['run',+c.Full_load_A],['start',+c.Start_A]]){
     const rms=frame(k+3,irms*A,angle-.3);
     const ideal=irms*A*counts;
     const e=Math.abs(rms/ideal-1);
     if(mode==='low'){low=Math.max(low,e);old=Math.max(old,Math.abs((Math.floor(rms)+.5)/ideal-1))}
     if(mode==='run')run=Math.max(run,e);
     if(mode==='start')start=Math.max(start,e);
    }
   }
  }
  if(phases===3){
   assert.equal(f.phase_order(),1);forward++;
   for(let k=0;k<3;k++)frame(k,vrms,a+k*2*Math.PI/3);
   assert.equal(f.phase_order(),-1);reverse++;
   frame(off%3,0,0);assert.equal(f.phase_order(),0);loss++;
  }
 }
 for(let k=0;k<phases;k++)for(const channel of [k,k+3]){
  for(const rail of [0,1,4094,4095]){
   data.fill(2048,channel*64,(channel+1)*64);data[channel*64+32]=rail;
   assert.equal(f.frame_rms_q8(channel),-1);assert.equal(f.frame_rms(channel),-1);clip++;
  }
 }
 output.push({ID:c.ID,Model:c.Model,Board:c.Board,V:c.Reference_V,Voltage_error_pct:+(100*volt).toFixed(4),Current:c.Fit,
 ...Object.fromEntries(Object.entries({Prior_quarter_pct:old,Quarter_pct:low,Full_pct:run,Starting_pct:start}).map(([k,v])=>[k,real?+(100*v).toFixed(4):'Unknown']))});
}
assert.equal(output.length,50);assert.equal(new Set(output.map(x=>x.ID)).size,30);
assert.equal(output.filter(x=>x.Full_pct!=='Unknown').length,22);
const max=k=>Math.max(...output.filter(x=>x[k]!=='Unknown').map(x=>x[k]));
assert.equal(n,7424);assert.equal(clip,1040);
assert.equal(forward,640);assert.equal(reverse,640);assert.equal(loss,640);
assert.ok(max('Quarter_pct')<max('Prior_quarter_pct'));
assert.ok(max('Voltage_error_pct')<=.013 && max('Quarter_pct')<=1.64);
const misses=output.filter(x=>x.Full_pct>.45||x.Starting_pct>.09);
if(misses.length)console.error('HOLD. Errors exceed previous simulation limits',misses);
assert.equal(misses.length,0);
console.log(JSON.stringify({output,misses,n,clip,forward,reverse,loss,peak:Object.fromEntries(['Voltage_error_pct','Prior_quarter_pct','Quarter_pct','Full_pct','Starting_pct'].map(k=>[k,max(k)]))}));


