"""Shared ngspice transient via installed KiCad library. No vendor macromodel."""
import ctypes as c,os,csv
from pathlib import Path
lib=c.CDLL(os.getenv('NGSPICE_LIB','/Applications/KiCad/KiCad.app/Contents/Frameworks/libngspice.0.dylib'))
class Vec(c.Structure):
 _fields_=[('name',c.c_char_p),('kind',c.c_int),('flags',c.c_short),('real',c.POINTER(c.c_double)),('complex',c.c_void_p),('length',c.c_int)]
out=[]
@c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
def log(x,i,y):
 out.append(x.decode(errors='ignore'));return 0
lib.ngGet_Vec_Info.restype=c.POINTER(Vec)
assert lib.ngSpice_Init(log,None,None,None,None,None,None)==0
def vec(name):
 v=lib.ngGet_Vec_Info(name.encode()).contents
 return list(v.real[:v.length])
rows=[]
for title,cuf,r,esr,ind,v in [('F2 nominal cap',22,.12,.04,1,5),('Biased cap',11,.12,.04,1,5),('Candidate',680,.045,.025,.3,5),('Candidate low line',680,.045,.025,.3,4.75),('Long lead',680,.2,.06,3,5)]:
 deck=f"""MGX load step {title}
Vsrc src 0 {v}
Rpath src n {r}
Lpath n rail {ind}u
Resr rail cap {esr}
Cbulk cap 0 {cuf}u
Iburst rail 0 pulse(0.1 2.1 10u 1u 1u 1m 3m)
Vpull high 0 3.3
Rbus high bus 2727
Cbus bus 0 400p IC=0
Vct sig 0 sin(0 1 50)
Rtop sig adc 1800
Rbot adc 0 1800
Cfilter adc 0 100n
.tran 0.1u 2m 0 0.1u uic
.ic v(n)={v} v(rail)={v-r*.1} v(cap)={v-r*.1}
.end"""
 p=Path('engineering/spice');p.mkdir(exist_ok=True)
 (p/(title+'.cir')).write_text(deck+'\n')
 lines=deck.splitlines();arr=(c.c_char_p*(len(lines)+1))(*(x.encode() for x in lines),None)
 assert lib.ngSpice_Circ(arr)==0 and lib.ngSpice_Command(b'run')==0
 t,y,b=map(vec,['time','rail','bus']);assert t[-1]>.00199
 def cross(target):
  i=next(i for i,x in enumerate(b) if x>target)
  return t[i-1]+(target-b[i-1])*(t[i]-t[i-1])/(b[i]-b[i-1])
 rise=(cross(2.31)-cross(.99))*1e9
 assert abs(rise-924.25)<12,rise
 m=min(z for x,z in zip(t,y) if x>1e-5)
 rows.append([title,v,cuf,r,esr,ind,round(m,4),round(max(y),4),round(v-m,4),round(rise,2),'Review' if m<4.75 else 'Within assumed floor'])
 lib.ngSpice_Command(b'destroy all')
assert not any('error' in x.lower() for x in out),out[-8:]
with open('reports/Spice.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['Scenario','Source V','Effective uF','Path ohm','ESR ohm','L uH','Minimum V','Peak V','Drop V','I2C ns','Status']);w.writerows(rows)
print(*rows,sep='\n')

# Independent repeated-burst screen. Use the operating point so series current
# starts at 100 mA. An ideal constant-voltage source offset shifts all rail
# samples by that same amount in this linear model.
from itertools import product
from screens_io import save
def burst(cuf,r,esr,ind,source,step):
 circuit=f"""MGX repeated CELL5 diagnostic
V1 s 0 {source}
R1 s a {r/1000}
L1 a load {ind}u
R2 load cap {esr/1000}
C1 cap 0 {cuf}u
I1 load 0 PULSE(0.1 2.1 20u 1u 1u 1m 2m)
.tran {step}u 6m 0 {step}u
.end"""
 lines=circuit.splitlines()
 arr=(c.c_char_p*(len(lines)+1))(*(x.encode() for x in lines),None)
 assert lib.ngSpice_Circ(arr)==0 and lib.ngSpice_Command(b'run')==0
 t,y=vec('time'),vec('load')
 assert t[-1]>=.005999 and len(t)==len(y) and abs(y[0]-(source-.0001*r))<.00001
 assert abs(y[-1]-y[0])<.001
 lo,hi=min(y),max(y)
 assert abs(y[min(range(len(t)),key=lambda i:abs(t[i]-.00495))]-(source-.0021*r))<.001
 lib.ngSpice_Command(b'destroy all')
 return lo,hi,circuit
grid=[];validation=0
for cuf,r,esr,ind in product([22,220,470,680],[30,45,60],[10,25,40],[.15,.3,.6]):
 lo,hi,deck=burst(cuf,r,esr,ind,5,.2)
 if (r,esr,ind) in [(45,25,.3),(60,40,.6)]:
  for v in [4.95,5.05]:
   l,h,_=burst(cuf,r,esr,ind,v,.05)
   assert max(abs(l-lo-v+5),abs(h-hi-v+5))<.001
   validation+=1
 if (cuf,r,esr,ind)==(470,60,40,.6):Path('engineering/spice/Repeated.cir').write_text(deck+'\n')
 grid.append(dict(Effective_uF=cuf,Loop_mOhm=r,ESR_mOhm=esr,L_uH=ind,
  Low_at_4V95=round(lo-.05,5),High_at_5V05=round(hi+.05,5),
  Source_min_V=round(4.75+5-lo,5),Source_max_V=round(5.25+5-hi,5),
  Margin_mV=round(1000*min(lo-4.8,5.2-hi),2),Screen='Within' if lo>=4.8 and hi<=5.2 else 'Review'))
assert len(grid)==108 and validation==16 and not any('error' in s.lower() for s in out)
save('Burst-grid',grid)
for cap in sorted(set(w['Effective_uF'] for w in grid)):
 group=[w for w in grid if w['Effective_uF']==cap]
 print('Repeated',cap,'uF',sum(w['Screen']=='Within' for w in group),'of',len(group),'within. Worst margins mV',min(w['Margin_mV'] for w in group),'range V',min(w['Low_at_4V95'] for w in group),max(w['High_at_5V05'] for w in group))
print(validation,'finer step low/high repeats within 1 mV')
