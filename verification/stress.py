"""Hypothetical motor stress cases only. Never write them to the release register."""
from pathlib import Path
import math,csv,subprocess,json
from motor_fit import gain,channels
base=Path(__file__).resolve().parents[1]
def read(name):
 with (base/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,rows):
 with (base/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
for b in ['S1','T3']:channels(base,read('All-pins.csv'),b)
assert all(m['Enabled']=='NO' for m in read('Motor-register.csv'))
panel=(base/'Lab/service/panel.mjs').read_text(encoding='utf8')
assert 'a=>a>40' in panel and 'a=>a>18' in panel
z={20:66.2,50:26.4,100:13.18,150:8.79,200:6.58,250:5.26}
rows=[];tests=[];summary=[]
for m in read('Kirloskar-11.csv'):
 i=int(m['ID']);v=int(m['50 Hz V']);b=m['Board'];ph=1 if b=='S1' else math.sqrt(3)
 assert m['Release']=='HOLD' and m['Starting A']=='Unknown'
 amps=[float(m['HP'])*746/(v*ph*eff*pf) for eff,pf in [(.90,.90),(.80,.80),(.65,.65)]]
 worst=10*amps[-1]
 sizes=[s for s in z if s>=worst*1.10 and amps[0]*.25>=.01*s]
 pairs=[]
 for label,run in zip(['90/90','80/80','65/65'],amps):
  for mult in (4,6,8,10):
   start=run*mult
   for size,ohm in z.items():
    span=.333*gain(1800,1800,ohm)/size
    pk=math.sqrt(2)*span*start
    ok=start*1.1<=size and run*.25>=size*.01
    row={'ID':i,'Model':m['Model'],'Board':b,'Efficiency and PF percent':label,'Multiple':mult,'Estimated full A':round(run,3),'Assumed start A':round(start,3),'Trial CT A':size,'Test':'Simulated' if ok else 'Outside screening range','Quarter load counts':round(.25*run*span*4096/3.3,3),'ADC min V':'','ADC max V':'','RMS error counts':'','Release':'HOLD'}
    if ok:
     assert 1.525>pk*1.1
     row['ADC min V']=round(1.65-pk*1.10,4);row['ADC max V']=round(1.65+pk*1.10,4)
     tests.append(dict(board=b,id=i,voltage=v,v=[],i=[span*a for a in (.25*run,run,start,start*1.1)]))
     pairs.append(row)
    rows.append(row)
 assert len(pairs)>0
 summary.append({'ID':i,'Model':m['Model'],'Board':b,'V':v,'HP':m['HP'],'Estimated FLA A at 80/80':round(amps[1],2),**{str(k)+'x test A':round(amps[1]*k,2) for k in [4,6,8,10]},'Highest assumed A':round(worst,2),'First CT covering grid A':sizes[0] if sizes else 'None','Trial pairs simulated':len(pairs),'Lab comparison at 4x central':('Stall input' if amps[1]*4>40 else 'Overload input' if amps[1]*4>18 else 'Below flags'),'Evidence':'Hypothetical only','Release':'HOLD'})
assert len(rows)==792 and len(summary)==11
out=json.loads(subprocess.check_output(['node',str(base/'verification/signal-sweep.cjs'),str(len(tests))],input=json.dumps(tests).encode()))
valid=[r for r in rows if r['Test']=='Simulated']
for r,x in zip(valid,out['rows'],strict=True):
 assert r['ID']==x['id']
 r['RMS error counts']=round(x['Ierror'],5)
save('Kirloskar-estimates.csv',summary)
save('review/CT-trials.csv',rows)
print('Simulated',len(valid),'of',len(rows),'pairs in',out['iFrames'],'frames. No physical approvals.')



