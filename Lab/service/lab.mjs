import {Panel,validTarget} from './panel.mjs';
import {encode, receive as readWire, acknowledge} from './telemetry.mjs';
import tls from 'node:tls';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {relay,line,listen} from './relay.mjs';
import {once} from 'node:events';
import {setTimeout as delay} from 'node:timers/promises';
const get=(p)=>new URL(p,import.meta.url);
export const wasm=k=>new WebAssembly.Instance(new WebAssembly.Module(readFileSync(get('../out/'+k+'.wasm')))).exports;
const allowed={S1:1,T3:2};
export async function lab({records={},save=()=>{}}={}){
 const creds=JSON.parse(execFileSync(process.env.MGX_PY||'python',[fileURLToPath(get('identity.py')),'--pipe'],{windowsHide:true}));
 const trust={ca:creds.ca,minVersion:'TLSv1.3',rejectUnauthorized:true};
 const hub=await relay({ca:creds.ca,serverIdentity:creds.localhost,devices:Object.fromEntries(['S1','T3','RX01'].map(k=>[k,creds[k].cert]))});
 const {server,log,acl}=hub,clients=new Set(),peers={};let rx,seq=0;
 async function connect(who,handler){
  const s=tls.connect({...trust,...creds[who],host:'127.0.0.1',port:server.address().port,servername:'localhost'});
  clients.add(s);s.on('close',()=>clients.delete(s));s.on('error',()=>{});
  return new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>{s.destroy();reject(Error('hello timeout'))},15000);
   s.once('close',()=>{clearTimeout(timer);reject(Error('unpaired'))});
   listen(s,m=>{
    if(m.hello===who && s.authorized){clearTimeout(timer);s.token=m.session;resolve(s)}
    else handler(m)
   })
  })
 }
 const history=[],cache={},rxCore=wasm('RX');
 let serial=0,connected=true;
 const wireStats={S1:{sent:0,received:0,acks:0,rejected:0},T3:{sent:0,received:0,acks:0,rejected:0}};
 const gauge=86; // simulated receiver gauge percent
 const receive=m=>{
   if(!connected)return;
   if(m.type==='status'){
     const stats=wireStats[m.pump];
     if(!stats)return;
     const age=Date.now()-m.issued;
     const decoded=age>=0&&age<1450&&readWire(rxCore,m,time(),gauge);
     if(!decoded){stats.rejected++;delete cache[m.pump];return}
     const {ack,...fields}=decoded;
     Object.assign(m,fields);
     stats.received++;
     cache[m.pump]=m;
     line(rx,{type:'receipt',pump:m.pump,panel:m.panel,session:rx.token,serial:m.serial,ack});
     rxCore.update(allowed[m.pump],++serial,m.trip || +!m.power,m.bits);
   }else{
     history.push(m);
     if(history.length>128)history.shift()
   }
 };
 rx=await connect('RX01',receive);
 const t0=performance.now();
 const time=()=>Math.floor(performance.now()-t0);
 function publish(k){
   const p=peers[k];
   if(!connected||!p.online||!acl.has(k))return;
   const status=p.status(),stats=wireStats[k];
   let wire;
   try{wire=encode(p.fw,k,status,++p.serial,time())}
   catch(e){if(!(e instanceof RangeError))throw e;stats.rejected++;delete cache[k];return}
   if(line(p.socket,{type:'status',pump:k,panel:p.socket.token,serial:p.serial,issued:Date.now(),...status,wire}))
     stats.sent++;
 }
 async function attach(k){
   const p=peers[k]=new Panel(allowed[k],k,wasm(k),records[k],time(),r=>save(k,r));
   p.last=0;p.serial=0;
   p.socket=await connect(k,m=>{
     if(m.type==='receipt'){
       if(connected&&p.online&&m.panel===p.socket.token&&m.pump===k&&m.serial===p.serial&&
          acknowledge(p.fw,m.ack)){
         const stats=wireStats[k];stats.acks++;stats.lastAck=m.serial;
       }
       return;
     }
     const reply=result=>line(p.socket,{id:m.id,pump:k,panel:p.socket.token,result});
     if(!p.online || !connected || m.panel!==p.socket.token || m.pump!==k ||
        m.issued>Date.now() || Date.now()>=m.issued+2000 || m.seq<=p.last)return;
     p.last=m.seq;
     if(m.operator!=='RX01' || !acl.has(k) || m.epoch!==p.epoch || !validTarget(m))return reply('DENIED');
     if(m.op==='beat' && (p.owner!==m.session || !p.run || p.r.active?.source!=='remote' ||
        m.target!==p.r.active.target || m.unit!==p.r.active.unit))return reply('DENIED');
     if(m.op==='start' && !p.eligible)return reply('DENIED');
     if(m.op==='stop' && p.r.access!=='full')return reply('DENIED');
     p.tick(time(),m.op,m);
     publish(k);
     if(m.op==='start'){
       if(!p.run || p.r.active?.source!=='remote')return reply('DENIED');
       p.owner=m.session;
     }
     reply(m.op==='beat'?(p.run?'RENEWED':'DENIED'):'ACCEPTED');
   });
   publish(k);
 }
 await attach('S1');await attach('T3');
 const timer=setInterval(()=>{

   for(const [k,p] of Object.entries(peers)){
     p.tick(time());
     publish(k);
   }
 },250);
 function packet(pump,op,{unit='run',target=0}={}){
   return {pump,op,unit,target,operator:'RX01',epoch:cache[pump]?.epoch,issued:Date.now(),
     session:rx.token,panel:cache[pump]?.panel,seq:++seq,id:rx.token+'-'+seq}
 }
 async function send(m){
   if(!connected)return 'OFFLINE';
   const previous=history.at(-1);line(rx,m);
   for(let j=0;j<100;j++){
     await delay(10);
     const a=history.slice(history.lastIndexOf(previous)+1).findLast(a=>a.id===m.id&&a.pump===m.pump);
     if(a)return a.result;
   }
   return 'UNKNOWN'
 }
 const fresh=k=>!!(connected && peers[k]?.online && cache[k] &&
   cache[k].epoch===peers[k].epoch && Date.now()>=cache[k].issued && Date.now()-cache[k].issued<1450);
 await delay(100);
 return {peers,cache,wireStats,gauge,history,log,acl,rxCore,packet,send,time,connect,fresh,publish,protocol:rx.getProtocol(),
   get connected(){return connected},
   set connected(v){connected=v;for(const k of Object.keys(cache))delete cache[k]},
   command:(k,op,spec)=>fresh(k)?send(packet(k,op,spec)):'OFFLINE',
   revoke(who){hub.revoke(who)},
   close(){clearInterval(timer);for(const s of clients)s.destroy();hub.close()}
 };
}
