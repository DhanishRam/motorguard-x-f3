"""Offline motor interface checks. None of the generated values configures hardware."""
import csv, math, json, sys, subprocess, hashlib, tempfile
from pathlib import Path
from motor_fit import channels,gain
base=Path(__file__).resolve().parents[1]
def read(file):
 with (base/file).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(file,rows):
 with (base/file).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
motors=read('Online-evidence.csv')
pins=read('All-pins.csv')
ratings=read('Rating-check.csv')
op=read('Operating-points.csv')
log={int(r['ID']):r for r in read('review/Start-search.csv')}
assert len(motors)==30 and len(pins)==911 and len(op)==len(ratings)==50
assert set(log)==set(range(1,8))|set(range(17,28))
ports={b:channels(base,pins,b) for b in ('S1','T3')}
rx={p['Component']+'.'+p['Pin']:p['Pad'] for p in pins if p['Board']=='RX'}
assert len(rx)==199 and not any(n.startswith(('ADC_I','ADC_V','RUN_REQ','PERMIT','SEC_','OP0','OP1')) for n in rx.values())
for key,val in {'J4.1':'LTE_TX','J4.2':'LTE_RX','J4.3':'GND','U1.9':'LTE_TX','U1.10':'LTE_RX','U1.14':'STOP_N','U1.15':'START_N'}.items():
 assert rx[key]==val
manual='https://shaktipumps.com/wp-content/uploads/2025/09/Submersible-Pump-QF-Installation-Manual__L18_Dt-06-Sep-2025.pdf#page=5'
old='https://shaktipumps.com/wp-content/uploads/2025/04/4_MCIP_MOTOR_PRODUCT_CATALOGUE.pdf#page=7'
if '--captures' in sys.argv:
 import pdfplumber
 cache=Path(tempfile.gettempdir())/'mgx-F1-catalog-audit'
 for name,sha in [('MCIP2023.pdf','3cba0b49950c38435c8923cad5cae501ef964dee4f0cdff91f85bb60cdfcd494'),
  ('xtra0.pdf','5e154cf0667fc5b3d2d081d1d4ae831e24eaaa43c2fcaa3af2794d0dd4546cf9'),
  ('xtra1.pdf','c4c74784df2673589ba661305b1dcb382390d97366409d6c24e4eac3d53fd5db')]:
  assert digest(cache/name)==sha
 with pdfplumber.open(cache/'MCIP2023.pdf') as doc:
  tables=[doc.pages[k].extract_text().splitlines() for k in (5,6)]
  for r in ratings[:17]:
   table=tables[int(r['Phase']=='Three')]
   pos=next(j for j,s in enumerate(table) if s.startswith(r['Model']+' '))
   v=int(r['V at 50 Hz'])
   index=pos+{230:0,380:-1,400:0,415:1}[v]
   line=table[index].split()
   d=line[line.index(str(v)):]
   assert [float(d[j]) for j in [1,2,5,8]]==[float(r[k]) for k in ('rpm','Full load A','Efficiency %','Power factor')]
 with pdfplumber.open(cache/'xtra1.pdf') as doc:
  chart=doc.pages[7].extract_text()
  assert '9000024908' in chart and '9000024978' not in chart
  assert all(m['Model'] in chart for m in motors[:7] if m['ID']!='2')
 print('17 MCIP points matched to prior publication. 6 codes found in QF combinations.')
reconcile=[];cases=[];tests=[];summary=[]
for i,m in enumerate(motors,1):
 b=m['Board'];family=i>=28
 assert m['ID']==str(i) and m['Release']=='HOLD' and b==('S1' if m['Phase']=='Single' else 'T3')
 g=[r for r in ratings if int(r['ID'])==i]
 if i in log:assert (log[i]['Model'],log[i]['Lookup code'])==(m['Model'],m['OEM lookup code'])
 assert all((p['Starting A']=='')==(i in log) for p in g)
 # Apply a family range only as a test. KBL entries have no motor-specific simulation.
 high=max([float(p['Full load A'])*6 if i<=7 else float(p['Starting A'] or 0) for p in g])
 size=next((s for s in (20,50,100,150) if s>=high),None) if high else None
 scope=('Sensitivity only, QF code differs' if i==2 else 'QF family scenario' if i<=7 else
        'Locked rotor' if i<=14 else 'IA by kW' if i<=16 else 'Unknown' if i<=27 else 'Waterman family only')
 local=[]
 for p in g:
  v=int(p['V at 50 Hz'])
  src=next(c for c in op if c['ID']==p['ID'] and int(c['Reference_V'])==v)
  assert src['Board']==b and src['Model']==p['Model']==m['Model']
  assert (src['Start_A'],src['Full_load_A'])==(p['Starting A'] or 'Unknown',p['Full load A'] or 'Unknown')
  if p['Review flag']:
   assert i in (2,5,7) and v==415
   kw,I,e,pf=[float(p[k]) for k in ['kW','Full load A','Efficiency %','Power factor']]
   factor=math.sqrt(3)*v/100000
   out=factor*I*e*pf
   low=factor*(I-.05)*(e-.5)*(pf-.005)
   hi=factor*(I+.05)*(e+.5)*(pf+.005)
   assert low>kw and abs((out/kw-1)*100-float(p['Output difference %']))<=.005
   reconcile.append({'ID':i,'Model':p['Model'],'V':v,'Published kW':kw,'Published A':I,'Efficiency %':e,'PF':pf,'Computed kW':round(out,4),'Difference %':p['Output difference %'],'Rounding low kW':round(low,4),'Rounding high kW':round(hi,4),'Minimum excess %':round(100*(low/kw-1),2),'Equivalent A for diagnosis only':round(kw/(factor*e*pf),3),'Conclusion':'Both editions agree. Display rounding alone insufficient. Retain published current for simulation only.','Earlier edition':old,'Later edition':p['Source'],'Release':'HOLD'})
  # Fixed +/−10% signal stimulus on all VTs. This does not specify a motor voltage band.
  volt=6*v/(230 if b=='S1' else 415)*gain(10000,1000)
  assert abs(float(src['VT_ADC_min_V'])-(1.65-math.sqrt(2)*volt))<.000051
  stim=[];lo=hi=mn=mx=quarter=margin=''
  if size:
   f=float(p['Full load A'])
   if i<=7:lo,hi=round(4*f,2),round(6*f,2)
   else:
    lo=hi=float(p['Starting A'])
    assert int(src['CT_example_A'])==size
   assert .01*size<=f*.25<=f<=lo<=hi<=size
   z={20:66.2,50:26.4,100:13.18,150:8.79}[size]
   transfer=.333*gain(1800,1800,z)/size
   stim=[a*transfer for a in sorted(set([.25*f,f,lo,hi]))]
   quarter=round(stim[0]*4096/3.3,2)
   pk=math.sqrt(2)*stim[-1]
   mn,mx=round(1.65-pk,4),round(1.65+pk,4)
   margin=round(3.15/2-.05-math.sqrt(2)*.333*1.1*hi/size*1001/2000,4)
   assert margin>0
  alt='';altlow='';stress='';flag=''
  if size:
   stress=round(hi*1.10,3)
   # Compare against nominal current, not saturation or peak-current capability.
   alt=next(s for s in (20,50,100,150) if s>=high*1.1)
   flag='Compare larger CT' if alt>size else 'Within example rating'
   hz={20:66.2,50:26.4,100:13.18,150:8.79}[alt]
   step=.333*gain(1800,1800,hz)/alt
   assert f*.25>=.01*alt and stress<=alt
   altlow=round(step*.25*f*4096/3.3,2)
   stim.append(stress*step)
   if alt!=size:stim.extend([step*f*.25,step*f])
  tests.append(dict(board=b,id=i,voltage=v,v=[volt*.9,volt,volt*1.1],i=stim))
  item={'ID':i,'Model':m['Model'],'Board':b,'V':v,'Current basis':scope,'Full load A':p['Full load A'] or 'Unknown','Test low A':lo,'Test high A':hi,'CT example A':size or 'Pending','Quarter load counts RMS':quarter,'Start ADC min V':mn,'Start ADC max V':mx,'CT stress margin V':margin,'VT stress margin V':src['VT_scenario_margin_V'],'Release':'HOLD','Data source':p['Source'],'Scenario source':manual if i<=7 else ''}
  item.update({'High plus 10% A':stress,'Headroom review':flag,'Stress CT example A':alt,'Stress CT quarter load counts RMS':altlow})
  cases.append(item);local.append(item)
 check='Resolve 415 V published power mismatch' if i in (2,5,7) else ''
 if i==6:check='Resolve pump combination and 5 vs 5.5 HP label'
 if i in range(17,28):check=log[i]['Result']
 if i>=28:check='Confirm 415 V winding, current and permissible voltage'
 if i in (15,16):check='Confirm single cable and kW match'
 if not check:check='Confirm starter, nameplate and measured start'
 summary.append({'ID':i,'Brand':m['Brand'],'Model':m['Model'],'Phase':m['Phase'],'Board':b,'50 Hz V':m['50 Hz V'],'S1':'Modelled' if b=='S1' else 'Phase mismatch','T3':'Modelled' if b=='T3' else 'Phase mismatch','RX':'Receiver only','Voltage inputs / current inputs':ports[b],'Voltage test':'Within model','Current test':scope,'Highest test A':round(high,2) if size else 'Unknown','CT example A':size or 'Pending','Stress CT example A':local[0]['Stress CT example A'],'Headroom review':local[0]['Headroom review'],'Current result':'Within model' if size else 'No motor current test','Open issue':check,'Direct motor power':'Unsupported','Release':'HOLD','Reference':m['OEM data']})
data=json.loads(subprocess.check_output(['node',str(base/'verification/signal-sweep.cjs')],input=json.dumps(tests).encode()))
assert len(data['rows'])==len(cases)==50 and len(summary)==30 and len(reconcile)==3
for c,r in zip(cases,data['rows']):
 assert (c['ID'],c['V'])==(r['id'],r['V'])
 c['VT max sampling error counts']=round(r['Verror'],4)
 c['CT max sampling error counts']=round(r['Ierror'],4) if r['Ierror'] is not None else ''
assert sum(x['Current result']=='Within model' for x in summary)==19
assert sum(bool(x['Test high A']) for x in cases)==39
assert [x['ID'] for x in summary if x['Headroom review']=='Compare larger CT']==[5,8,12]
save('Motor-compatibility.csv',summary)
save('Input-sweep.csv',cases)
save('Shakti-reconciliation.csv',reconcile)
print('Offline only. 50 V points and 39 current scenarios. 3 discrepancies retained.')
print('ADC frames',data['vFrames'],'voltage',data['iFrames'],'current')

