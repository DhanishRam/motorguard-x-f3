"""Deterministic SVG technical plates from the three reviewed CAD geometry files."""
from pathlib import Path
from html import escape
import csv,json,sys
root=Path(__file__).resolve().parents[1]
def data(k):return json.loads((root/f'CAD/MGX-{k}-F3/engineering/board.json').read_text())
def read(f):return list(csv.DictReader((root/f).open(encoding='utf-8-sig')))
def put(s):lines.append(s)
def start(w,h,title):
 global lines
 lines=[f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" font-family="Arial, sans-serif"><title>{escape(title)}</title>',
 '<defs><pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".85" fill="#254458"/></pattern></defs>',
 '<rect width="100%" height="100%" fill="#0a1c2a"/><rect width="100%" height="100%" fill="url(#dots)"/>']
def end(name):
 put('</svg>');v='\n'.join(lines)+'\n';p=root/'portfolio'/(name+'.svg')
 if '--check' in sys.argv:
  if p.read_text()!=v:raise ValueError(name+' is stale')
 else:p.write_text(v)
def label(x,y,msg,sz=20,c='#eaf5fa',weight=500,anchor='start'):
 put(f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{anchor}" font-size="{sz}" font-weight="{weight}">{escape(msg)}</text>')
def path(s,c,width=1):
 put(f'<path d="{s}" stroke="{c}" stroke-width="{width}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
def rect(x,y,w,h,c,r=0):
 put(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{r}" fill="{c}"/>')
def circ(x,y,r,c):
 put(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
def top(d,highlight=False):
 for n,l,w,x,y,a,b in d['tracks']:
  if l:continue
  col=('#fabe6c' if n=='SEC_I1' else '#45f6ce' if n=='ADC_I1' else '#264758') if highlight else ('#b1bf72' if n in ['CELL5','V33','RAW5','V5'] else '#328c79')
  path(f'M{x} {y}L{a} {b}',col,w)
 for n,x,y in d['vias']:
  circ(x,y,.325,'#2a5763' if highlight else '#b5bda0');circ(x,y,.15,'#071a27')
 for p in d['pads'].values():
  x,y,w,h=[p[k] for k in ('x','y','w','h')]
  col='#e3bb6e' if not highlight else {'SEC_I1':'#fabe6c','ADC_I1':'#45f6ce'}.get(p['net'],'#426171')
  if p['circ']:circ(x,y,w/2,col)
  else:rect(x-w/2,y-h/2,w,h,col,.05)
  if p['d']:circ(x,y,p['d']/2,'#071a27')
def assembly(d,x,y,scale):
 W,H=d['W'],d['H']
 put(f'<g transform="translate({x} {y}) scale({scale}) matrix(1 .13 .26 -.79 0 0)">')
 rect(-1,-5,W+1,H,'#06121e',2)
 rect(-.45,-1.65,W,H,'#adc08c',.8)
 rect(0,0,W,H,'#096455',.6)
 path(f'M.8 .8 H{W-.8} V{H-.8} H.8 Z','#52a38a',.22)
 top(d)
 for a,b in d['holes']:
  circ(a,b,2.05,'#7ebea1');circ(a,b,1.6,'#091c2c')
 for obj in sorted(d['bodies'],key=lambda z:(z['z']+z['t'],-z['y'])):
  x,y,w,h,z,t=[obj[k] for k in ('x','y','w','h','z','t')]
  x-=w/2;y-=h/2
  col='#'+obj['rgb']
  if obj['kind']=='dot':circ(x+w/2,y+h/2,w/2,col);continue
  a=x-.21*z;b=y+.82*z;u=x-.21*(z+t);v=y+.82*(z+t)
  put(f'<path d="M{a:.3f} {b:.3f}h{w}v{h}l{-.21*t:.3f} {.82*t:.3f}v{-h}h{-w}Z" fill="#132937"/>')
  rect(u,v,w,h,col,min(.12,w/4,h/4))
  if w>=4 and h>=4:path(f'M{u+.2} {v+h-.2}h{w-.4}','#91a8a8',.1)
 for part in d['parts'].values():
  if part['ref']=='U1':
   circ(part['x']-2.7,part['y']+3.8,.28,'#e1e7df')
 put('</g>')
def cover():
 start(1440,626,'MotorGuard X F3 — board geometry, simulated assembly views')
 label(48,57,'MOTORGUARD  /  X     +     F3',22,'#73edd0',700)
 label(1390,57,'ALTIUM   /   CAD STUDY',20,'#b6ceda',600,'end')
 path('M48 83H1392','#456173')
 label(48,153,'Three boards for agricultural pump monitoring',57,'#f4fbff',700)
 for i,(k,name,tag,dim) in enumerate([('S1','Single phase','110 positions','126 × 106 mm'),('T3','Three phase','126 positions','126 × 106 mm'),('RX','Portable receiver','59 positions','150 × 72 mm')]):
  d=data(k);x=48+i*460
  assembly(d,x+3,427 if i<2 else 395,2.68 if i<2 else 2.48)
  path(f'M{x} 508h410','#456173')
  label(x,551,k,31,'#72edcc',700)
  label(x+62,550,name,28,'#edfaff',600)
  label(x,591,dim+'    /    '+tag,22,'#b6ceda')
 end('boards')
def channel():
 d=data('T3')
 start(1320,540,'T3 phase one current channel from J5 to PA1. Native top routing and equivalent input network.')
 label(36,53,'T3    /    Follow one current channel',35,'#f3f9fa',700)
 label(1284,49,'TOP COPPER    +    SIGNAL MODEL',17,'#82dbca',700,'end')
 put('<defs><clipPath id="clip"><rect x="36" y="88" width="688" height="374" rx="8"/></clipPath></defs>')
 put('<g clip-path="url(#clip)"><rect width="750" height="480" fill="#102f41"/><g transform="translate(54 782) scale(17 -17)">')
 top(d,True);put('</g></g>')
 for x,y,msg in [(93,149,'J5.1'),(235,130,'R12'),(345,141,'C11'),(423,183,'R13'),(562,359,'U1.8')]:
  key=msg if '.' in msg else msg+'.1'
  a=d['pads'][key];xx=54+17*a['x'];yy=782-17*a['y']
  path(f'M{x+23} {y+8}L{xx} {yy}','#dae8ef',1.4)
  rect(x-7,y-22,66,30,'#081b28',5);label(x,y,msg,20,'#fff',600)
 label(770,119,'Conditioned input',25,'#fac675',600)
 label(770,153,'J5.1',19,'#fac675');label(1247,153,'PA1',19,'#6cf4d4')
 path('M782 189H855','#fac675',4);path('M855 175H949V203H855Z','#fff',3)
 path('M949 189H1262M1010 189V251M1010 325V376M1166 189V274M1166 298V376','#6cf4d4',4)
 for pt in [1010,1166]:circ(pt,189,6,'#6cf4d4')
 path('M996 251H1024V325H996ZM1138 274H1194M1138 298H1194','#fff',3)
 label(898,155,'R12',19,'#fff',600,'middle');label(895,231,'1.8 kΩ',19,'#c8dce7',500,'middle')
 label(982,281,'R13',19,'#fff',600,'end');label(982,307,'1.8 kΩ',19,'#c8dce7',500,'end')
 label(1204,278,'C11',19,'#fff',600);label(1204,305,'100 nF',18,'#c8dce7')
 label(1010,409,'VMID',20,'#fff',600,'middle');label(1166,409,'GND',20,'#fff',600,'middle')
 label(771,458,'Ideal midband gain  0.50     /     Pole  1.77 kHz',22,'#6cf4d4',600)
 label(36,509,'Amber   SEC_I1      /      Mint   ADC_I1',19,'#c9d9e0')
 label(1284,509,'Assumes a stiff source and AC-stable VMID.',19,'#c9d9e0',500,'end')
 end('channel')
def fixture():
 start(1250,454,'RX simultaneous probe spacing, before and after the geometric study')
 label(40,54,'RX    /    Closing a 0.10 mm gap in probe spacing',36,'#fff',700)
 pts={x['Pad']:x for x in read('manufacturing/RX-staggered.csv')}
 for i,(x,mode) in enumerate([(42,'Original'),(652,'Staggered')]):
  label(x,115,mode,24,'#bcd8e6',600)
  xy=[]
  for k in ['R3.2','R48.1']:
   p=pts[k];u,v=(float(p[a]) for a in (['Old_X','Old_Y'] if i==0 else ['X_mm','Y_mm']))
   px=x+(u-23.35)*120;py=258-(v-40)*120
   xy.append((px,py));mid=x+((24 if k=='R3.2' else 27)-23.35)*120
   rect(mid-67.2,171,134.4,174,'#ab874a',5);rect(mid-(67.2 if k=='R3.2' else 0),183,67.2,150,'#586975',2)
   label(mid,377,k,18,'#c6e1ed',600,'middle')
  (a,b),(c,e)=xy
  hue=['#ffb47b','#79ebce'][i]
  path(f'M{a} {b}L{c} {e}',hue,3)
  for a,b in xy:
   circ(a,b,24,'#0a1c2a');circ(a,b,19,hue);circ(a,b,5,'#0a1c2a')
  label(x+505,115,'2.440 mm' if i==0 else '2.613 mm',23,hue,600,'end')
 label(40,428,'2.54 mm assumed pitch     /     0.40 mm probe diameter     /     Board geometry unchanged     /     Unqualified',20,'#bcd8e6')
 end('fixture')
if __name__=='__main__':cover();channel();fixture()
