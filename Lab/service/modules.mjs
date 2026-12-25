// Decoded, read-only lab observations. No device addresses, drivers or actuator commands.
export function assess(kind,m,now,limits){
 const fresh=m && Number.isFinite(m.stamp) && now>=m.stamp && now-m.stamp<limits.maxAge;
 const closed=key=>fresh && m[key]===true;
 const valid=(v,max)=>fresh&&Number.isFinite(v)&&v>=0&&v<=max;
 const alert=(v,max)=>!valid(v,Number.MAX_SAFE_INTEGER)?null:v>max;
 const advice=valid(m?.soil,100)&&valid(m?.rain,100)?
    {moisture:m.soil,rainProbability:m.rain,review:m.soil<limits.soilMin&&m.rain<limits.rainMax}:null;
 const zones=['zoneA','zoneB'];
 return {
  meter:valid(m?.kWh,1e9)?m.kWh:null,
  tamper:fresh&&typeof m.loopClosed==='boolean'?!m.loopClosed:null,
  vibration:alert(m?.speedRms,limits.vibrationMax),
  capacitor:kind==='S1'&&valid(m?.microfarads,1e5)?
   Math.abs(m.microfarads-limits.capNominal)>limits.capTolerance:null,
  advice,sand:closed('sandSpecific')?alert(m.sandMgL,limits.sandMax):null,
  path:!!fresh&&zones.includes(m.selected)&&m.valveLink===true&&
    zones.every(z=>m[z]===(z===m.selected))
 };
}
export const demoLimits={maxAge:1000,soilMin:40,rainMax:30,vibrationMax:5,capNominal:40,capTolerance:4,sandMax:20};
export function fixture(panel,now){
 const d=panel.diag,v=panel.valve;
 const m={stamp:now,selected:panel.r.branch,valveLink:v!=='lostValve',
   zoneA:v==='open'||v==='stuckValve',zoneB:v==='openB'||v==='stuckValve',
   kWh:panel.meter==='connected'?panel.energy:null,
   loopClosed:panel.tamperOk,speedRms:d==='vibration'?7:2,microfarads:d==='capacitor'?28:40,
   soil:36,rain:10,sandSpecific:true,sandMgL:d==='sand'?25:1};
 const r=assess(panel.kind,m,now,demoLimits);
 if(d==='adviceStale'||d==='absent')r.advice=null;
 return r;
}
