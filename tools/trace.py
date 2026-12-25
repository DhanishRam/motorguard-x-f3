from screens_io import *
import json
pairs="""Sustained overload or weak cooling|CT, winding temperature and independent thermal overload
Feeder sag or excessive cable drop|Isolated VT and supply trend
Feeder swell or regulator fault|Isolated VT and independent voltage relay
Rapid feeder variation|Timestamped VT extrema
Open conductor or fuse|Three VTs and CTs, phase relay
Conductors exchanged|Three synchronous voltage channels and sequence relay
Unequal line impedances or winding fault|Three calibrated RMS V and I channels
Excess hydraulic or mechanical load|CT, nameplate and independent overload curve
Inadequate cooling|Insulated winding temperature transmitter
Locked rotor or obstructed pump|Start envelope, CT and independent stall protection
Starter or supply failed|Request, auxiliary contact and current
Rapid cycling or short rest|Retained start history and trusted clock
Energy restored or welded switching device|Independent restart interlock, current and mirror feedback
Coil or feedback disagreement|Independent contact monitor and CT
Intake exposed|Calibrated source level and flow
Abstraction exceeds recharge|Depth time series at matched duty
Fill request persists above target|Tank level and independent high-high cutout
Lost prime or disconnected impeller|Flow transmitter with prime interval
Pump degradation or excess head|Flow reference at matched head
Discharge path rupture|Pressure and flow correlation
Restriction or valve closure|Differential pressure or pressure and flow
Pressure outside pipe limits|Pressure transmitter and independent relief
Delivered volume exceeds plan|Calibrated totalizer and job record
Recharge slower than next demand|Recovery depth series and trusted clock
No remote evidence before travel|Trip log and acknowledged status
After-hours manual checks|Timestamped visit log
Difficult access or hazardous conditions|Site hazard record and local attendance
Feeder unavailable|Isolated supply feedback and UPS
No end condition|Independent run timer and elapsed counter
Sites lack consolidated reporting|Site identity and freshness register
Acknowledgement mistaken for start|Auxiliary, current and request time
Weld or missing confirmation|Mirror feedback, current and independent disconnect
Delayed notification|Event and acknowledgement timestamps
Unassigned field work|Owner and job ledger
Handset or data unavailable|Dedicated RX and local annunciation
Scheduling conflict or loss of supply|Job windows and actual completion
Poor pump efficiency or delivery loss|Qualified energy meter and matched flow
Repeated thermal events|Trip history and winding service record
Missing event context|Event snapshots and calibrated channels
Counter reset or retention loss|Retained hours and trusted time
Log interruption|Monotonic event sequence and outage log
Service interval exceeded|Runtime and dated service schedule
Wear or falling water level|Matched flow, head and source depth
Distribution loss or meter mismatch|Source and delivery totalizers on same interval
Equipment moved or cable cut|Supervised tamper loop and backup
S1 capacitor degradation|Isolated capacitor monitor and operating state
Bearing deterioration|Machine-mounted vibration transducer
Insulation breakdown|Independent residual-current protection and auxiliary trip status
Lightning or switching transient|Coordinated surge protection and health contact
Watering despite soil moisture|Soil probes, crop threshold and weather record
Entrained abrasive particles|Calibrated sand-specific sensor
Untrusted command or wrong operator|Device identity, access list and denial log
Valve stuck or allocation skew|Two position contacts and per-zone volumes
Seasonal withdrawal exceeds plan|Verified seasonal total and allocation""".splitlines()
items=read('Farmer-actions');checks=json.loads(Path('verification/advice.json').read_text())
assert len(pairs)==len(items)==len(checks)==54
results=[]
for i,(x,(cause,hw),rule) in enumerate(zip(items,[p.split('|') for p in pairs],checks),1):
 assert i==int(x['ID'])==rule['id'] and rule['key']==x['Signal']
 cost={37:3000,45:800,46:1500,47:2500,50:4500,51:6000,53:7000}.get(i)
 supplemental=x['Source'].startswith('Supplementary')
 state='External protection only' if i in (48,49) else 'Advisory' if supplemental else 'Partial simulation'
 results.append(dict(ID=i,Problem=x['Problem'],Cause_hypothesis=cause,Proposed_response=x['Response in English'],Hardware=('Gateway + ' if cost else 'Site record / RX + ' if supplemental else 'Panel + ')+hw,Sensors_or_records=hw,Implementation=x['Source']+' via farmer.mjs / '+x['Signal'],Detection=x['Review threshold'],Test=f"Set {x['Signal']} to {rule['limit']} then {rule['limit']+1}. Expect clear then review. Inject invalid values and age 5000 ms. "+x['Open evidence'],Result='11 rule assertions passed. Site test pending.',Failure='Unknown on invalid or stale data. '+('Independent protection must remain active.' if i<=23 or i in (31,32,48,49) else 'Suppress unsupported conclusions.'),Limits=x['Limits'],Additional_INR=str(cost)+' option allowance' if cost else 'Unpriced site input' if supplemental else 'Core assumption, extras unpriced',Closure=x['Open evidence'],Scope=x['Scope'],Status=state,Physical='Unverified'))
save('Traceability',results)
rows=[]
for x in read('Motor-register'):
 i=int(x['ID']);samples=[k for k in read('Rating-check') if int(k['ID'])==i];s=read('Online-evidence')[i-1]
 assert x['Enabled']=='NO' and x['Release']=='HOLD' and s['Model']==x['Model']
 decision=('MCIP FLA only. '+('Reconcile shaft power.' if i in (2,5,7) else 'Need start A.') if i<8 else 'Catalogue screening only. Check winding.' if i<=16 else 'Shop rating. FLA and start unknown.' if i<28 else 'Family proxy only. Code binding missing.')
 if i in (19,20,24,25):decision+=' No F2 grid fit. See CT-window.'
 def col(k):return ' / '.join(t[k] or '?' for t in samples)
 rows.append(dict(ID=i,Brand=x['Brand'],Model=x['Model'],Phase=x['Phase'],HP=x['HP'],kW=col('kW'),V=s['50 Hz V'],Hz=x['Hz'],Full_A=s['Full load A'],Start_A=s['Starting A'],Evidence=s['Start basis'],PF=col('Power factor'),Efficiency_pct=col('Efficiency %'),Cap_uF=x['Catalogue capacitor uF'] or 'Not established / N/A',Starter=x['Starter to verify'],CT_VT=x['Sensor connectors V / I'],Duration='Unknown',Restart=s['Family limits'] or 'Unknown',Review=decision,Needed=x['Blocker'],Enabled='NO',Source=s['OEM data']))
save('Motors',rows)
