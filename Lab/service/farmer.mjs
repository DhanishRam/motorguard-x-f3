// Review only. A Ratio is the measured quantity divided by its approved upper limit.
export const rules=[["thermalRisk","Keep the pump off and request a winding and load check."],
["lowVoltage","Wait for a stable supply and review the low voltage event."],
["highVoltage","Keep the pump off and report persistent high voltage."],
["voltageSwingRatio","Compare supply variation with the site limit before rescheduling."],
["phaseLoss","Request a three-phase supply check."],
["reversePhase","Keep the starter disabled pending a phase order check."],
["imbalance","Request a phase load and supply review."],
["overload","Stop and have the load and protection settings checked."],
["hot","Allow cooling and arrange a temperature investigation."],
["stall","Avoid repeated starts and request a mechanical inspection."],
["failedStarts","Review failed starts in the event log before retrying."],
["startsRatio","Defer the next run until the start window clears."],
["unrequestedRun","Treat the pump as running and request local isolation."],
["feedbackTrip","Treat starter position as uncertain and get local confirmation."],
["sourceLow","Suspend pumping and check source recovery."],
["drawdownRatio","Reduce planned volume and compare the next level reading."],
["tankHigh","End filling and verify tank level locally."],
["noFlow","Stop and check source level and priming."],
["flowDeficitRatio","Compare flow with the commissioned baseline for this zone."],
["leakPattern","Stop and arrange an inspection of the discharge line."],
["restrictionPattern","Request a filter and discharge path inspection."],
["pressureTrip","Suspend delivery and review the pressure record."],
["volumeRatio","End the job and compare metered litres against the allocation."],
["refillTimeRatio","Extend the rest interval and review well recharge."],
["travelKmRatio","Review current remote status before arranging travel."],
["nightVisit","Schedule a daylight inspection and use monitored alerts."],
["unsafeAccess","Avoid the site and request qualified local support."],
["outage","Wait for supply restoration and confirm stopped status."],
["runtimeRatio","End the overdue cycle and verify stop feedback."],
["unseenSites","Check the last update for each offline farm."],
["startUnconfirmed","Check current and starter feedback before any new command."],
["stopUnconfirmed","Assume the pump is running and request immediate local isolation."],
["alarmAgeRatio","Escalate the unacknowledged alert to the duty operator."],
["unassignedJobs","Assign an operator or approve a timed job."],
["phoneUnavailable","Use a paired receiver and confirm the selected farm."],
["missedJobs","Reschedule within the remaining water allocation."],
["energyPerVolumeRatio","Compare metered energy per cubic metre at the same head."],
["repeatHeatTrips","Review repeated heating with a motor service technician."],
["unknownCause","Preserve the trip record and request diagnosis."],
["hourCounterGap","Mark the service interval uncertain and reconcile run hours."],
["historyGaps","Export available events and check storage and power."],
["serviceDue","Arrange the scheduled service and retain the job record."],
["flowDeclineRatio","Compare matched operating points and book a performance check."],
["waterBalanceErrorRatio","Compare delivered and received volume and check both meters."],
["tamper","Verify security remotely and avoid confronting intruders."],
["capacitorAlarm","Request a single-phase starter inspection."],
["vibrationAlarm","Request a bearing and alignment inspection."],
["earthDeviceTrip","Stay clear and have a qualified electrician investigate the external protective trip."],
["surgeDeviceFault","Request inspection of the external surge protector."],
["moistureSurplus","Review soil moisture and rainfall before scheduling irrigation."],
["sandAlarm","Suspend pumping and request a water and intake inspection."],
["deniedAttempts","Review rejected requests and revoke unknown devices."],
["zoneSpreadRatio","Compare litres per area and rebalance zone schedules."],
["seasonVolumeRatio","Suspend further allocation and review seasonal extraction."]].map(([key,action],i)=>({id:i+1,key,action,limit:key.endsWith('Ratio')?1:0}));
export function assess(values,ageMs){
 return rules.map(({id,key,action,limit})=>{
   const v=values?.[key];
   const valid=Number.isFinite(ageMs)&&ageMs>=0&&ageMs<5000&&Number.isFinite(v)&&v>=0;
   return {id,state:!valid?'unknown':v>limit?'review':'clear',action};
 });
}
export function panelInputs(p){
 const x={outage:+!p.power,failedStarts:p.r.failed,historyGaps:p.r.gaps,serviceDue:+(p.r.hours>=p.r.serviceAt)};
 if(!p.power)return x;
 const r=p.r,job=r.active||r.last;
 if(Array.isArray(r.starts))x.startsRatio=r.starts.length/8;
 if(job?.complete&&job.target>0&&job.unit==='L')x.volumeRatio=job.litres/job.target;
 if(job?.complete&&job.target>0&&job.unit==='min')x.runtimeRatio=job.ms/(60000*job.target);
 if(r.events){
   x.repeatHeatTrips=+(r.events.filter(e=>e.code==='trip'&&e.detail==='hot').length>=2);
   x.hourCounterGap=+(r.gaps>0);
   x.unknownCause=+(!!r.trip&&!r.first);
 }
 if(p.feedbackValid&&r.access==='full'&&p.now>=p.coast){
   x.unrequestedRun=+(!p.run&&p.currentPresent&&p.aux);
   x.startUnconfirmed=+!!(r.last&&!r.last.started&&r.last.reason==='contact');
   x.stopUnconfirmed=+!!(!p.run&&(p.currentPresent||p.aux)&&(r.trip&128));
 }
 const t=p.r.trip, v=p.volts, n=p.kind==='T3'?400:230;
 if(v?.length&&v.every(Number.isFinite)){
   x.lowVoltage=+v.some(a=>a<n*.85);x.highVoltage=+v.some(a=>a>n*1.15);
 }
 for(const [k,m] of Object.entries({thermalRisk:14,overload:2,hot:8,stall:4,feedbackTrip:128,sourceLow:16,noFlow:32,pressureTrip:65600,...(p.kind==='T3'?{phaseLoss:256,reversePhase:512,imbalance:1024}:{})}))x[k]=+!!(t&m);
 if(!(t&2048)){
   if(p.r.mode==='fill'&&p.values?.[2]?.q==='good'&&Number.isFinite(p.values?.[2]?.v))x.tankHigh=+(p.values[2].v>=90);
   if(t&32){x.restrictionPattern=+!!(t&64);x.leakPattern=+!!(t&65536);}
 }
 if(['healthy','tamper','cable','capacitor','vibration','sand'].includes(p.diag)){
   x.tamper=+['tamper','cable'].includes(p.diag);
   x.vibrationAlarm=+(p.diag==='vibration');x.sandAlarm=+(p.diag==='sand');
   if(p.kind==='S1')x.capacitorAlarm=+(p.diag==='capacitor');
 }
 return x;
}
export function guidance(p){return assess(panelInputs(p),0).filter(a=>a.state==='review').map(a=>[a.id,a.action])}

