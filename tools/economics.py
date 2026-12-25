from screens_io import *
from collections import Counter
import math
items=read('history/Budget-parts')
for x in items:
 if x['Candidate']=='4k7 0805':
  x.update(Candidate='RC0805FR-102K7L',Basis='Allowance 2k7 1% part identified',Source='https://www.digikey.in/en/products/detail/yageo/RC0805FR-102K7L/14008840')
  x.update({'Unit INR':'3','Pack size':'1','Pack INR':'3','Listing date checked':'2026-12-25'})
 elif x['Ref']=='U1':x['Listing date checked']='2026-12-25'
 elif x['Basis']=='Listed':x['Basis']='F2 listing, reprice'
assert len(items)==296
save('Budget-parts',items)
order=['S1','T3','RX']
def parts(q):
 bags=Counter();headers=0
 for x in items:
  n=q[order.index(x['Board'])]
  if x['Ref'] in ['EXTERNAL','MD1','DS1']:continue
  if x['Basis'].startswith('Proxy per pin'):
   headers+=n*int(x['Units used per placement']);continue
  key=x['Candidate'].replace('10k 1% 0805','10k 0805')
  bags[(key,x['Basis'],int(x['Pack size']),float(x['Pack INR']))]+=n
 return sum(math.ceil(n/pack)*price for (_,_,pack,price),n in bags.items())+math.ceil(headers/40)*4.9
rows=[]
for c,mix in zip(read('history/Costs'),[(1,0,0),(0,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1),(10,20,1)],strict=True):
 s,t,rx=mix;p=s+t;d=p+rx
 for qty in [1,10,100,1000]:
  n=qty*d
  for case in ['Retained','Carrier + Discovery','Volume target']:
   alt=case!='Retained';bulk=case=='Volume target'
   f=({1:1,10:.95,100:.86,1000:.8}[qty] if bulk else 1)
   pcb=850*d*f;assembly=1100*d*f;lte=(2400 if alt else 10288)*d
   board=parts([x*qty for x in mix])/qty
   if n>=100:board-=(225.41-134.2287)*d
   display=(3217.86 if alt else 4187.82)*rx
   assy=board+assembly+pcb+lte+display
   lines=dict(Bare_PCB=pcb,Assembly=assembly,Other_board_parts=board,Cellular_integration=lte,Display=display,Enclosure_antenna=1500*d*f,Harness=850*d*f,Power_backup=4000*p+6149*rx,Sensors=(16500*p+2500*(s+3*t))*f,External_protection=6500*p,Starter_supervisor=6500*p,Installation=2000*d)
   core=sum(lines.values());annual=1200*d+6000;options=23800*p+1500*s
   assert annual==float(c['Annual']) and options==float(c['Options'])
   ref=float(c['F2 core'])
   if case=='Retained' and qty==1:assert abs(core-ref-6*d+math.ceil(2*d/10)*4.5)<.01
   rows.append(dict(Scope=c['Scope'],Qty=qty,Scenario=case,**{k:round(x,2) for k,x in lines.items()},Assembled_subtotal=round(assy,2),Installed=round(core,2),Batch=round(core*qty,2),Annual=annual,Options=options,Year_one_all=round(core+annual+options,2),F2=ref,Saving_pct=round((1-core/ref)*100,2),Gap_to_20pct=round(max(0,core-.8*ref),2),Quote='None'))
save('Costs',rows)
