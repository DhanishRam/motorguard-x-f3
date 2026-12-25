"""Instance-level ERC signal flow. Model the transfer across each passive two-port
and the cable at its actual signal entry. Do not change the generic passive library.
All references are discrete physical parts, with no implied gain or isolation."""
from pathlib import Path
import csv
def model(b):
 roles={}; networks={}
 def add(pin,typ,net):
  assert pin not in roles,pin
  roles[pin]=(typ,net)
 def transfer(r,up,dn,external=None,rev=False):
  if external:add(external,2,up)
  src,sink=(2,1) if rev else (1,2)
  add(f'R{r}.{src}',0,up)
  add(f'R{r}.{sink}',2,dn)
  networks[dn]=(f'R{r}.{sink}',f'R{r}.{src}',external or 'On board')
 if b=='RX':
  transfer(3,'HMI_TX','HMI_IN')
  transfer(4,'HMI_OUT','HMI_RX')
  for j,n in enumerate(['START_N','STOP_N','MUTE_N'],1):
   # A normally open contact sinks to ground or floats. No active high drive.
   add(f'SW{j}.1',3,n)
   networks[n]=(f'SW{j}.1',f'SW{j}.2','Contact to ground')
 else:
  assert b in ('S1','T3')
  for j in range(2 if b=='S1' else 6):
   ch='VI'[j%2]+str(j//2+1)
   transfer(10+2*j,'SEC_'+ch,'ADC_'+ch,f'J{4+j}.1')
  for j,ch in enumerate(['TEMP','DEPTH','TANK','FLOW','PRESS']):
   transfer(36+j,'IN_'+ch,'AI_'+ch,f'J{21+j}.1')
  for j,(s,n) in enumerate(zip(['PANEL_GOOD','RM_EN','UPS_OK','TAMP_OK'],['SUPPLY_OK','AI_REMOTE','AI_UPS','AI_TAMP'])):
   transfer(50+j,s,n,f'J28.{j+1}')
  transfer(3,'V33','BIAS_IN')
  transfer(6,'V33','TEMP')
  transfer(5,'GND' if b=='S1' else 'V33','TYPE',rev=True)
 return roles,networks

def apply(rr,b):
 refs={int(e['OWNERINDEX']):e['TEXT'] for e in rr if int(e['RECORD'])==34}
 roles,nets=model(b)
 selected=set()
 for r in rr:
  if int(r['RECORD'])!=2:continue
  name=refs[int(r['OWNERINDEX'])]+'.'+str(r['DESIGNATOR'])
  if name not in roles:continue
  typ,n=roles[name]
  assert int(r['ELECTRICAL']) in (4,typ),(name,r)
  r['ELECTRICAL']=str(typ) if isinstance(r['ELECTRICAL'],str) else typ
  component=rr[int(r['OWNERINDEX'])]
  kind='External source at harness' if name.startswith('J') else 'Contact to ground, sink or open' if name.startswith('SW') else 'Passive network, ERC signal flow'
  if ' [ERC ' not in component['COMPONENTDESCRIPTION']:
   component['COMPONENTDESCRIPTION']+=' [ERC '+kind+']'
  selected.add(name)
 assert selected==set(roles)
 for e in rr:
  if int(e['RECORD'])==4 and e.get('TEXT','').endswith('ENGINEERING SAMPLE'):
   e['TEXT']=e['TEXT'].replace('ENGINEERING SAMPLE','ERC 1    /    REVIEW')
  if int(e['RECORD'])==4 and e.get('TEXT','').endswith('3.3 V signalling'):
   e['TEXT']='5 V auxiliary / 3.3 V logic. ERC arrows show signal flow through passive parts.'
 return roles,nets

if __name__=='__main__':
 import schdoc,sys
 exec((Path(__file__).parent/'audit.py').read_text().split('root=')[0])
 root=Path(__file__).resolve().parents[1]
 from struct import unpack_from
 for b in ['RX','T3','S1']:
  folder=root/'CAD'/('MGX-'+b+'-F1')
  sheet=next(folder.glob('*.SchDoc'))
  with olefile.OleFileIO(sheet) as d:
   data=d.openstream('FileHeader').read()
  rr=[];i=0
  while i<len(data):
   length=unpack_from('<I',data,i)[0];i+=4
   rr.append(data[i:i+length-1].decode('ascii'));i+=length
  header=rr.pop(0)
  rows=[dict(s.split('=',1) for s in row.split('|')[1:]) for row in rr]
  def encode():
   return b''.join(schdoc.record(line) for line in [header]+[''.join('|'+k+'='+str(v) for k,v in row.items()) for row in rows])
  assert encode()==data
  roles,nets=apply(rows,b)
  pins={p['Component']+'.'+p['Pin']:p['Schematic'] for p in csv.DictReader((folder/'engineering/Connection-proof.csv').open())}
  assert all(pins[a]==n for a,(t,n) in roles.items())
  print(b,len(roles),len(nets),len(data),len(encode()))
  if '--write' in sys.argv and data!=encode():
   schdoc.compound(sheet,encode())


