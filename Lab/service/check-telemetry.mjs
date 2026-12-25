import assert from 'node:assert/strict';
import {wasm} from './lab.mjs';
import {encode,receive,frame,acknowledge} from './telemetry.mjs';
import {Panel} from './panel.mjs';

const rx=wasm('RX');
let mutations=0;
for (const [id,k] of ['S1','T3'].entries()) {
  const fw=wasm(k);
  const panel=new Panel(id+1,k,fw);
  panel.tick(2500);
  const m={...panel.status(),pump:k,serial:1};
  m.wire=encode(fw,k,m,1,2500);
  assert.equal(frame(m.wire).length,64);
  assert.equal(frame(m.wire.slice(0,-1)),null);
  assert.equal(frame(m.wire+'='),null);
  assert.equal(receive(rx,{...m,pump:k==='S1'?'T3':'S1'},2510),null);
  for(const [key,val] of Object.entries({epoch:42,serial:2,bits:255,trip:1024,volts:[99],amps:[8],power:false}))
    assert.equal(receive(rx,{...m,[key]:val},2510),null);
  for(let bit=0;bit<512;bit++){
    const b=frame(m.wire);b[bit>>3]^=1<<(bit&7);
    assert.equal(receive(rx,{...m,wire:b.toString('base64')},2510),null);
    mutations++;
  }
  const good=receive(rx,m,2520,76);
  assert.deepEqual(good.values,m.values);
  assert.equal(frame(good.ack)[29],76);
  assert.equal(receive(rx,m,2540),null);
  assert(!acknowledge(fw,m.wire));
  assert(acknowledge(fw,good.ack));
  assert(!acknowledge(fw,good.ack));
  const send=(status,serial)=>{
    const wire=encode(fw,k,status,serial,2600);
    return receive(rx,{...status,pump:k,serial,wire},2610);
  };
  const missing={...m,values:m.values.map((x,i)=>i?x:{v:null,q:'stale',age:2400})};
  assert.deepEqual(send(missing,2).values,missing.values);
  assert.equal(send({...m,power:false,values:null,volts:null,amps:null},3).values,null);
  assert(send({...m,epoch:m.epoch+1},1));
  assert.equal(send(m,4),null);
  assert.throws(()=>encode(fw,k,{...m,volts:[NaN]},5,2700),RangeError);
  console.log('PASS',k,'→ RX → panel, identity, sensor quality, outage, epoch rollback and duplicate receipts');
}
console.log('PASS',mutations,'single-bit frame mutations rejected');
