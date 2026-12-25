"""Independent CAM evidence screens for the specific MGX Altium OutJob format."""
from pathlib import Path
import math,re,csv
import shapely as sh
from shapely.ops import nearest_points
from itertools import combinations
def review(u,items,openings,limits):
 d=u['a'];board=d.name.split('-')[1];a=u['design'];fab=u['fab']
 html=(fab/'DRC'/(d.name+'.html')).read_text(encoding='latin1')
 rules=re.findall(r'<td class="column1"><a href="[^"]+">([^<]+)</a></td>\s*<td class="column2">(\d+)</td>',html)
 assert len(rules)==15 and [s.strip() for s,n in rules]==Path('verification/F2-DRC-rules.txt').read_text().splitlines()
 assert all(int(n)==0 for s,n in rules)
 assert d.name+'.PcbDoc' in html
 report=(fab/'Status Report.Txt').read_text()
 assert 'Type  : DRC' in report and d.name+'.PcbDoc' in report
 rows=next((fab/'Pick Place').glob('*.csv')).read_text(encoding='latin1').splitlines()
 assert 'Units used: mm' in rows
 bom={r['ref']:r['value'] for r in csv.DictReader((d/'engineering/BOM.csv').open(encoding='utf-8-sig'))}
 pp=list(csv.DictReader(rows[next(i for i,r in enumerate(rows) if '"Designator"' in r):]))
 for r in pp:
  k=r['Designator'];p=a['parts'][k]
  assert r['Comment']==r['Description']==bom[k] and r['Layer']=='TopLayer' and r['Footprint']==p['pkg']
  assert (float(r['Rotation'])-p['angle'])%360==0
  x,y=[float(r['Center-'+j+'(mm)']) for j in 'XY']
  dx=x-p['x'];dy=y-p['y']
  if k=='MD1':
   lands=[g.centroid for n,g,t in u['copper'][0] if t.startswith('MD1.')]
   assert len(lands)==26 and abs(dy+3.84)<.001 and abs(dx)<.001
   assert max(abs(sum(getattr(g,ax) for g in lands)/26-v) for ax,v in zip('xy',(x,y)))<.001
   assert any(q['ref']==k and q['x']==p['x'] and q['y']==p['y'] and q['w']==38.78 and q['h']==42 for q in a['bodies'])
  else:assert max(abs(dx),abs(dy))<.001,(k,dx,dy)
  items.append(dict(Board=board,Ref=k,Value=bom[k],Pattern=p['pkg'],Rotation_deg=r['Rotation'],Origin_X=p['x'],Origin_Y=p['y'],Export_X=x,Export_Y=y,Delta_Y_mm=round(dy,4),Disposition='Header centroid. Hold for assembly datum confirmation' if k=='MD1' else 'Matches design origin'))
 info=dict(Board=board,Rules=len(rules),Violations=0,Placements=len(pp),Plated=len(u['drills'])-4,NPTH=4)
 for ext,layer in [('GTS',0),('GBS',1),('GTP',0)]:
  g,fl=u['gerber'](ext);mask=ext!='GTP'
  expected=[(k,p) for n,p,k in u['copper'][layer] if '.' in k and (mask or not k.startswith('TP') and not a['pads'][k]['d'])]
  if mask:expected.extend(('NPTH'+str(i+1),u['disc'](x,y,1.6)) for i,(x,y) in enumerate(u['holes']))
  assert len(fl)==len(expected)==len(sh.get_parts(g)),(ext,len(fl),len(expected))
  idx=sh.STRtree(fl);used=set();web=999
  for k,p in expected:
   i=int(idx.nearest(p.centroid));f=fl[i]
   assert i not in used and p.centroid.distance(f.centroid)<.0003,(k,ext)
   used.add(i)
   m=.04 if mask else 0
   x,y,X,Y=p.bounds
   tgt=u['disc'](p.centroid.x,p.centroid.y,(X-x)/2+m) if len(p.exterior.coords)>5 else sh.box(x-m,y-m,X+m,Y+m)
   err=tgt.hausdorff_distance(f)
   assert err<.0005,(ext,k,err)
   for j in idx.query(f,predicate='dwithin',distance=2):
    if i!=j:web=min(web,f.distance(fl[j]))
   openings.append(dict(Board=board,Layer=ext,Land=k,X_mm=round(f.centroid.x,5),Y_mm=round(f.centroid.y,5),Expansion_mm=m,Boundary_error_um=round(err*1000,4)))
  assert 0<web<999
  if mask:assert web>=.1
  info[ext+'_count']=len(fl);info[ext+'_web_mm']=round(web,5)
  if ext=='GTS':
   ink,_=u['gerber']('GTO');info['Ink_to_mask_mm']=round(ink.distance(g),5);assert ink.distance(g)>=.13
 limits.append(info)
 print('CAM',info)

def spacing(board,layer,islands,names):
 # One worst location per net pair on each copper layer, within 0.25 mm.
 idx=sh.STRtree(islands);mapping={}
 for i,p in enumerate(islands):
  for j in idx.query(p,predicate='dwithin',distance=.25):
   if i>=j or names[i]==names[j]:continue
   k=tuple(sorted([names[i],names[j]]));dist=p.distance(islands[j])
   assert dist>=.175,(board,layer,k,dist)
   if k in mapping and mapping[k][0]<=dist:continue
   a,b=nearest_points(p,islands[j])
   if k[0]!=names[i]:a,b=b,a
   mapping[k]=dist,a,b
 return [dict(Board=board,Layer=['GTL','GBL'][layer],Net_A=k[0],Net_B=k[1],Gap_mm=round(d,6),Margin_um=round((d-.175)*1000,3),X_A=round(a.x,5),Y_A=round(a.y,5),X_B=round(b.x,5),Y_B=round(b.y,5)) for k,(d,a,b) in sorted(mapping.items(),key=lambda t:(t[1][0],t[0]))]

def continuity(board,u):
 # The coordinates reference pad centres, never probe head movement or settings.
 data=[];nc=[];by={}
 for (k,p),n in sorted(u['compiled'].items()):
  pin=k+'.'+p
  if n is None:nc.append(pin);continue
  by.setdefault(n,[]).append(pin)
 pads=u['design']['pads']
 for net,pins in sorted(by.items()):
  def width(t):
   v=pads[t];return min(v['w'],v['h'])-v['d']
  master=max(pins,key=width)
  assert len(pins)>=2 and all(pads[t]['net']==net for t in pins)
  for t in pins:
   if t==master:continue
   r=dict(Board=board,Net=net)
   for label,k in [('Ref',master),('Branch',t)]:
    pad=pads[k]
    r.update({label:k,label+'_x':pad['x'],label+'_y':pad['y'],label+'_type':'Hole centre, annular contact needed' if pad['d'] else 'SMD land'})
   data.append(r)
 assert len(by)==len(u['nets']) and len(data)+len(nc)+len(by)==len(pads)
 return data
