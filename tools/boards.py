import csv,sys,runpy,math,json,hashlib,struct
from pathlib import Path as P
from shapely.geometry import LineString,box,Point
from shapely.ops import unary_union
from driver_review import paths
assert __debug__
def read(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def save(p,rows):
 with open(p,'w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
from cam_review import review,continuity
gap_rows=[];paths_to_check=[]
items=[];openings=[];limits=[]
pins=[];access=[];boards=[];rails=[];caps=[];bom=[];inj=0;returns=[];dfm=[]
for b in ['S1','T3','RX']:
 d=P(f'CAD/MGX-{b}-F3');e=d/'engineering';sys.argv=['tools/audit.py',str(d),'--altium']
 u=runpy.run_path('tools/audit.py');u['offline']();gap_rows.extend(u['check']());paths_to_check.extend(continuity(b,u));review(u,items,openings,limits)
 assert b'GENERICCLEARANCE=6.8898mil' in u['source']('Rules6')
 via_sizes=[tuple(round(u['size'](v),5) for v in struct.unpack_from('<ii',q,21)) for q, in u['records'](u['source']('Vias6'),True)]
 assert len(via_sizes)==len(u['design']['vias']) and set(via_sizes)=={(.65,.30)}
 a=u['design'];pads=a['pads'];ts=a['tracks'];parts=a['parts']
 hist={ (r['Component'],r['Pin']):r['Altium compiled'] for r in read('history/All-pins.csv') if r['Board']==b}
 assert {k:v or 'NC' for k,v in u['sn'].items()}==hist
 for r in read(e/'Connection-proof.csv'):
  assert r['Schematic']==r['Pad'] ==r['Altium compiled']
  pins.append(r)
 raw=u['source']('Tracks6')
 for i,(s,) in enumerate(u['records'](raw,True)):
  if i>=len(ts):break
  t=ts[i]
  assert u['netname'](s)==t[0] and s[0]==[1,32][t[1]] and max(abs(x-y) for x,y in zip([u['size'](struct.unpack_from('<i',s,29)[0]),*u['pair'](s,13),*u['pair'](s,21)],t[2:]))<.000004
 validated=paths(d,u['sn'])
 for net,(src,via,targets,*_) in validated.items():
  for key in sorted({src.split()[0],via+'.1',via+'.2',*targets.split()}):
   sim=u['sn'].copy();k=tuple(key.split('.'));assert sim[k];sim[k]=None
   try:paths(d,sim)
   except AssertionError:inj+=1
   else:raise ValueError(key)
 values={x['SOURCEDESIGNATOR']:x['SOURCEDESCRIPTION'] for x in u['comp']}
 sheet=u['olefile'].OleFileIO(str(next(d.glob('*.SchDoc')))).openstream('FileHeader').read()
 assert sheet.count(b'|TEXT=2k7|')==2 and b'4k7' not in sheet
 for item in read(e/'BOM.csv'):
  assert values[item['ref']]==item['value']
  bom.append(dict(Board=b,**item))
 ground=unary_union([g for n,g,k in u['copper'][1] if n=='GND'])
 obstacles=[box(t['x']-t['w']/2,t['y']-t['h']/2,t['x']+t['w']/2,t['y']+t['h']/2) for t in a['bodies'] if t['z']>=0 and t['t']>.08]
 body=unary_union(obstacles)
 vp=unary_union([Point(x,y).buffer(.325) for n,x,y in a['vias']])
 def length(t):return math.dist(t[3:5],t[5:7])
 for net in u['nets']:
  tracks=[t for t in ts if t[0]==net];bottom=sum(length(t) for t in tracks if t[1])
  gap=sum(LineString([t[3:5],t[5:7]]).difference(ground).length for t in tracks if not t[1])
  v=[(k,x) for k,x in pads.items() if x['net']==net]
  kind='TP' if any(k.startswith('TP') for k,x in v) else 'Connector' if any(k.startswith('J') for k,x in v) else 'Fixture review'
  returns.append(dict(Board=b,Net=net,Access=kind,Bottom_mm=round(bottom,3),Top_off_GND_mm=round(gap,3),Pins=' '.join(k for k,x in v)))
  if kind!='Fixture review':continue
  choices=[]
  for k,x in v:
   if x['d']:continue
   for dx in range(-5,6):
    for dy in range(-5,6):
     px=x['x']+dx*x['w']/12;py=x['y']+dy*x['h']/12;pt=Point(px,py)
     free=min(x['w']/2-abs(px-x['x']),x['h']/2-abs(py-x['y']),body.distance(pt),vp.distance(pt))
     choices.append((free,k,px,py))
  r,k,x,y=max(choices,default=(0,'',0,0))
  access.append(dict(Board=b,Net=net,Pad=k,X_mm=round(x,3),Y_mm=round(y,3),Free_radius_mm=round(r,3),Decision='Top candidate only' if r>=.25 else 'Provide test land or pre-fit flying probe',Test='High-Z waveform and reference' if net.startswith(('ADC','AI','VMID')) else 'Unpowered continuity and adjacent isolation',Field='Unverified'))
 for k,x in pads.items():
  if not k.startswith('U') or x['net'] not in ['V33','V5','RAW5','ISO5']:continue
  sep,j=min(((math.dist((x['x'],x['y']),(y['x'],y['y'])),j) for j,y in pads.items() if j.startswith('C') and y['net']==x['net']),default=(999,'none'))
  caps.append(dict(Board=b,Pin=k,Rail=x['net'],Nearest=j,Distance_mm=round(sep,3),Disposition='Trace loop review' if sep>3 else 'Inspect return via'))
 old={int(r['Index']):float(r['F2 mm']) for r in read(e/'widths.csv')}
 for net in ['CELL5','RAW5','V5','V33']:
  idx=[i for i,t in enumerate(ts) if t[0]==net]
  if net=='CELL5':idx=idx[:4]
  def ohm(prior):return sum(length(ts[i])/(old.get(i,ts[i][2]) if prior else ts[i][2]) for i in idx)*1.724e-8/35e-6
  hot=ohm(False)*(1+.00393*60)*35/30
  I={'CELL5':2,'RAW5':.5,'V5':.3,'V33':.12}[net]
  rails.append(dict(Board=b,Net=net,Scope='J20 to MD1 forward' if net=='CELL5' else 'Segment sum incl branches',A=I,F2_mOhm=round(ohm(True)*1000,4),F3_mOhm=round(ohm(False)*1000,4),Hot_mV=round(hot*I*1000,4),Hot_mW=round(hot*I*I*1000,4)))
 for pkg in sorted(set(u['fp'].values())):
  ref=next(k for k,v in u['fp'].items() if v==pkg)
  p=[v for k,v in pads.items() if v['ref']==ref]
  dfm.append(dict(Board=b,Footprint=pkg,Example=ref,Pads=len(p),Land_dimensions_mm=str(sorted(set((z['w'],z['h'],z['d']) for z in p))),Check='Library name and assigned pattern matched. Export angle and stencil geometry checked. Drawing, machine datum and mating fit open'))
 boards.append(dict(Board=b,Parts=len(parts),Pins=len(pads),Nets=len(u['nets']),Vias=len(a['vias']),Wider=len(old),Native='Connected',Altium='ERC and DRC clean',Release='HOLD'))
assert len(pins)==911 and len(bom)==295 and len(returns)==171 and len(access)==77
print('Injected breaks rejected',inj,'fixture candidates',sum(r['Free_radius_mm']>=.25 for r in access))
assert inj==169
for name,data in [('All-pins',pins),('MCU',[i for i in pins if i['Component']=='U1']),('reports/Fixture',access),('reports/Returns',returns),('reports/Decoupling',caps),('reports/Rails',rails),('reports/Footprints',dfm),('reports/Boards',boards),('BOM',bom)]:save(name+'.csv',data)

save('reports/Placement.csv',items);save('reports/Apertures.csv',openings);save('reports/CAM.csv',limits)

assert len(paths_to_check)==650
save('reports/Gaps.csv',gap_rows);save('reports/Bare-board.csv',paths_to_check)
