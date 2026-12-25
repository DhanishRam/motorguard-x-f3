"""Offline fit review. No output from this file enables a motor or sets trip thresholds."""
from math import pi,sqrt,hypot
import csv
from collections import Counter
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def r(x):return round(x,4)
def gain(series,lower,z=0):
 return lower/hypot(series+z+lower,2*pi*50*100e-9*(series+z)*lower)
def channels(root,proof,b):
 n={p['Component']+'.'+p['Pin']:p['Pad'] for p in proof if p['Board']==b}
 values={p['ref']:p['value'] for p in read(root/f'CAD/MGX-{b}-F3/engineering/BOM.csv')}
 assert values['U1']=='STM32G030K8T6' and values['U4']=='TLV9001'
 for i,pin in enumerate([7,8,15,16,11,12][:2 if b=='S1' else 6]):
  v=i%2==0
  ch=('V' if v else 'I')+str(i//2+1)
  a,d,c,j=f'R{10+i*2}',f'R{11+i*2}',f'C{10+i}',f'J{4+i}'
  assert values[a]==('10k 0.1%' if v else '1k8 0.1%') and values[d]==('1k 0.1%' if v else '1k8 0.1%') and values[c]=='100n'
  assert n[j+'.1']==n[a+'.1']=='SEC_'+ch
  assert n[j+'.2']==n[d+'.2']==n['U4.1']==n['U4.4']=='VMID'
  assert n[a+'.2']==n[d+'.1']==n[c+'.1']==n['U1.'+str(pin)]=='ADC_'+ch
  assert n[c+'.2']=='GND'
 assert n['J11.1']=='RUN_REQ' and n['J11.2']=='WD_PULSE' and n['J11.3']=='AUX_FB' and n['J11.4']=='FAULT_IN'
 for i in range(2):
  q,u,s,j='Q'+str(i+3),'U'+str(i+7),'R'+str(i+43),'J'+str(i+26)
  assert n[q+'.1']==['RUN_REQ','PERMIT'][i] and n[q+'.2']=='GND'
  assert n[q+'.3']==n[u+'.2']==f'K{i}' and n[u+'.1']==n[s+'.2']==f'LED{i}'
  assert n[s+'.1']=='V33' and values[s]=='330R' and values[u]=='TLP222A'
  assert n[j+'.1']==n[u+'.3'] and n[j+'.2']==n[u+'.4']
 return ('J4 / J5' if b=='S1' else 'J4 J6 J8 / J5 J7 J9')
def evaluate(root,rows,proof,save):
 pts=read(root/'review/OEM-points.csv')
 assert len(pts)==50 and len(set((p['ID'],p['V']) for p in pts))==50
 ports={b:channels(root,proof,b) for b in ['S1','T3']}
 cases=[];register=[];requests=[]
 for row in rows:
  i=int(row['ID']);b=row['Target'].split()[0]
  assert b==('S1' if row['Phase']=='Single' else 'T3')
  g=[p for p in pts if int(p['ID'])==i]
  assert g and all((p['Model'],p['HP'],p['Phase'],p['Hz'])==(row['Model'],row['HP'],row['Phase'],'50') for p in g)
  assert row['Enabled']=='NO' and row['Release']=='HOLD'
  ref=g[-1];family=i>=28
  if family:
   assert ref['CurrentBasis']=='Family starting current' and ref['V']=='415'
   row.update({'Catalogue V at review point or operating band':'415 V table / 300–415 V family band','Voltage evidence':ref['Evidence'],'Catalogue full load A':ref['FullLoadA'],'Locked rotor or IA A':ref['StartA'],'Type':'Family starting A','Multiple':r(float(ref['StartA'])/float(ref['FullLoadA']))})
   peak=sqrt(2)*.333*gain(1800,1800)*float(ref['StartA'])/float(ref['FullLoadA'])
   row.update({'F2 ideal ADC min V':r(1.65-peak),'F2 ideal ADC max V':r(1.65+peak),'F2 screening':'Family proxy within ideal rails' if peak<1.65 else 'Clips'})
  else:assert str(int(ref['V']))+' V'==row['Catalogue V at review point or operating band']
  if 20<=i<=25:row['Blocker']='Resolve conflicting voltage text, '+row['Blocker']
  if 17<=i<=27:row['Blocker']='Full-load current, '+row['Blocker']
  if family:row['Blocker']='Confirm actual winding, voltage, running and starting currents, nameplate, '+row['Blocker'].split('nameplate, ')[-1]
  if 17<=i<=27:row['Voltage evidence']=ref['Evidence']
  band=' / '.join(p['V'] for p in g)
  start=ref['StartA'];fl=ref['FullLoadA']
  status=('Family curve only' if family else 'Catalogue start data' if start else 'Start current missing' if fl else 'Run and start missing')
  # Pick one example sensor range per profile across every tested voltage point.
  # Stay at or below the rated primary current during the published start.
  size=None
  if start:
   maxa=max(float(p['StartA']) for p in g)
   size=next(k for k in (20,50,100,150) if k>=maxa)
  results=[]
  for p in g:
   v=int(p['V']);vt=230 if b=='S1' else 415
   # Low-impedance ideal 6 V secondary at the specified reference voltage.
   vs=6*v/vt
   ac=vs*gain(10000,1000)
   # Sensitivity case only. 3.15 V logic, 50 mV midpoint error, 10% extra amplitude,
   # ignore filtering and allow 0.1% divider spread. No claim of absolute limits.
   vmargin=3.15/2-.05-sqrt(2)*vs*1.10*1001/(9990+1001)
   assert vmargin>0
   case=dict(ID=i,Model=p['Model'],Board=b,Hz=50,Reference_V=v,Source_scope=p['Evidence'],Full_load_A=p['FullLoadA'] or 'Unknown',Start_A=p['StartA'] or 'Unknown',Current_data=p['CurrentBasis'],VT_reference_V=vt,VT_secondary_Vrms=r(vs),VT_ADC_min_V=r(1.65-sqrt(2)*ac),VT_ADC_max_V=r(1.65+sqrt(2)*ac),VT_scenario_margin_V=r(vmargin))
   metrics=['Unknown']*8
   if size:
    conduct={20:66.2,50:26.4,100:13.18,150:8.79}[size]
    h=gain(1800,1800,conduct)
    f=float(p['FullLoadA']);s=float(p['StartA'])
    span=.333*h/size
    peak=sqrt(2)*span*s
    # 1% assumed upper resistor, 0.1% lower, zero source Z and 10% higher signal
    margin=3.15/2-.05-sqrt(2)*.333*1.1*s/size*1001/(999+1001)
    assert .01<=f/size<=1 and s<=size and margin>0
    metrics=[size,conduct,r(100*(1-h/gain(1800,1800))),r(span*f*4096/3.3),r(span*f*.25*4096/3.3),r(1.65-peak),r(1.65+peak),r(margin)]
   case.update(zip('CT_example_A CT_source_ohm Loading_loss_pct FLA_counts_rms Quarter_FLA_counts_rms Start_ADC_min_V Start_ADC_max_V CT_scenario_margin_V'.split(),metrics))
   case.update(Fit=status,Release='HOLD',Source=p['ElectricalSource'])
   cases.append(case);results.append(case)
  row.update({'All review points V':band,'Hz':50,'Source detail':ref['ElectricalSource'],'Notes':ref['Notes'],'Catalogue capacitor uF':ref['Capacitors_uF'],'Example CT A':size or 'Unknown','Sensor connectors V / I':ports[b]})
  register.append({'ID':i,'Model':row['Model'],'Board':b,'HP':row['HP'],'Phase':row['Phase'],'50 Hz V':band,'Current evidence':status,'FLA A at last V':fl or 'Unknown','Starting A at last V':start or 'Unknown','Example CT A':size or 'Pending','Evidence limits':ref['Notes'] or ref['Evidence'],'Remaining':row['Blocker'],'Release':'HOLD','Source':ref['ElectricalSource']})
  requests.append(dict(ID=i,Model=row['Model'],HP=row['HP'],Phase=row['Phase'],Board=b,Missing=row['Blocker'],Nameplate_reference='',Rated_V='',Hz='',Rated_A='',Starting_A='',Start_time_s='',Starter_and_leads='',Coil_V_AC_DC='',Supervisor_and_feedback='',Protection_approval='',CT_model_range_and_test='',VT_model_range_and_test='',Duty_and_rest='',Calibrations='',Reviewer_and_date='',Status='HOLD'))
 assert len(cases)==50 and len(register)==len(requests)==30
 assert Counter(x['Current evidence'] for x in register)=={'Catalogue start data':9,'Family curve only':3,'Start current missing':7,'Run and start missing':11}
 assert sum(x['CT_example_A']!='Unknown' for x in cases)==22
 save('Motor-fit.csv',register);save('Operating-points.csv',cases)
 # Never overwrite measurements entered by the user.
 if not (root/'review/Field-evidence.csv').exists():save('review/Field-evidence.csv',requests)
 print('Motor review: 30 phase mappings, 50 voltage cases, 22 current cases including three family proxies. All disabled.')


 import json,subprocess
 v=json.loads(subprocess.check_output(['node',str(root/'verification/frames.cjs')],input=json.dumps(cases).encode()))
 save('Frame-results.csv',v.pop('output'))
 print(v)
 (root/'verification/frame-summary.json').write_text(json.dumps(v,indent=2))
