// Replay quantized synthetic current frames through the packaged C-to-WASM kernel.
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const fw={}
for (const b of ['S1','T3']) {
 const {instance}=await WebAssembly.instantiate(readFileSync('Lab/out/'+b+'.wasm'))
 fw[b]=instance.exports
}
const frames=JSON.parse(readFileSync(0,'utf8'))
let count=0,max=0
for(const [b,a] of frames) {
 const x=fw[b], v=new Uint16Array(x.memory.buffer,x.frame_address()+3*64*2,64)
 for(const f of a) {
  assert.equal(f.length,64)
  v.set(f)
  const mean=f.reduce((s,z)=>s+z,0)/64
  const ref=Math.sqrt(f.reduce((s,z)=>s+(z-mean)**2,0)/64)
  const actual=x.frame_rms_q8(3)
  assert.equal(actual,Math.floor(ref*256))
  max=Math.max(max,ref-actual/256)
  count++
 }
}
assert.equal(count,14400)
for (const x of Object.values(fw)){
 const v=new Uint16Array(x.memory.buffer,x.frame_address()+3*64*2,64)
 for(const code of [0,1,4094,4095])for(let j=0;j<64;j++){
  v.fill(2048);v[j]=code;assert.equal(x.frame_rms_q8(3),-1)
 }
}
console.log('PASS',count,'range frames, max RMS truncation',max.toFixed(6),'counts and 512 rail faults rejected')
