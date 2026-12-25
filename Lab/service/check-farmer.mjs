import assert from 'node:assert/strict';
import {assess,rules,guidance,panelInputs} from './farmer.mjs';
import {writeFileSync} from 'node:fs';
assert.equal(new Set(rules.map(r=>r.key)).size,54);
const sample={kind:'T3',power:true,r:{mode:'fill',trip:0,failed:0,gaps:0,hours:0,serviceAt:20},values:[{},{},{v:90,q:'good'}],volts:[400,400,400],diag:'healthy'};
const extra={...sample,feedbackValid:true,now:1000,coast:0,r:{...sample.r,events:[],access:'full',starts:[],last:{complete:true,target:1,unit:'L',litres:2}}};
assert(guidance(extra).some(a=>a[0]===23));
assert(guidance({...extra,currentPresent:true,aux:true,run:false}).some(a=>a[0]===13));
const inputs=new Set([...Object.keys(panelInputs(extra)),'runtimeRatio',...Object.keys(panelInputs({...sample,kind:'S1'})),...Object.keys(panelInputs({...sample,r:{...sample.r,trip:32}}))]);
for(const {key,id,limit} of rules){
 const state=(v,age=0)=>assess({[key]:v},age)[id-1].state;
 assert.equal(state(limit),'clear');assert.equal(state(limit+1),'review');
 for(const v of [null,undefined,NaN,Infinity,-1,'1'])assert.equal(state(v),'unknown');
 for(const a of [5000,-1,NaN])assert.equal(state(limit+1,a),'unknown');
}
assert.deepEqual(guidance(sample).map(x=>x[0]),[17]);
assert.deepEqual(guidance({...sample,power:false}).map(x=>x[0]),[28]);
assert.deepEqual(guidance({...sample,volts:[400,400,510],diag:'sand',r:{...sample.r,trip:256}}).map(x=>x[0]),[3,5,17,51]);
writeFileSync(new URL('../../verification/advice.json',import.meta.url),JSON.stringify(rules.map(r=>({...r,panel:inputs.has(r.key)})),null,2));
console.log('PASS 54 rules, 594 input cases and three panel scenarios.',inputs.size,'panel signals');

import {context,reviewContext} from './context.mjs';
const x={minV:200,maxV:250,allowedSwingV:20,starts:9,maxStarts:8,depthStart:9,depthEnd:3,allowedDrop:4,
 referenceFlow:130,flow:100,allowedDeficit:10,litres:2000,targetLitres:1800,recoveryMinutes:60,maxRecoveryMinutes:30,
 distanceKm:16,maxKm:10,runSeconds:90,maxSeconds:80,unacknowledgedSeconds:70,maxAlarmSeconds:55,
 kWh:5,maxKWhPerM3:2,oldFlow:120,newFlow:90,allowedDecline:20,received:1500,allowedLoss:300,
 zones:[{area:1,litres:500},{area:2,litres:500}],maxSpread:100,seasonLitres:8000,seasonLimit:7000,
 requested:false,running:true,feedbackOverdue:true,localHour:23,visit:true,moisture:80,targetMoisture:60,heatTrips:2,
 unsafeAccess:true,phoneUnavailable:true,unknownCause:true,hourCounterGap:true,earthDeviceTrip:true,surgeDeviceFault:true,
 unseenSites:1,unassignedJobs:1,missedJobs:1,deniedAttempts:2};
assert.deepEqual(context({}),{});
assert.equal(reviewContext(x,5000).length,0);
assert.equal(reviewContext(x,0).length,29);
assert.equal(context({...x,litres:0}).energyPerVolumeRatio,undefined);
assert.equal(context({...x,seasonLimit:0}).seasonVolumeRatio,undefined);
assert.equal(context({...x,zones:[{},{}]}).zoneSpreadRatio,undefined);
const hits=new Set([...reviewContext(x,0),...reviewContext({requested:true,running:false,feedbackOverdue:true},1)].map(r=>r.id));
assert.equal(hits.size,30);assert(rules.every(r=>inputs.has(r.key)||hits.has(r.id)));
console.log('PASS all 30 supplemental inputs, stale data and missing denominators');
