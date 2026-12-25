// Binary status inside the existing authenticated loopback channel.
// Diagnostic data never carries a job, a permission, or a motor command.
const ids = {S1:1,T3:2};
const quality = ['missing','unused','uncalibrated','stale','below','above','good'];
const bufferOf = fw => Buffer.from(fw.memory.buffer,fw.wire_address(),64);
function fixed(n,scale) {
  if (!Number.isFinite(n) || n<0 || Math.abs(n*scale-Math.round(n*scale))>1e-6)
    throw RangeError('unrepresentable measurement');
  return Math.round(n*scale);
}
export function encode(fw,k,status,serial,tick) {
  const b=bufferOf(fw);
  b.fill(0);
  b.set([77,71,1,64,ids[k],+status.power | (+status.backup<<1) |
    (+status.feedbackValid<<2),status.bits,0]);
  for (const [i,x] of [status.epoch,serial,tick>>>0,status.trip].entries())
    b.writeUInt32LE(x,8+4*i);
  b[29]=255;
  for (let i=0;i<5;i++) {
    const m=status.values?.[i];
    b[24+i]=m?quality.indexOf(m.q):0;
    if (m?.q==='good') b.writeUInt32LE(fixed(m.v,100),30+4*i);
  }
  for (const [j,phases] of [status.volts,status.amps].entries())
    for(let i=0;i<3;i++) b.writeUInt16LE(phases?.[i]==null?65535:fixed(phases[i],10),50+6*j+2*i);
  if (fw.wire_tx()!==64) throw RangeError('panel rejected telemetry');
  return b.toString('base64');
}
export function frame(text) {
  if(typeof text!=='string'||text.length!==88)return null;
  const b=Buffer.from(text,'base64');
  return b.length===64 && b.toString('base64')===text?b:null;
}
export function receive(fw,m,now,gauge=255) {
  const b=frame(m.wire);
  if (!b || !ids[m.pump] || b[4]!==ids[m.pump] || b[5]&8 ||
      b.readUInt32LE(8)!==m.epoch || b.readUInt32LE(12)!==m.serial ||
      b.readUInt32LE(20)!==m.trip || b[6]!==m.bits || !!(b[5]&1)!==m.power)return null;
  const phases=(offset)=>Array.from({length:b[4]===1?1:3},(_,i)=>{
    const n=b.readUInt16LE(offset+2*i);
    return n===65535?null:n/10;
  });
  const values=m.power?Array.from({length:5},(_,i)=>({
    q:quality[b[24+i]], v:b[24+i]===6?b.readUInt32LE(30+4*i)/100:null,
    age:m.values?.[i]?.age
  })):null;
  const fields={values,volts:m.power?phases(50):null,amps:m.power?phases(56):null,
    backup:!!(b[5]&2),feedbackValid:!!(b[5]&4)};
  if (fields.backup!==!!m.backup||fields.feedbackValid!==!!m.feedbackValid||
      ['volts','amps'].some(k=>JSON.stringify(fields[k])!==JSON.stringify(m[k]))||
      (values&&values.some((x,i)=>x.q!==m.values?.[i]?.q||x.v!==m.values?.[i]?.v)))return null;
  const box=bufferOf(fw);
  b.copy(box);
  if(fw.wire_rx(ids[m.pump],now,gauge)!==64)return null;
  return {...fields,ack:box.toString('base64'),sampleMs:b.readUInt32LE(16)};
}
export function acknowledge(fw,text) {
  const ack=frame(text);
  if (!ack)return false;
  ack.copy(bufferOf(fw));
  return fw.wire_ack()===1;
}
