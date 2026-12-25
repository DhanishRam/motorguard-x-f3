// Exercise actual compiled RMS and phase-order code with test waveforms only.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const tests=JSON.parse(fs.readFileSync(0,'utf8'));
const mods={};
for(const board of ['S1','T3']){
 const src=fs.readFileSync(path.join(__dirname,'../Lab/out',board+'.wasm'));
 mods[board]=new WebAssembly.Instance(new WebAssembly.Module(src),{}).exports;
}
let vFrames=0,iFrames=0,rows=[];
for(const t of tests){
 const f=mods[t.board],a=new Uint16Array(f.memory.buffer,f.frame_address(),384);
 const phases=t.board==='T3'?3:1;
 let maxV=0,maxI=0;
 function trial(index,angle,vrms){
  const expected=vrms*4096/3.3;
  for(let j=0;j<64;j++){
   const n=Math.round(2048+Math.SQRT2*expected*Math.sin(angle+2*Math.PI*j/64));
   assert.ok(n>1 && n<4094);
   a[index*64+j]=n;
  }
  const measured=f.frame_rms_q8(index);
  assert.ok(measured>0);
  const error=Math.abs(measured/256-expected);
  assert.ok(error<=.51); // nearest ADC count plus Q8 truncation
  return error;
 }
 for(let step=0;step<8;step++){
  const angle=step*Math.PI/4+.018;
  for(const v of t.v){
   for(let k=0;k<phases;k++){
    maxV=Math.max(maxV,trial(k,angle-k*2*Math.PI/3,v));vFrames++;
   }
   if(phases===3)assert.equal(f.phase_order(),1);
  }
  for(const i of t.i)for(let k=0;k<phases;k++){
   maxI=Math.max(maxI,trial(k+3,angle-k*2*Math.PI/3-.4,i));iFrames++;
  }
 }
 rows.push({id:t.id,V:t.voltage,Verror:maxV,Ierror:t.i.length?maxI:null});
}
assert.equal(rows.length,Number(process.argv[2] || 50));
console.log(JSON.stringify({vFrames,iFrames,rows}));
