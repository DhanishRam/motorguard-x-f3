// Independent single-farm TLS relay. One RX, up to 64 separately paired panels.
import tls from 'node:tls';
import {once} from 'node:events';
import {randomUUID,X509Certificate} from 'node:crypto';
import {validTarget} from './panel.mjs';
const integer=n=>Number.isSafeInteger(n)&&n>0;
const current=(t,now)=>integer(t)&&t<=now&&now-t<2000;
const certificate=pem=>new X509Certificate(pem);
export const line=(s,msg)=>{
 if(!s?.writable||s.destroyed)return false;
 const frame=JSON.stringify(msg)+'\n';
 if(Buffer.byteLength(frame)>16384||s.writableLength>65536){s.destroy();return false}
 s.write(frame);return true
};
export function listen(s,handler){
 let buf='';
 s.setEncoding('utf8');
 s.on('error',()=>{});
 s.on('data',data=>{
  buf+=data;
  try{
   while(!s.destroyed){
    const pos=buf.indexOf('\n');if(pos<0)break;
    const frame=buf.slice(0,pos);buf=buf.slice(pos+1);
    if(Buffer.byteLength(frame)>16383)throw Error('size');
    const m=JSON.parse(frame);
    if(!m||typeof m!=='object'||Array.isArray(m))throw Error('format');
    handler(m)
   }
   if(Buffer.byteLength(buf)>16383)s.destroy()
  }catch{s.destroy()}
 })
}
function telemetry(m){
 return integer(m.epoch)&&typeof m.power==='boolean'&&Number.isInteger(m.bits)&&m.bits>=0&&m.bits<256&&
 Number.isInteger(m.trip)&&m.trip>=0&&m.trip<262144&&
 (!m.power?m.values===null:Array.isArray(m.values)&&m.values.length===5&&m.values.every((v,i)=>
 v&&['missing','unused','uncalibrated','stale','below','above','good'].includes(v.q)&&
 (v.q!=='unused'||i===2)&&(v.q==='good'?Number.isFinite(v.v):v.v===null)));
}
export async function relay({ca,serverIdentity,devices,receiver='RX01',host='127.0.0.1',port=0,audit=()=>{}}){
 const known=new Map(),acl=new Set(),sessions=new Map(),pending=new Map(),log=[],revoked=new Set();
 if(!devices||!Object.hasOwn(devices,receiver)||Object.keys(devices).length<2||Object.keys(devices).length>65)throw Error('pairing count');
 for(const [id,pem] of Object.entries(devices)){
  if(!/^[A-Z][A-Z0-9_-]{0,31}$/.test(id))throw Error('device ID');
  const x=certificate(pem);
  if(x.ca||known.has(x.fingerprint256)||!x.checkIssued(certificate(ca))||!x.verify(certificate(ca).publicKey))throw Error('invalid pairing');
  known.set(x.fingerprint256,id);if(id!==receiver)acl.add(id);
 }
 const note=(type,id,pump)=>{
  const item={at:Date.now(),type,id:typeof id==='string'?id.slice(0,80):'',pump:typeof pump==='string'?pump.slice(0,32):''};
  log.push(item);if(log.length>256)log.shift();audit(item);
 };
 const server=tls.createServer({ca,cert:serverIdentity.cert,key:serverIdentity.key,minVersion:'TLSv1.3',requestCert:true,rejectUnauthorized:true,handshakeTimeout:10000},s=>{
  const peer=s.getPeerCertificate(),who=known.get(peer.fingerprint256);
  if(!s.authorized||!who||revoked.has(who)||sessions.has(who)){note('UNPAIRED_OR_DUPLICATE');s.destroy();return}
  s.setNoDelay(true);s.setTimeout(30000,()=>s.destroy());
  const link={s,last:0,session:randomUUID(),until:Date.parse(peer.valid_to),epoch:0,seen:0};
  sessions.set(who,link);note('CONNECTED','',who);
  s.on('close',()=>{
   if(sessions.get(who)===link)sessions.delete(who);
   for(const [id,j] of pending)if([j.session,j.panel].includes(link.session))pending.delete(id);
   note('DISCONNECTED','',who)
  });
  line(s,{hello:who,session:link.session});
  listen(s,m=>{
   const now=Date.now();
   if(revoked.has(who)||sessions.get(who)!==link||!(now<link.until))return s.destroy();
   if(who===receiver){
    if(m.type==='receipt'){
     const p=sessions.get(m.pump);
     if(p&&acl.has(m.pump)&&m.session===link.session&&m.panel===p.session&&
        current(p.seen,now)&&m.serial===p.last&&typeof m.ack==='string'&&m.ack.length===88)
       line(p.s,{type:'receipt',pump:m.pump,panel:p.session,serial:m.serial,ack:m.ack});
     return;
    }
    const reject=why=>{note(why,m.id,m.pump);line(s,{id:m.id,pump:m.pump,result:why})};
    if(m.session!==link.session||!integer(m.seq)||m.seq<=link.last||m.id!==link.session+'-'+m.seq)return reject('REPLAY');
    link.last=m.seq;
    if(m.operator!==receiver||!acl.has(m.pump)||!validTarget(m)||!['start','stop','beat'].includes(m.op))return reject('DENIED');
    if(!current(m.issued,now))return reject('EXPIRED');
    const p=sessions.get(m.pump);
    if(!p||!p.s.writable||m.panel!==p.session||p.s.destroyed||now>=p.until)return reject('OFFLINE');
    if(m.epoch!==p.epoch||!integer(m.epoch))return reject('DENIED');
    if(m.op!=='stop'&&!current(p.seen,now))return reject('OFFLINE');
    if(pending.size>=512&&m.op!=='stop')return reject('BUSY');
    if(!line(p.s,m))return reject('OFFLINE');
    if(pending.size>=512)pending.delete(pending.keys().next().value);
    pending.set(m.id,{session:link.session,panel:p.session,pump:m.pump,expires:m.issued+2000});
    note('FORWARDED',m.id,m.pump);
   }else{
    if(m.pump!==who||m.panel!==link.session||!acl.has(who))return s.destroy();
    const dest=sessions.get(receiver);
    if(m.type==='status'){
     if(!telemetry(m)||!integer(m.serial)||m.serial<=link.last||!current(m.issued,now)||m.epoch<link.epoch)return s.destroy();
     link.last=m.serial;link.epoch=m.epoch;link.seen=m.issued;
     if(dest&&now<dest.until)line(dest.s,{...m,received:now});
     return
    }
    const j=pending.get(m.id);
    if(!dest||!j||j.session!==dest.session||j.panel!==link.session||j.pump!==who||now>=j.expires||
       !['DENIED','ACCEPTED','RENEWED'].includes(m.result))return;
    pending.delete(m.id);line(dest.s,{id:m.id,pump:who,result:m.result});note(m.result,m.id,who)
   }
  });
 });
 server.maxConnections=96;
 server.on('tlsClientError',()=>note('TLS_REJECT'));
 server.listen(port,host);await once(server,'listening');
 const sweep=setInterval(()=>{
  const now=Date.now();
  for(const [id,j] of pending)if(now>=j.expires)pending.delete(id);
  for(const p of sessions.values())if(!(now<p.until))p.s.destroy()
 },250);
 return {server,acl,log,revoke(id){revoked.add(id);acl.delete(id);sessions.get(id)?.s.destroy()},
  close(){clearInterval(sweep);for(const p of sessions.values())p.s.destroy();server.close()}};
}
