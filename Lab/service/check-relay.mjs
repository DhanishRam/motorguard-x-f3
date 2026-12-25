import {relay,line,listen} from './relay.mjs';
import {Bearer} from './bearer.mjs';
import tls from 'node:tls';
import {execFileSync,spawn} from 'node:child_process';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {once} from 'node:events';
import {fileURLToPath} from 'node:url';
import {setTimeout as delay} from 'node:timers/promises';
import assert from 'node:assert/strict';
const creds=JSON.parse(execFileSync(process.env.MGX_PY||'python',[fileURLToPath(new URL('identity.py',import.meta.url)),'--pipe','--fleet'],{windowsHide:true,maxBuffer:1024*1024}));
const keys=Object.keys(creds).filter(k=>/^P\d\d$/.test(k));
const config={ca:creds.ca,serverIdentity:creds.localhost,devices:Object.fromEntries(['RX01',...keys].map(k=>[k,creds[k].cert]))};
await assert.rejects(relay({...config,devices:{RX01:creds.RX01.cert,P00:creds.RX01.cert}}),/pairing/);
const r=await relay(config),clients=[];
async function until(check){
 for(let i=0;i<500;i++){if(check())return;await delay(10)}
 throw Error('Timeout '+check)
}
async function connect(k){
 const s=tls.connect({...creds[k],host:'127.0.0.1',port:r.server.address().port,ca:creds.ca,servername:'localhost',minVersion:'TLSv1.3'});
 clients.push(s);s.messages=[];
 listen(s,m=>{if(m.hello===k)s.token=m.session;else s.messages.push(m)});
 await until(()=>s.token||s.destroyed);
 return s;
}
try{
 const rx=await connect('RX01'),panels=await Promise.all(keys.map(connect));
 assert.equal(panels.length,64);
 assert(panels.every(s=>s.token&&s.authorized&&s.getProtocol()==='TLSv1.3'));
 assert((await connect('P01')).destroyed);
 function status(i,serial,delta=0){
  return {type:'status',epoch:1,panel:panels[i].token,pump:keys[i],serial,issued:Date.now()-delta,
   power:true,values:Array.from({length:5},()=>({q:'good',v:15})),bits:4,trip:0};
 }
 for(let serial=1;serial<=4;serial++){
  panels.forEach((s,i)=>line(s,status(i,serial)));
  await until(()=>rx.messages.length===64*serial);
 }
 assert.equal(new Set(rx.messages.map(m=>m.pump)).size,64);
 console.log('PASS 64 simultaneous paired TLS 1.3 panels, one RX, 256 status frames and duplicate identity refused');
 let seq=0;
 function request(i){
  seq++;return {session:rx.token,id:rx.token+'-'+seq,operator:'RX01',pump:keys[i],panel:panels[i].token,
   epoch:1,seq,op:'start',unit:'min',target:2,issued:Date.now()}
 }
 const m=request(63);
 line(rx,m);await until(()=>panels[63].messages.length);
 assert.deepEqual(panels[63].messages,[m]);assert(panels.slice(0,63).every(s=>!s.messages.length));
 line(panels[63],{id:m.id,panel:m.panel,pump:m.pump,result:'ACCEPTED'});
 await until(()=>rx.messages.at(-1)?.result==='ACCEPTED');
 line(rx,m);await until(()=>rx.messages.at(-1)?.result==='REPLAY');
 line(panels[0],status(0,4));line(panels[1],status(1,5,5000));
 line(panels[2],{...status(2,5),values:[{v:10}]});
 r.revoke(keys[3]);await until(()=>panels.slice(0,4).every(s=>s.destroyed));
 assert((await connect(keys[3])).destroyed);
 const again=await connect(keys[0]);
 assert(again.token&&again.token!==panels[0].token);
 line(rx,request(0));await until(()=>rx.messages.at(-1)?.result==='OFFLINE');
 assert.equal(again.messages.length,0);
 again.destroy();
 await delay(80);
 const cell=new Bearer(()=>connect(keys[0]));
 const online={sim:true,registered:true,attached:true,context:true,stamp:100};
 assert.equal(await cell.update({...online,attached:false},100),false);
 assert(await cell.update(online,101));
 const old=cell.socket.token;
 const report={...status(0,1),panel:old};
 assert(cell.send(report,102));
 await until(()=>rx.messages.at(-1)?.panel===old);
 const req={...request(0),panel:old};
 line(rx,req);
 await until(()=>cell.socket.messages.length===1);
 assert(cell.send({id:req.id,pump:req.pump,panel:old,result:'DENIED'},103));
 await until(()=>rx.messages.at(-1)?.id===req.id&&rx.messages.at(-1)?.result==='DENIED');
 assert.equal(await cell.update({...online,context:false},104),false);
 assert(!cell.send(report,105));
 await delay(80);
 assert(await cell.update({...online,stamp:200},201));
 assert.notEqual(cell.socket.token,old);
 assert(!cell.send(report,202));
 assert(!cell.send({...report,panel:cell.socket.token},5200));
 console.log('PASS simulated bearer, TLS telemetry, denied acknowledgement, data loss, session renewal and expiry');
 console.log('PASS one addressed request and reply, replay, stale telemetry, invalid shape, live revocation, reconnect and stale session');
}finally{for(const s of clients)s.destroy();r.close()}


// Exercise standalone startup using short-lived test credentials outside the repository.
const dir=mkdtempSync(join(tmpdir(),'mgx-fixture-'));
let child;
try{

 const holder=tls.createServer();holder.listen(0,'127.0.0.1');await once(holder,'listening');
 const free=holder.address().port;await new Promise(resolve=>holder.close(resolve));
 const config={ca:'ca.pem',privateKey:'svc.key',certificate:'svc.pem',devices:{RX01:'rx.pem',P00:'p.pem'},port:free};
 for(const [name,data] of Object.entries({'svc.pem':creds.localhost.cert,'svc.key':creds.localhost.key,
  'ca.pem':creds.ca,'rx.pem':creds.RX01.cert,'p.pem':creds.P00.cert,'settings.json':JSON.stringify(config)}))
  writeFileSync(join(dir,name),data,{mode:0o600});
 child=spawn(process.execPath,[fileURLToPath(new URL('serve.mjs',import.meta.url)),join(dir,'settings.json')],
  {windowsHide:true,stdio:['ignore','pipe','inherit']});
 let log='';child.stdout.on('data',d=>log+=d);
 await until(()=>log.includes('"paired":1'));
 const client=tls.connect({...creds.RX01,ca:creds.ca,host:'127.0.0.1',port:free,servername:'localhost',minVersion:'TLSv1.3'});
 try{
  let welcome;listen(client,m=>welcome=m);
  await until(()=>welcome?.hello==='RX01');assert(client.authorized&&welcome.session);
 }finally{client.destroy()}
 console.log('PASS separate relay executable with external certificate configuration and verified RX connection');
}finally{
 if(child&&child.exitCode===null){const closed=once(child,'exit');child.kill();await closed}
 rmSync(dir,{recursive:true,force:true});
}
