"""MGX F1 independent net, Altium binary, Gerber and drill checks. Run against the saved project."""
import re,sys,math,csv,json,olefile,collections
from pathlib import Path
from struct import unpack_from as u
import shapely as sh
from shapely.geometry import Polygon,Point,box,LineString
from shapely.ops import unary_union
from itertools import combinations
root=Path(__file__).resolve().parent
a=Path(sys.argv[1]) if len(sys.argv)>1 else root.parent/'hardware/rev-a'
o=a/('Project Outputs for '+a.name);fab=o/'Checks'
design=json.loads((a/'engineering/board.json').read_text());W,H=design['W'],design['H']
f=a/(a.name+'.PcbDoc')
pcb=olefile.OleFileIO(f)
def source(k):return pcb.openstream(k+'/Data').read()
def records(data,tagged=False,count=1):
 i=0
 while i<len(data):
  i+=int(tagged);ans=[]
  for j in range(count):
   n=u('<I',data,i)[0];i+=4;ans.append(data[i:i+n]);i+=n
  yield ans
 assert i==len(data)
def params(r):
 return {k.upper():v for k,v in (s.split('=',1) for s in r.rstrip(b'\0').decode('latin1').split('|') if '=' in s)}
def readnet(path):
 nets={};pkg={}
 for k,r,q in re.findall(r'\{I\s+(\S*)\.PRT\s+(\S+)\s+\{CN\s*([^}]*)\}',path.read_text()):
  pkg[r]=k
  for pin,n in re.findall(r'(\d+)\s+(\S+)',q):
   assert (r,pin) not in nets
   nets[r,pin]=n if n!='Net'+r+'_'+pin else None
 return nets,pkg
from read_sheet import sheetgraph
sn,fp,names=sheetgraph(next(a.glob('*.SchDoc')),records,params,olefile)
print('Native SchDoc parsed from pin tips, wire endpoints, taps and labels')
if '--altium' in sys.argv:
 compiled,patterns=readnet(next((fab/'PCADNetlist').glob('*.NET')))
 assert compiled==sn, list(set(sn.items())^set(compiled.items()))[:16]
 assert patterns==fp
 print('Altium PCAD netlist matches native schematic')
assert len(sn)==len(design['pads']) and len(fp)==len(design['parts'])
if (a/(a.name+'.PcbLib')).exists():
 lib=olefile.OleFileIO(a/(a.name+'.PcbLib'))
 assert all(lib.exists(k+'/Data') for k in fp.values())
 print('Library includes all',len(set(fp.values())),'patterns.')
ids={}
for sheet in sorted(a.glob('*.SchDoc')):
 lines=[params(b) for b, in records(olefile.OleFileIO(sheet).openstream('FileHeader').read())][1:]
 for item in lines:
  if item.get('RECORD')=='34':ids[item['TEXT']]=lines[int(item['OWNERINDEX'])]['UNIQUEID']
comp=[params(r) for r, in records(source('Components6'))]
nets=[params(r)['NAME'] for r, in records(source('Nets6'))]
assert len(comp)==len(ids)==len(fp) and len(nets)==len(set(sn.values())-{None})
for p in comp:
 r=p['SOURCEDESIGNATOR']
 assert p['SOURCEUNIQUEID'].lstrip('\\')==ids[r] and p['PATTERN']==fp[r],r
boardpins={};drills=[];copper=[[],[]];mask=[];paste=[];holes=[]
def pt(x):return (x-10**7)*.00000254
def size(x):return x*.00000254
def pair(s,i):return tuple(pt(v) for v in u('<ii',s,i))
def disc(x,y,r):return Point(x,y).buffer(r,quad_segs=28)
def rect(x,y,w,h):return box(x-w/2,y-h/2,x+w/2,y+h/2)
def netname(s):
 idx=u('<H',s,3)[0];return None if idx==65535 else nets[idx]
def add(n,g,key,l):
 for i in ([0,1] if l==74 else [0 if l==1 else 1]):copper[i].append((n,g,key))
for name,_,_,_,s,t in records(source('Pads6'),True,6):
 ci=u('<H',s,7)[0]
 x,y=pair(s,13);w,h,d=[size(u('<i',s,i)[0]) for i in (21,25,45)]
 if d:drills.append((x,y,d,bool(s[60])))
 if ci==65535:
  assert not s[60];holes.append((x,y));continue
 ref=comp[ci]['SOURCEDESIGNATOR'];pin=name[1:].decode()
 n=netname(s);assert (ref,pin) not in boardpins
 boardpins[ref,pin]=n
 g=disc(x,y,w/2) if s[49]==1 else rect(x,y,w,h)
 add(n or ref+'_'+pin,g,ref+'.'+pin,s[0])
 if not d and not ref.startswith('TP'):paste.append(g)
assert boardpins==sn, list(set(sn.items())^set(boardpins.items()))[:10]
for i,(s,) in enumerate(records(source('Vias6'),True)):
 x,y=pair(s,13);w,d=map(size,u('<ii',s,21));drills.append((x,y,d,True))
 add(netname(s),disc(x,y,w/2),'V'+str(i),74)
traces=0
for i,(s,) in enumerate(records(source('Tracks6'),True)):
 if s[0] not in (1,32):continue
 x,y=pair(s,13);a1,b=pair(s,21);w=size(u('<i',s,29)[0])
 add(netname(s),LineString([(x,y),(a1,b)]).buffer(w/2,quad_segs=24),'L'+str(i),s[0]);traces+=1
for i,(s,) in enumerate(records(source('Regions6'),True)):
 offset=22+u('<I',s,18)[0];rings=[]
 for _ in range(1+u('<H',s,14)[0]):
  num=u('<I',s,offset)[0];offset+=4
  rings.append([(pt(x),pt(y)) for x,y in (u('<dd',s,offset+16*j) for j in range(num))]);offset+=16*num
 assert offset==len(s)
 g=Polygon(rings[0],rings[1:]);assert g.is_valid
 add(netname(s),g,'P'+str(i),s[0])
assert len(holes)==4
print('Matching unique component IDs:',len(fp),'Matching pins:',len(sn))
print('Active nets:',len(nets),'Unused pins:',list(sn.values()).count(None),'Native copper tracks:',traces)
print('Altium 3D bodies:',sum(1 for _ in records(source('ComponentBodies6'),True)))
def gerber(ext):
 # Parse the exact non-macro RS274X profile used by this output job. Reject unsupported drawing commands.
 lines=next((fab/'Gerber').glob('*.'+ext)).read_text().splitlines()
 assert '%FSLAX25Y25*%' in lines and '%MOIN*%' in lines
 apert={};x=y=0.;region=None;pos=True;group=[];area=Polygon();flashes=[]
 for line in lines:
  if line.startswith('%ADD'):
   j,shape,dim=re.fullmatch(r'%ADD(\d+)(C|R),([\d.X]+)\*%',line).groups()
   apert[int(j)]=(shape,[float(s)*25.4 for s in dim.split('X')])
  elif line.startswith('%LP'):
   area=area.union(unary_union(group)) if pos else area.difference(unary_union(group))
   pos=line=='%LPD*%';group=[]
  elif line=='D02*':
   if region is not None:region.append((x,y))
  elif line=='D01*':
   if region is not None:region.append((x,y))
   else:group.append(disc(x,y,dim[0]/2))
  elif line=='D03*':
   flash=disc(x,y,dim[0]/2) if shape=='C' else rect(x,y,*dim)
   flashes.append(flash);group.append(flash)
  elif line.startswith('D'):shape,dim=apert[int(line[1:-1])]
  elif line=='G36*':region=[]
  elif line=='G37*':
   p=Polygon(region);group.append(p if p.is_valid else p.buffer(0));region=None
  elif line.startswith(('X','Y')):
   dx,dy,cmd=re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])\*',line).groups()
   old=(x,y)
   if dx:x=int(dx)*.000254
   if dy:y=int(dy)*.000254
   if region is not None:region.append((x,y))
   elif cmd=='3':
    flash=disc(x,y,dim[0]/2) if shape=='C' else rect(x,y,*dim)
    flashes.append(flash);group.append(flash)
   elif cmd=='1':
    assert shape=='C'
    group.append(LineString([old,(x,y)]).buffer(dim[0]/2,quad_segs=24))
  elif not line.startswith(('G04','%MO','%FS','G70','G75','G01','M02')) and line:raise ValueError(line)
 return (area.union(unary_union(group)) if pos else area.difference(unary_union(group))),flashes
def check():
 from cam_review import spacing
 gap_rows=[]
 print('Altium PCB vs actual Gerber and NC files')
 near=10;edge=10
 actual=[]
 for layer,ext in enumerate(['GTL','GBL']):
  geometry,fl=gerber(ext)
  # Altium draws no-net 3.2 mm disks at the four 3.2 mm NPTHs. Verify these separately.
  disks=[g for g in fl if any(math.hypot(g.centroid.x-x,g.centroid.y-y)<.001 and abs(g.bounds[2]-g.bounds[0]-3.2)<.001 for x,y in holes)]
  assert len(disks)==4
  assert all(any(g.equals(p) for p in sh.get_parts(geometry)) for g in disks)
  geometry=geometry.difference(unary_union(disks));actual.append(geometry)
  print(ext, 'has four isolated drill-sized NPTH flashes, reported separately for CAM review.')
  native=unary_union([g for n,g,k in copper[layer]])
  excess=geometry.difference(native.buffer(.004)).area
  missing=native.difference(geometry.buffer(.004)).area
  print(f'{ext}: outside 4 micron tolerance, excess {excess:.5f} mm2, missing {missing:.5f} mm2')
  assert excess+missing<.001
  edge=min(edge,geometry.distance(box(0,0,W,H).boundary))
  bynet={n:unary_union([g for k,g,_ in copper[layer] if k==n]) for n in set(n for n,g,k in copper[layer])}
  near=min(near,min(x.distance(y) for x,y in combinations(bynet.values(),2)))
 print('Minimum different-net gap %.4f mm, edge clearance %.4f mm'%(near,edge))
 assert near>=.17500 and edge>.48
 # Map each actual connected copper island to an expected net and join through plated drill positions.
 groups=[];islands=[list(sh.get_parts(g)) for g in actual]
 for layer in (0,1):
  labels=[]
  for k,p in enumerate(islands[layer]):
   members=[(n,key) for n,g,key in copper[layer] if p.intersection(g).area>1e-5]
   assert len({n for n,key in members})==1,(layer,k,members)
   groups.append((members[0][0],set(key for n,key in members)))
   labels.append(members[0][0])
  gap_rows.extend(spacing(a.name.split('-')[1],layer,islands[layer],labels))
 print('Minimum actual plotted clearance mm',min(r['Gap_mm'] for r in gap_rows))
 for name in nets:
  pieces=[]
  for n,s in groups:
   if n!=name:continue
   q=s.copy()
   for old in pieces.copy():
    if q&old:q|=old;pieces.remove(old)
   pieces.append(q)
  assert len(pieces)==1,name
 print('Plotted copper: all active nets form a single group each across the two layers. No merged nets.')
 stencil,flashes=gerber('GTP')
 assert len(flashes)==len(paste)
 assert stencil.difference(unary_union(paste).buffer(.004)).area<.001
 for g in paste:assert stencil.contains(g.centroid)
 gm,_=gerber('GM1');assert all(abs(x-y)<.052 for x,y in zip(gm.bounds,[0,0,W,H]))
 for ext in ['GTS','GBS','GTO']:
  g,_=gerber(ext);assert not g.is_empty
 print('Outline, top and bottom masks and top legend present. Stencil has',len(paste),'intended SMD openings.')
 hits=[]
 for path in (fab/'NC Drill').glob('*.TXT'):
  rows=path.read_text().splitlines();plated=';TYPE=PLATED' in rows
  assert 'INCH,LZ' in rows and ';FILE_FORMAT=2:5' in rows
  tools={};x=y=None
  for r in rows:
   if r.startswith('T') and 'C' in r:tools[r[:3]]=float(r.split('C')[1])*25.4
   elif r.startswith('T'):dia=tools[r]
   elif r.startswith(('X','Y')):
    dx,dy=re.fullmatch(r'(?:X(-?\d+))?(?:Y(-?\d+))?',r).groups()
    if dx:x=int(dx.ljust(7,'0'))*.000254
    if dy:y=int(dy.ljust(7,'0'))*.000254
    hits.append((x,y,dia,plated))
 assert len(hits)==len(drills)
 for x,y,d,p in drills:
  assert sum(abs(xx-x)<.001 and abs(yy-y)<.001 and abs(dd-d)<.001 and pp==p for xx,yy,dd,pp in hits)==1,(x,y,d,p)
 print('Drill audit: all',len(drills)-4,'plated and four nonplated positions and diameters agree to 0.001 mm.')
 rows=next((fab/'Pick Place').glob('*.csv')).read_text(encoding='latin1').splitlines()
 data=list(csv.DictReader(rows[next(i for i,r in enumerate(rows) if '"Designator"' in r):]))
 assert len(data)==len(fp) and {r['Designator']:r['Footprint'] for r in data}==fp
 print('Placement: all designators matched, including test pads.')
 erc=next((fab/'ERC').glob('*.html')).read_text(encoding='latin1')
 from driver_review import verify
 verify(a,erc,compiled,olefile,records,params)
 drc=next((fab/'DRC').glob('*.html')).read_text(encoding='latin1')
 assert 'Warnings: 0 Rule Violations: 0' in re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',drc))
 print('Altium DRC: zero warnings, zero violations.')
 return gap_rows
def offline():
 graph={};dist=999;bus=999
 def parent(k):
  while graph[k]!=k:
   graph[k]=graph[graph[k]];k=graph[k]
  return k
 for l,data in enumerate(copper):
  for _,_,k in data:graph.setdefault(k,k)
  tree=sh.STRtree([g for _,g,k in data])
  for i,(n,g,k) in enumerate(data):
   for j in tree.query(g,predicate='dwithin',distance=.5):
    if j<=i:continue
    nn,gg,kk=data[j];gap=g.distance(gg)
    if n!=nn:
     dist=min(dist,gap)
     assert gap>=.17500,(l,n,nn,k,kk,gap)
    elif gap<1e-7:graph[parent(k)]=parent(kk)
  field={'RS_A','RS_B','ISO_GND','ISO5'}
  if field.intersection(nets):
   bus=min(bus,unary_union([g for n,g,k in data if n in field]).distance(unary_union([g for n,g,k in data if n not in field and not n.startswith('U3_')])) )
 groups={n:{parent(k) for layer in copper for nn,g,k in layer if n==nn} for n in nets}
 assert all(len(v)==1 for v in groups.values()),[(n,v) for n,v in groups.items() if len(v)!=1]
 print('Native PCB copper: all active nets form one group per net. Minimum different-net distance within 0.5mm search:',round(dist,4),'mm')
 if bus<999:print('Min same-layer bus to other copper excluding U3 NC pads:',round(bus,4),'mm. No safety rating.')
 with (a/'engineering'/'Connection-proof.csv').open('w',newline='') as file:
  w=csv.writer(file);w.writerow(['Board','Component','Pin','Label','Schematic','Pad','Altium compiled','Copper groups'])
  for ref,pin in sorted(sn):
   v=sn[ref,pin]
   w.writerow([a.name.split('-')[1],ref,pin,names[ref,pin],v or 'NC',boardpins[ref,pin] or 'NC',(compiled[ref,pin] or 'NC') if '--altium' in sys.argv else 'PENDING',len(groups[v]) if v else 'Unused'])
if __name__=='__main__':
 offline()
 if '--altium' in sys.argv:check()


