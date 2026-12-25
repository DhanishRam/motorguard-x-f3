import {armStream} from './arm-stream.mjs';
import http from 'node:http';
import {readFileSync,writeFileSync,existsSync,renameSync} from 'node:fs';
import {randomBytes} from 'node:crypto';
import {lab} from './lab.mjs';
import {validTarget} from './panel.mjs';

const store=new URL('../out/retained.json',import.meta.url);
const swap=new URL('../out/retained.tmp',import.meta.url);
const memory=process.env.MGX_MEMORY==='1';
const records=(!memory&&existsSync(store))?JSON.parse(readFileSync(store,'utf8')):{};
function save(k,record){
  records[k]=record;
  if(!memory){
    writeFileSync(swap,JSON.stringify(records));
    renameSync(swap,store);
  }
}
const app=await lab({records,save});
const arm=armStream(process.env.MGX_ARM==='1',app.peers);
const nonce=()=>randomBytes(20).toString('hex');
const key=nonce();
const page=readFileSync(new URL('../ui/index.html',import.meta.url),'utf8').replace('TOKEN_HERE',key);
const {peers,cache,rxCore:rx,time}=app;
const ids={S1:1,T3:2};
let selected='S1',pending=null,result='ready',lock=false;
const owners=new Map(),muted=new Map();
function keypress(button){
  const id=ids[selected],epoch=cache[selected]?.epoch||0,ok=+allowed(selected);
  rx.input(Math.floor(time()/1000),id,epoch,0,ok);
  return rx.input(Math.floor(time()/1000),id,epoch,button,ok);
}
function allowed(k){return app.fresh(k) && cache[k].eligible && app.acl.has(k)}
function cancel(){pending=null;keypress(4)}
function alarms(){
  return Object.keys(ids).filter(k=>{
    if(!app.fresh(k))return false;
    if(muted.get(k)!==cache[k].alarm)muted.delete(k);
    return cache[k].alarm;
  });
}
function state(){
  const k=selected,p=peers[k],alarm=alarms(),ringing=alarm.some(id=>!muted.has(id));
  if(pending && (pending.until<=time() || pending.epoch!==cache[k]?.epoch ||
      !allowed(k) || pending.pump!==k || ringing)){
    cancel();result='expired';
  }
  const data={};
  for(const id of Object.keys(ids)){
    const m=cache[id];
    data[id]=app.fresh(id)?{...m,panel:undefined,wire:undefined,age:Date.now()-m.issued}:null;
  }
  // The fixture is visible to the bench operator even while RX has no telemetry.
  const fixture={trip:p.r.trip,mode:p.r.mode,access:p.r.access,permit:p.r.permit,issue:p.issue,quality:p.quality,
    loss:p.loss,power:p.power,backup:p.backup,meter:p.meter,diag:p.diag,valve:p.valve,
    zone:p.r.zone,branch:p.r.branch,external:p.external,flow:p.flow,tank:p.tank,authorized:app.acl.has(k)};
  return {data,selected,result,arm:arm.read(),wireStats:app.wireStats,gauge:app.gauge,pending:pending&&{...pending,left:Math.ceil((pending.until-time())/1000)},
    online:app.connected,alarm,ringing,allowed:allowed(k)&&!ringing,fixture};
}
async function act(m){
  const k=selected,p=peers[k];
  if(m.op==='pulse'){
    if(app.connected)for(const [pump,spec] of owners){
      if(!app.fresh(pump)||!(cache[pump].bits&1)||!app.acl.has(pump) ||
         await app.command(pump,'beat',spec)!=='RENEWED')owners.delete(pump);
    }
    return;
  }
  if(m.selected!==k)return;
  const s=state();
  if(m.op==='select'){
    cancel();selected=k==='S1'?'T3':'S1';result='ready';return;
  }
  if(m.op==='review'){
    cancel();
    if(!s.allowed || !validTarget(m)){result='blocked';return}
    keypress(1);
    pending={pump:k,epoch:cache[k].epoch,unit:m.unit,target:m.target,token:nonce(),until:time()+8000};
    result='review';return;
  }
  if(m.op==='confirm'){
    if(!pending || pending.token!==m.token || pending.unit!==m.unit ||
       pending.target!==m.target || !s.allowed || keypress(3)!==5){
      cancel();result='blocked';return;
    }
    const spec={unit:pending.unit,target:pending.target};
    cancel();
    const response=await app.command(k,'start',spec);
    result=response==='ACCEPTED'?'accepted':'blocked';
    if(response==='ACCEPTED')owners.set(k,spec);
    return;
  }
  cancel();
  if(m.op==='stop'){
    owners.delete(k);keypress(2);
    if(app.fresh(k) && cache[k].access!=='full'){result='blocked';return}
    result=await app.command(k,'stop')==='ACCEPTED'?'stopSent':'unknown';return;
  }
  if(m.op==='mute'){
    keypress(5);for(const id of s.alarm)muted.set(id,cache[id].alarm);
    result='muted';return;
  }
  if(m.op==='cancel'){result='cancelled';return}
  if(m.op==='link'){app.connected=!app.connected;owners.clear();result='changed';return}
  if(m.op==='authorized' && typeof m.value==='boolean'){
    if(m.value)app.acl.add(k);else{owners.delete(k);app.acl.delete(k)}
    p.note('authorized',String(m.value));result='changed';return;
  }
  result=p.apply(time(),m.op,m.value,m.index);
  if(!p.online || !p.run || m.op==='localStop')owners.delete(k);
  if(!p.online || m.op==='loss' || m.op==='reboot')delete cache[k];
  app.publish(k);
}
const port=Number(process.env.MGX_PORT||47871),origin='http://127.0.0.1:'+port;
const srv=http.createServer(async(req,res)=>{
  const reply=(n,msg,type='application/json')=>{
    res.writeHead(n,{'Content-Type':type+'; charset=utf-8','Cache-Control':'no-store',
      'X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff',
      'Content-Security-Policy':"default-src 'self'; style-src 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"});
    res.end(msg);
  };
  if(req.headers.host!==origin.slice(7))return reply(403,'{}');
  if(req.method==='GET' && req.url==='/')return reply(200,page,'text/html');
  if(req.method==='GET' && req.url==='/favicon.ico')return reply(204,'');
  if(req.method==='GET' && ['/context.mjs','/farmer.mjs'].includes(req.url))
    return reply(200,readFileSync(new URL('.'+req.url,import.meta.url)),'text/javascript');
  if(req.method==='GET' && req.url==='/packs.js')
    return reply(200,readFileSync(new URL('../ui/packs.js',import.meta.url)),'text/javascript');
  if(req.method!=='POST'||req.url!=='/lab'||req.headers.origin!==origin||req.headers['x-lab']!==key)return reply(403,'{}');
  let body='';
  for await(const buf of req){body+=buf;if(body.length>512)return reply(413,'{}')}
  let m;try{m=JSON.parse(body)}catch{return reply(400,'{}')}
  if(!m||typeof m.op!=='string')return reply(400,'{}');
  if(m.op!=='state'){
    if(lock && !['stop','localStop'].includes(m.op))return reply(409,'{}');
    const own=!lock;lock=true;
    try{await act(m)}finally{if(own)lock=false}
  }
  reply(200,JSON.stringify(state()));
});
srv.listen(port,'127.0.0.1',()=>console.log('MotorGuard X F3 · SIMULATION ONLY · '+origin));
function close(){arm.close();app.close();srv.close();process.exit(0)}
process.on('SIGINT',close);process.on('SIGTERM',close);
setTimeout(close,10*3600000).unref();
