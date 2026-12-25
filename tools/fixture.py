"""Test a staggered layout against the existing RX land and component envelopes."""
from math import hypot,dist
from itertools import combinations
def stagger(d,points):
 pts=[x for x in points if x['Board']=='RX' and x['Decision']=='Top candidate only']
 # Offset the conflicting pair in opposing y directions without moving any part.
 offsets={'R3.2':(.27,.44),'R48.1':(-.27,-.44)}
 pos={p['Pad']:(float(p['X_mm']),float(p['Y_mm'])) for p in pts}
 def pitch():
  return min((dist(pos[a],pos[b]),a,b) for a,b in combinations(pos,2))
 before=pitch()
 if set(before[1:])!=set(offsets) or abs(before[0]-2.44)>1e-6:raise ValueError('fixture changed')
 # Stagger nearby two-terminal pairs as well to protect the global minimum.
 for ref in ('R3','R4','R13','R14'):
  for pin,direction in [('1',-1),('2',1)]:
   offsets[ref+'.'+pin]=(direction*.27,direction*.44)
 for key,(dx,dy) in offsets.items():
  q=d['pads'][key]
  pos[key]=(q['x']+dx,q['y']+dy)
 records=[]
 for p in pts:
  key=p['Pad'];x,y=pos[key];q=d['pads'][key]
  radius=min(q['w']/2-abs(q['x']-x),q['h']/2-abs(q['y']-y))
  for obj in d['bodies']:
   if obj['z']>=0 and obj['t']>.08:
    radius=min(radius,hypot(max(0,abs(obj['x']-x)-obj['w']/2),max(0,abs(obj['y']-y)-obj['h']/2)))
  for _,u,v in d['vias']:radius=min(radius,hypot(x-u,y-v)-.325)
  near=min(dist((x,y),s) for ref,s in pos.items() if ref!=key)
  if radius<.24999 or near<2.54:raise ValueError('infeasible')
  records.append(dict(Board='RX',Net=p['Net'],Pad=key,Old_X=p['X_mm'],Old_Y=p['Y_mm'],X_mm=round(x,4),Y_mm=round(y,4),
   Free_radius_mm=round(radius,5),Nearest_mm=round(near,5),Shifted='YES' if key in offsets else 'NO',Release='HOLD'))
 print('RX minimum spacing before and after staggering',round(before[0],5),round(pitch()[0],5))
 return records
