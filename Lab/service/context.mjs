// Aggregate inputs must refer to a matched site, job and time window.
// Never infer acknowledgement, protection or travel safety from missing data.
import {assess} from './farmer.mjs';
export function context(x){
 const v={},ok=(...a)=>a.every(t=>Number.isFinite(t)&&t>=0);
 function ratio(key,n,d){
   if(ok(n,d)&&d>0)v[key+'Ratio']=n/d;
 }
 const {minV,maxV,referenceFlow,flow,litres,received,depthStart,depthEnd}=x;
 if(ok(minV,maxV)&&maxV>=minV)ratio('voltageSwing',maxV-minV,x.allowedSwingV);
 ratio('starts',x.starts,x.maxStarts);
 if(ok(depthStart,depthEnd))ratio('drawdown',Math.max(0,depthStart-depthEnd),x.allowedDrop);
 if(ok(referenceFlow,flow))ratio('flowDeficit',Math.max(0,referenceFlow-flow),x.allowedDeficit);
 ratio('volume',litres,x.targetLitres);
 ratio('refillTime',x.recoveryMinutes,x.maxRecoveryMinutes);
 ratio('travelKm',x.distanceKm,x.maxKm);
 ratio('runtime',x.runSeconds,x.maxSeconds);
 ratio('alarmAge',x.unacknowledgedSeconds,x.maxAlarmSeconds);
 if(ok(litres,x.kWh)&&litres>0)ratio('energyPerVolume',1000*x.kWh/litres,x.maxKWhPerM3);
 if(ok(x.oldFlow,x.newFlow))ratio('flowDecline',Math.max(0,x.oldFlow-x.newFlow),x.allowedDecline);
 if(ok(litres,received))ratio('waterBalanceError',Math.abs(litres-received),x.allowedLoss);
 if(Array.isArray(x.zones)&&x.zones.length>=2&&x.zones.every(z=>z&&ok(z.litres,z.area)&&z.area>0)){
   const rates=x.zones.map(z=>z.litres/z.area);
   ratio('zoneSpread',Math.max(...rates)-Math.min(...rates),x.maxSpread);
 }
 ratio('seasonVolume',x.seasonLitres,x.seasonLimit);
 if(typeof x.requested==='boolean'&&typeof x.running==='boolean'){
   v.unrequestedRun=+(!x.requested&&x.running);
   if(x.feedbackOverdue===true){
     v.startUnconfirmed=+(x.requested&&!x.running);
     v.stopUnconfirmed=v.unrequestedRun;
   }
 }
 if(Number.isInteger(x.localHour)&&ok(x.localHour)&&x.localHour<24&&typeof x.visit==='boolean')
   v.nightVisit=+(x.visit&&(x.localHour<6||x.localHour>=18));
 if(ok(x.moisture,x.targetMoisture)&&x.moisture<=100&&x.targetMoisture<=100)v.moistureSurplus=+(x.moisture>x.targetMoisture);
 if(Number.isInteger(x.heatTrips)&&ok(x.heatTrips))v.repeatHeatTrips=+(x.heatTrips>1);
 for(const k of ['unsafeAccess','phoneUnavailable','unknownCause','hourCounterGap','earthDeviceTrip','surgeDeviceFault'])
   if(typeof x[k]==='boolean')v[k]=+x[k];
 for(const k of ['unseenSites','unassignedJobs','missedJobs','deniedAttempts'])
   if(Number.isSafeInteger(x[k])&&x[k]>=0)v[k]=x[k];
 return v;
}
export const reviewContext=(x,age)=>assess(context(x),age).filter(r=>r.state==='review');

