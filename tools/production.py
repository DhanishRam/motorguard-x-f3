"""Rebuild private manufacturing studies from the placement, aperture and net evidence."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,io,itertools,math,json,sys
from fixture import stagger
from decimal import Decimal as D, ROUND_HALF_UP
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'manufacturing'
def rows(path):
 with (ROOT/(path+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def require(ok,why):
 if not ok:raise ValueError(why)
def table(rs,*keys):
 result={tuple(x[k] for k in keys):x for x in rs}
 require(len(result)==len(rs),'duplicate key '+str(keys))
 return result
def emit(name,data,check):
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(data[0]),lineterminator='\n')
 w.writeheader();w.writerows(data)
 path=OUT/(name+'.csv')
 if check:require(path.read_bytes()==b.getvalue().encode(),name+' differs')
 else:path.write_bytes(b.getvalue().encode())
 print(name,len(data))
def reconcile(bom,picks,budget,design,ap):
 b=table(bom,'Board','ref');p=table(picks,'Board','Ref');budget=table(budget,'Board','Ref')
 require(b.keys()==p.keys()=={(k,r) for k,d in design.items() for r in d['parts']},'reference set')
 require(set(budget)==set(b)|{('RX','EXTERNAL')},'cost coverage')
 paste={(x['Board'],x['Land']) for x in ap if x['Layer']=='GTP'}
 require(len(paste)==668 and len(table(ap,'Board','Land','Layer'))==1837,'aperture set')
 output=[];source={x['BOM_text']:x for x in rows('manufacturing/Source-candidates')}
 for key,m in b.items():
  k,r=key;q=p[key];a=design[k];t=a['parts'][r];v=budget[key]
  require(m['footprint']==q['Pattern']==t['pkg'] and m['value']==q['Value'],'identity')
  require(int(q['Rotation_deg'])%360==t['angle']%360,'rotation')
  for axis in 'XY':
   expected=t[axis.lower()]
   require(abs(float(q['Origin_'+axis])-expected)<.001,'origin')
   offset=-3.84 if axis=='Y' and r=='MD1' else 0
   require(abs(float(q['Export_'+axis])-expected-offset)<.001,'export datum')
  pads=[(i,z) for i,z in a['pads'].items() if z['ref']==r]
  count=sum((k,i) in paste for i,z in pads);dni=r.startswith('TP')
  require(pads and all(((k,i) in paste)==(not z['d'] and not dni) for i,z in pads),'paste coverage')
  require((v['Basis']=='DNI')==dni,'unfitted pad')
  state='Test pad' if dni else 'SMT' if count else 'Interface' if r.startswith('J') or r=='DS1' else 'Through hole'
  part=source.get(m['mpn'])
  if part:require(m['footprint']==part['Pattern'],'candidate package')
  note='No component' if dni else 'Body and header datum differ' if r=='MD1' else 'Mating side and stress relief' if state=='Interface' else 'Pin one and package overlay' if r.startswith('U') else 'Polarity and orientation' if r.startswith(('D','Q','BZ')) else 'Value, tolerance and package'
  output.append(dict(Board=k,Ref=r,Value=m['value'],Pattern=m['footprint'],Routing=state,Lands=len(pads),Paste=count,
    Design_deg=q['Rotation_deg'],Datum_delta_mm=q['Delta_Y_mm'],Cost_basis=v['Basis'],Budget_line=v['Candidate'],
    Additional_candidate=part['Candidate'] if part else '',Inspection=note,Disposition='DNI' if dni else 'HOLD'))
 return output
def stencil(ap,design):
 data=[]
 for x in ap:
  if x['Layer']!='GTP':continue
  k=x['Board'];p=design[k]['pads'][x['Land']]
  require(not p['circ'] and not p['d'] and not float(x['Expansion_mm']) and float(x['Boundary_error_um'])<1,'paste shape')
  for shrink in (0,25):
   a,b=p['w']-2*shrink/1000,p['h']-2*shrink/1000
   for foil in (100,125,150,180):
    t=foil/1000;ar=a*b/(2*(a+b)*t)
    data.append(dict(Board=k,Land=x['Land'],Pattern=design[k]['parts'][p['ref']]['pkg'],Foil_um=foil,Inset_per_edge_um=shrink,
     Area_ratio=round(ar,5),Ideal_nL=round(a*b*foil,4),Screen='Review' if ar<.66 else 'Within model'))
 return data
def contacts(design):
 sites=[];near=[]
 for k,d in design.items():
  for name,p in d['pads'].items():
   if p['d']:sites.append((k,name,min(p['w'],p['h']),p['d']))
  for j,(_,x,y) in enumerate(d['vias']):sites.append((k,'Via-'+str(j+1),.65,.30))
  pts=[x for x in rows('reports/Fixture') if x['Board']==k and x['Decision']=='Top candidate only']
  def dist(x,y):return math.hypot(float(x['X_mm'])-float(y['X_mm']),float(x['Y_mm'])-float(y['Y_mm']))
  for x in pts:
   y=min((other for other in pts if other!=x),key=lambda z:dist(x,z))
   near.append(dict(Board=k,Net=x['Net'],Pad=x['Pad'],Nearest=y['Net'],Spacing_mm=round(dist(x,y),4),
    At_1p27mm='Conflict' if dist(x,y)<1.27 else 'Screen only',At_2p54mm='Conflict' if dist(x,y)<2.54 else 'Screen only',
    Radial_budget_um=round(1000*(float(x['Free_radius_mm'])-.20)),Qualified='NO'))
 ring=[]
 for k,n,pad,hole in sites:
  for offset in (50,75,100):
   residual=round((pad-hole)*500-offset-25,4)
   ring.append(dict(Board=k,Feature=n,Land_mm=pad,Drill_mm=hole,Offset_um=offset,Radial_growth_um=25,
    Residual_um=residual,At_75um='Review' if residual<75 else 'Within model'))
 require(len(ring)==655*3,'plated hole count')
 return ring,near
def connectivity(design):
 # Remove each contact from an otherwise connected ideal net. Compare
 # membership against the actual unpowered spanning comparison list.
 data=[];groups=defaultdict(set);coverage=Counter()
 for x in rows('All-pins'):
  k=x['Board'];p=x['Component']+'.'+x['Pin'];n=x['Pad']
  require((design[k]['pads'][p]['net'] or 'NC')==n,'pin mismatch')
  if n!='NC':groups[k,n].add(p)
 edges=defaultdict(list)
 for x in rows('reports/Bare-board'):
  a=(x['Board'],x['Net']);u,v=x['Ref'],x['Branch']
  require(u!=v and {u,v}<=groups[a],'invalid comparison')
  edges[a].append((u,v))
 for (k,n),group in sorted(groups.items()):
  links=edges[k,n]
  visited={min(group)}
  while True:
   old=len(visited)
   for u,v in links:
    if u in visited or v in visited:visited.update([u,v])
   if len(visited)==old:break
  require(visited==group and len(links)==len(group)-1,'disconnected plan')
  for land in sorted(group):
   losses=sum((u==land)!=(v==land) for u,v in links)
   data.append(dict(Board=k,Net=n,Removed_contact=land,Failed_comparisons=losses,Result='Detected in model' if losses else 'Singleton'))
   coverage[k]+=bool(losses)
 bridges=[]
 for k in design:
  ns=sorted(n for b,n in groups if b==k)
  for n,m in itertools.combinations(ns,2):
   bridges.append(dict(Board=k,Net_1=n,Reference_1=min(groups[k,n]),Net_2=m,Reference_2=min(groups[k,m]),Status='Unexecuted separation check'))
 return data,bridges
def costs():
 data=[]
 for row in rows('reports/Costs'):
  if row['Scenario']!='Retained':continue
  q=int(row['Qty']);installed=D(row['Installed']);assembly=D(row['Assembled_subtotal'])
  for y in (85,95,99,100):
   # Expected attempts per good assembled set. Only the assembly subtotal repeats.
   for nre in (0,50000,150000):
    lost=assembly*(D(100)/y-1);premium=lost+D(nre)/q
    money=lambda x:str(x.quantize(D('.01'),rounding=ROUND_HALF_UP))
    data.append(dict(Scope=row['Scope'],Good_sets=q,Yield_pct=y,Setup_INR=nre,Retained_INR=installed,
     Scrap_per_set_INR=money(lost),Adjusted_INR=money(installed+premium),Quote='NO'))
 return data
def main(check):
 d={b:json.loads((ROOT/f'CAD/MGX-{b}-F3/engineering/board.json').read_text()) for b in ['S1','T3','RX']}
 bom,picks,budget,ap=[rows(n) for n in ('BOM','reports/Placement','reports/Budget-parts','reports/Apertures')]
 route=reconcile(bom,picks,budget,d,ap);print(Counter(x['Routing'] for x in route),'new mapping',sum(bool(x['Additional_candidate']) for x in route))
 emit('Routing',route,check)
 foil=stencil(ap,d)
 emit('Stencil',foil,check)
 print('area ratio exceptions',Counter((x['Foil_um'],x['Inset_per_edge_um']) for x in foil if x['Screen']=='Review'))
 emit('RX-staggered',stagger(d['RX'],rows('reports/Fixture')),check)
 ring,near=contacts(d)
 emit('Ring',ring,check);emit('Spacing',near,check)
 print('ring',Counter(x['Offset_um'] for x in ring if x['At_75um']=='Review'),'spacing',Counter(x['At_2p54mm'] for x in near))
 single,pairs=connectivity(d)
 emit('Contact-loss',single,check);emit('Separation',pairs,check);emit('Yield',costs(),check)
 print('synthetic contact loss',Counter(x['Result'] for x in single))
 tested=0
 for j,x in enumerate(picks):
  for field,v in [('Rotation_deg',str((int(x['Rotation_deg'])+90)%360)),('Export_X',str(float(x['Export_X'])+.05)),('Pattern','wrong'),('Value','wrong')]:
   modified=picks.copy();modified[j]={**x,field:v}
   try:reconcile(bom,modified,budget,d,ap)
   except ValueError:tested+=1
   else:raise AssertionError((j,field))
 require(tested==1180,'mutation coverage')
 print('PASS',tested,'injected placement defects rejected. No release authority.')
if __name__=='__main__':
 if sys.argv[1:] not in (['--check'],['--write']):raise SystemExit('Select --check or --write')
 main(sys.argv[1]=='--check')
