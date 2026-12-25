// Review regressions. Run the receiver render code against a tiny DOM fixture in Node.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {Panel} from './panel.mjs';
import {wasm} from './lab.mjs';

const read=name=>readFileSync(new URL('../ui/'+name,import.meta.url),'utf8');
const script=read('index.html').split('<script>')[1].split('</script>')[0];
function view(p){
 const objects=new Map();
 const element=()=>({children:[],options:[],style:{},dataset:{},classList:{toggle(){}},
   add(option){this.options.push(option)},
   append(...children){this.children.push(...children)},
   prepend(child){this.children.unshift(child)},
   replaceChildren(...children){this.children=children}});
 const get=id=>{if(!objects.has(id))objects.set(id,element());return objects.get(id)};
 const document={getElementById:get,documentElement:{},createElement:element,querySelectorAll:()=>[],
   querySelector:get};
 const data=p.status(),selected=p.kind;
 const sample={selected,allowed:data.eligible,alarm:data.alarm?[selected]:[],result:'ready',
   online:true,gauge:86,arm:null,wireStats:{[selected]:{received:1,acks:1,rejected:0}},
   data:{[selected]:{...data,serial:1,age:0}},fixture:{...p.r,...p}};
 runInNewContext(read('packs.js')+'\n'+script.split("translate();post('state')")[0]+'\ntranslate();render(sample);',
   {sample,document,Option:function(text,value){return {text,value}}});
 assert.match(get('stats'+selected).textContent,/1 acknowledged/);
 assert.match(get('link'+(selected==='S1'?'T3':'S1')).textContent,/No fresh data/);
 return get;
}
function fixture(kind){
 const p=new Panel(kind==='S1'?1:2,kind,wasm(kind));
 p.tick(1000);p.tick(2000);
 return p;
}
function set(p,op,value){return p.apply(p.now,op,value)}
function advance(p,ticks){for(let j=0;j<ticks;j++)p.tick(p.now+250)}
let failed=0;
function check(name,test){
 try{test();console.log('PASS '+name)}
 catch(e){failed++;console.log('FAIL '+name+' / '+e.message.replaceAll('\n',' '))}
}
for(const kind of ['S1','T3']){
 for(const access of ['monitor','tripOnly']){
  check(kind+' '+access+' idle and hot trip, output, clearance and reset',()=>{
   const p=fixture(kind);set(p,'access',access);advance(p,28);
   assert.equal(p.r.trip,0);assert.equal(p.status().tripOnly,false);
   assert.ok(p.bits&4);assert.equal(p.status().eligible,false);
   assert.equal(set(p,'local'),'blocked');
   const idle=view(p);assert.equal(idle('status').textContent,'Electrical idle · isolation unverified');
   assert.ok(idle('start').disabled);assert.equal(idle('alerts').textContent,'');
   set(p,'issue','hot');assert.equal(p.r.trip,8);assert.equal(p.r.first,'hot');
   assert.equal(p.status().tripOnly,access==='tripOnly');
   const alarm=view(p);assert.match(alarm('alerts').textContent,/Motor too hot/);
   assert.equal(alarm('alerts').textContent.includes('Trip output active'),access==='tripOnly');
   assert.equal(set(p,'reset'),'blocked');
   set(p,'issue','normal');assert.equal(set(p,'reset'),'reset');
   assert.equal(p.status().tripOnly,false);assert.equal(p.r.trip,0);
  });
  check(kind+' '+access+' fresh priming interval per observed run',()=>{
   for(const [issue,trip] of [['noFlow',32],['pressureLow',64]]){
    const p=fixture(kind);set(p,'access',access);advance(p,32);
    set(p,'issue',issue);assert.equal(set(p,'external',true),'changed');
    assert.equal(p.bits&3,2);assert.ok(!p.run);assert.equal(p.status().job,null);
    assert.match(view(p)('status').textContent,/Running/);
    advance(p,12);set(p,'external',false);advance(p,4);set(p,'external',true);
    advance(p,19);assert.equal(p.r.trip,0);advance(p,1);assert.equal(p.r.trip,trip);
    assert.equal(p.status().tripOnly,access==='tripOnly');
    set(p,'issue','normal');assert.equal(set(p,'reset'),'blocked');
    set(p,'external',false);assert.equal(set(p,'reset'),'reset');
   }
  });
 }
 for(const access of ['monitor','tripOnly','full']){
  check(kind+' '+access+' high pressure immediate at rest and while priming',()=>{
   for(const running of [false,true]){
    const p=fixture(kind);set(p,'access',access);
    if(running){if(access==='full')set(p,'local');else set(p,'external',true)}
    set(p,'issue','pressureHigh');assert.equal(p.r.trip,64);
    assert.equal(p.r.first,'pressureFault');assert.equal(p.status().tripOnly,access==='tripOnly');
    advance(p,12);set(p,'external',false);
    assert.equal(set(p,'reset'),'blocked');assert.equal(p.r.trip,64);
   }
  });
 }
 check(kind+' exact calibrated tank thresholds and receiver display',()=>{
  const p=fixture(kind);set(p,'mode','fill');set(p,'arm');
  for(const level of [25.90,25.01]){
   set(p,'tank',level);assert.equal(p.values[2].v,level);assert.equal(p.run,false);
   const screen=view(p);assert.equal(screen('tank').value,level.toFixed(2));
   assert.match(screen('setting').textContent,/filling armed/);assert.equal(screen('status').textContent,'Electrical idle · isolation unverified');
   assert.equal(screen('sensors').children[2].children[0].textContent,level.toFixed(2)+' %');
  }
  set(p,'tank',25);assert.ok(p.run);assert.equal(p.r.active.source,'auto');
  set(p,'tank',89.99);assert.ok(p.run);set(p,'tank',90);assert.ok(!p.run);
  assert.equal(p.r.active.reason,'fullTank');
 });
 for(const source of ['local','remote','auto'])for(const stop of ['localStop','stop']){
  check(kind+' '+source+' two seconds after '+stop+' at 2900 ms',()=>{
   const p=fixture(kind);set(p,'mode','fill');set(p,'local');p.tick(2250);
   p.tick(2900,stop);p.tick(3500);assert.equal(p.r.active,null);
   if(source==='auto'){p.tick(4000,'arm');set(p,'tank',24)}
   const op=source==='local'?'local':source==='remote'?'start':'';
   p.tick(4000,op);assert.ok(!p.run);p.tick(4899,op);assert.ok(!p.run);
   if(source==='auto' && !(p.bits&8)){set(p,'tank',55);p.tick(4900,'arm');set(p,'tank',24)}
   else p.tick(4900,op);
   assert.ok(p.run);assert.equal(p.r.active.source,source);
  });
 }
 check(kind+' irregular post-stop samples clipped at 500 ms',()=>{
  const p=fixture(kind);set(p,'local');p.tick(2250);p.tick(2900,'localStop');
  p.tick(3250);p.tick(3625);
  assert.ok(Math.abs(p.r.last.after-1)<1e-9,'Expected 1 L after stop. Got '+p.r.last.after+' L');
  assert.ok(Math.abs(p.r.last.litres-2.3)<1e-9);
  assert.ok(Math.abs(p.r.litres-2.3)<1e-9);
 });
}
for(const kind of ['S1','T3']){
 check(kind+' complete-set validity for every three-bit current mask and both auxiliary states',()=>{
   const f=wasm(kind),required=kind==='T3'?7:1;
   for(let valid=0;valid<8;valid++)for(let on=0;on<8;on++)for(let aux=0;aux<2;aux++){
     const result=f.current_state(valid,on,aux);
     const complete=valid===required && aux===1;
     assert.equal(result,complete && on===required?1:complete && on===0?0:-1);
   }
 });
 for(const issue of ['currentMissing','currentStale','currentClip','auxStale',...(kind==='T3'?['partialCurrent']:[])]){
  for(const access of ['full','monitor','tripOnly']){
   check(kind+' '+access+' '+issue+' blocks confirmation, latches and requires fresh reset',()=>{
    const p=fixture(kind);
    if(access!=='full'){set(p,'access',access);set(p,'external',true)}
    else assert.equal(set(p,'local'),'accepted');
    advance(p,14);
    assert.ok(p.bits&2);
    set(p,'issue',issue);
    const seen=p.status();
    assert.ok(!p.run && !seen.eligible && !seen.feedbackValid);
    if(issue==='partialCurrent')assert.deepEqual(seen.amps,[8,0,8]);
    assert.ok(seen.trip&2048);
    assert.equal(!!seen.tripOnly,access==='tripOnly');
    assert.equal(p.bits&(1|2|4|16),0);
    assert.equal(view(p)('status').textContent.includes('State unknown'),true);
    assert.equal(set(p,'reset'),'blocked');
    if(access!=='full')set(p,'external',false);
    if(issue==='partialCurrent'){
      assert.ok(p.r.trip&131072);
      assert.equal(set(p,'ctTest'),'blocked');
      set(p,'reboot');advance(p,12);
      assert.equal(set(p,'reset'),'blocked');
    }
    set(p,'issue','normal');advance(p,16);
    assert.ok(!p.run && p.r.trip);
    if(issue==='partialCurrent'){
      assert.equal(p.bits&4,0);
      assert.match(view(p)('status').textContent,/State unknown/);
      assert.equal(set(p,'reset'),'blocked');
      assert.equal(set(p,'ctTest'),'changed');
      assert.ok(!p.run && p.r.trip && !(p.r.trip&131072));
    }
    assert.ok(p.bits&4);
    assert.equal(set(p,'reset'),'reset');
    assert.ok(!p.run && !p.r.trip);
   });
  }
  if(issue!=='partialCurrent')check(kind+' '+issue+' at rest cannot prove stop or accept start',()=>{
    const p=fixture(kind);set(p,'issue',issue);advance(p,4);
    assert.equal(p.bits&(1|2|4|16),0);
    assert.ok(!p.eligible);assert.equal(set(p,'local'),'blocked');
    assert.equal(set(p,'reset'),'blocked');
  });
 }
}
for(const kind of ['S1','T3'])for(const issue of ['bypassLive','proofLost']){
 check(kind+' '+issue+' rejects false idle, run, permit and in-fault reset',()=>{
  const p=fixture(kind);set(p,'issue',issue);advance(p,4);
  assert.ok(p.r.trip&4096);assert.equal(p.bits&31,0);
  assert.equal(set(p,'reset'),'blocked');assert.equal(set(p,'local'),'blocked');
  set(p,'issue','normal');advance(p,4);assert.ok(p.r.trip&4096);assert.equal(p.bits&31,0);
  assert.equal(set(p,'reset'),'reset');assert.equal(p.bits&1,0);
 });
}
if(failed)throw Error(failed+' review checks failed');
