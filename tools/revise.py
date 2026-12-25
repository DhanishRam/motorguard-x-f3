"""New native F3 copies from a verified F2 extraction. No source writes."""
from pathlib import Path
import json,sys,struct,olefile,shutil,shapely as sh,csv,hashlib
from shapely.geometry import Point,LineString,box
base=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=False,parents=True)
assert __debug__
for row in (base/'SHA256SUMS.txt').read_text().splitlines():
 h,f=row.split('  ',1);assert hashlib.sha256((base/f).read_bytes()).hexdigest()==h
def rev(d):return d.replace(b'-F2.',b'-F3.').replace(b'-F2\\',b'-F3\\').replace(b'-F2/',b'-F3/')
(out/'MotorGuard-X-F3.DsnWrk').write_bytes((base/'CAD/MotorGuard-X-F2.DsnWrk').read_bytes().replace(b'-F2',b'-F3'))
for b in ['S1','T3','RX']:
 old='MGX-'+b+'-F2';new=old[:-1]+'3'
 src=base/'CAD'/old;dst=out/new;e=dst/'engineering';e.mkdir(parents=True)
 for f in [*src.glob('*.*'),*(src/'engineering').glob('*.*')]:
  if f.name in ['Connection-proof.csv','ERC-paths.csv','Pin-roles.csv']:continue
  g=(e if f.parent!=src else dst)/f.name.replace(old,new)
  if f.suffix in ['.PrjPcb','.OutJob','.csv','.json']:
   g.write_bytes(f.read_bytes().replace(old.encode(),new.encode()).replace(b'4k7',b'2k7').replace(b'   F2',b'   F3'))
  else:shutil.copyfile(f,g)
 p=e/'board.json';a=json.loads(p.read_text());ts=a['tracks'];changes={}
 def line(t):return LineString([t[3:5],t[5:7]]).buffer(t[2]/2,quad_segs=64)
 for net,target in [('CELL5',1.9),('RAW5',1.1),('V5',.8),('V33',.45)]:
  obstacles=[line(t) for t in ts if not t[1] and t[0]!=net]
  for v in a['pads'].values():
   if v['net']==net:continue
   x,y,w,h=[v[k] for k in ['x','y','w','h']]
   obstacles.append(box(x-w/2,y-h/2,x+w/2,y+h/2))
  obstacles.extend(Point(x,y).buffer(.33) for n,x,y in a['vias'] if n!=net)
  obstacles.extend(Point(x,y).buffer(3.2) for x,y in a['holes'])
  tree=sh.STRtree(obstacles)
  for i,t in enumerate(ts):
   if t[0]!=net or t[1]:continue
   for step in range(round(target*20),round(t[2]*20),-1):
    w=step/20
    if w<=t[2]+.02:continue
    shape=line([net,0,w,*t[3:]])
    if box(.62,.62,a['W']-.62,a['H']-.62).contains(shape) and not len(tree.query(shape,predicate='dwithin',distance=.225)):
     changes[i]=(t[2],w);t[2]=w;break
 p.write_text(json.dumps(a))
 print(b,len(changes),[t[2] for t in ts if t[0]=='CELL5'])
 with (e/'widths.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['Index','Net','F2 mm','F3 mm','x1','y1','x2','y2'])
  for i,v in changes.items():w.writerow([i,ts[i][0],*v,*ts[i][3:]])
 for f in dst.glob('*Doc'):
  with olefile.OleFileIO(str(f),write_mode=True) as o:
   for k in (['FileHeader'] if f.suffix=='.SchDoc' else ['Components6/Data','Board6/Data','Texts6/Data','Tracks6/Data']):
    d=o.openstream(k).read()
    if k=='Tracks6/Data':
     data=bytearray(d);pos=0
     for i,t in enumerate(ts):
      assert d[pos]==4
      if i in changes:
       off=pos+5+29
       assert abs(struct.unpack_from('<i',d,off)[0]*.00000254-changes[i][0])<.000003
       struct.pack_into('<i',data,off,round(t[2]/.00000254))
      pos+=5+struct.unpack_from('<I',d,pos+1)[0]
     d=bytes(data)
    else:
     assert d.count(b'4k7')=={'FileHeader':6,'Components6/Data':2,'Texts6/Data':2}.get(k,0)
     d=d.replace(old.encode(),new.encode()).replace(b'4k7',b'2k7').replace(b'   F2',b'   F3').replace(b'|TEXT=F2|NAME=Revision',b'|TEXT=F3|NAME=Revision')
    o.write_stream(k,d)
