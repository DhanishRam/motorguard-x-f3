"""Proposed DC backup bus only. Bound hold-up under constant-power demand."""
from screens_io import *
from itertools import product
rows=[]
for vin,c,delay,esr,peak,eff in product([10,12,14.6],[47,100,220,470],[5,50,100,500,1000],[25,75],[2.1,2.5],[.70,.78]):
 # Assumed worst live board AUX, full display and independent LTE branch.
 # Constant bus power proxy, single conservative ESR step at minimum bus.
 p=5.25*(peak+.65)/eff;floor=8.
 max_i=p/floor
 start=vin-max_i*esr/1000
 limit=c*(start**2-floor**2)/(2*p)
 vf=m.sqrt(max(0,start**2-2*p*delay/c))
 assert (vf>=floor)==(limit>=delay)
 # Independent fixed-step numerical check to crossing or evaluated endpoint.
 y=start;dt=min(delay,limit)/2048
 for _ in range(2048):y-=dt*p/(y*c)
 assert abs(y-max(vf,floor))<.002
 rows.append(dict(Pretransfer_V=vin,Effective_uF=c,Deadtime_us=delay,ESR_mOhm=esr,Modem_A=peak,Efficiency=eff,
  Input_W=r(p),Max_A_at_floor=r(max_i),Hold_limit_us=r(limit),End_V=r(vf) if vf>=floor else 'Outside model',Screen='Within' if vf>=floor else 'Miss'))
save('Transfer',rows)
def window(c):return min(x['Hold_limit_us'] for x in rows if x['Effective_uF']==c)
assert window(220)>100 and window(100)<100
print('PASS',len(rows),'DC transfer bounds checked against numerical integration, minimum microseconds',[(c,window(c)) for c in (47,100,220,470)])
# Add source regulation tolerance to prior repeated-burst model including excursion.
out=[]
for a in read('reports/Burst-grid'):
 for tol in (1,2,4):
  low=float(a['Low_at_4V95'])-.05*(tol-1)
  high=float(a['High_at_5V05'])+.05*(tol-1)
  out.append(dict(**a,Source_tol_pct=tol,Min_V=r(low),Max_V=r(high),Tolerance_screen='Within' if low>=4.75 and high<=5.25 else 'Miss'))
save('Regulation',out)
for tol in (1,2,4):
 g=[x for x in out if x['Source_tol_pct']==tol and x['Effective_uF']=='470']
 assert len(g)==27
 print('470 uF, source tolerance',tol,'%, passes',sum(x['Tolerance_screen']=='Within' for x in g),'of 27')
