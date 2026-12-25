"""Trace expected passive paths in the compiled netlist. Does not disable ERC."""
import re,csv
def paths(folder,compiled):
 b=folder.name.split('-')[1]
 by={r+'.'+p:n for (r,p),n in compiled.items()}
 evidence={}
 def check(net,pins):
  for pin in pins.split():assert by[pin]==net,(pin,net,by[pin])
 def path(n,src,through,sink,origin,explain):
  check(origin,src+' '+through+'.1')
  check(n,through+'.2 '+sink)
  evidence[n]=[src,through,sink,origin,explain]
 if b=='RX':
  path('HMI_IN','DS1.2','R3','U11.2','HMI_TX','Display TX through series resistor. Confirm cable direction and levels')
  path('HMI_RX','U12.4','R4','DS1.3','HMI_OUT','Buffer output through series resistor. Verify power sequencing')
  for j,(n,pin) in enumerate([('START_N',15),('STOP_N',14),('MUTE_N',16)]):
   path(n,'U2.5','R'+str(10+j),f'SW{j+1}.1 U1.{pin}','V33','Active low. Check pull-up, debounce and switch continuity')
   check('GND',f'SW{j+1}.2')
 else:
  for j,p in enumerate([7,8,15,16,11,12][:2 if b=='S1' else 6]):
   ch='VI'[j%2]+str(j//2+1)
   path('ADC_'+ch,f'J{4+j}.1',f'R{10+2*j}',f'U1.{p} R{11+2*j}.1','SEC_'+ch,'Floating external secondary. Verify scaling and unclipped startup')
   check('VMID',f'J{4+j}.2 R{11+2*j}.2 U4.1 U4.4')
  for j,ch in enumerate(['TEMP','DEPTH','TANK','FLOW','PRESS']):
   path('AI_'+ch,f'J{21+j}.1 R{31+j}.1',f'R{36+j}',f'U{5+j//4}.{4+j%4}','IN_'+ch,'Conditioned current loop. Check 100 ohm shunt, limiting and calibration')
   check('GND',f'J{21+j}.2 R{31+j}.2')
  for j,(s,n,p) in enumerate(zip(['PANEL_GOOD','RM_EN','UPS_OK','TAMP_OK'],['SUPPLY_OK','AI_REMOTE','AI_UPS','AI_TAMP'],['U1.14','U6.5','U6.6','U6.7'])):
   path(n,f'J28.{j+1}',f'R{50+j}',f'{p} R{54+j}.1',s,'External logic with pull-down. Verify valid high, cable break and settling')
   check('GND',f'R{54+j}.2 J28.5')
  path('TEMP','U2.5','R6','RT1.2 U1.13','V33','Board NTC divider. Not motor temperature')
  path('BIAS_IN','U2.5','R3','R4.2 U4.3','V33','Midpoint divider. Check startup and bias current')
  check('GND','RT1.1 R4.1')
  rail='GND' if b=='S1' else 'V33'
  check(rail,'R5.2');check('TYPE','R5.1 U1.3')
  evidence['TYPE']=['R5.2','R5','U1.3',rail,'Static type strap. Verify PC15 at boot with LSE off']
 return evidence

def verify(folder,html,compiled,olefile,records,params):
 from path_model import model,apply
 from pathlib import Path
 from hashlib import sha256
 from copy import deepcopy
 b=folder.name.split('-')[1]
 base=folder.resolve().parents[1]
 before=base/'verification/before'
 hashes={p['File']:p['SHA256'] for p in csv.DictReader((before/'CAD-checksums.csv').open(encoding='utf-8-sig'))}
 oldname=folder.name.replace('-F3','-F1')
 rel='CAD/'+oldname+'/'
 def digest(p):return sha256(p.read_bytes()).hexdigest()
 for name in [oldname+'.html','01_'+oldname+'.SchDoc']:
  assert digest(before/(name+'.baseline'))==next(h for f,h in hashes.items() if f.startswith(rel) and "/DRC/" not in f and Path(f).name==name)
 prior={(r['Ref'],r['Pin']):None if r['Net']=='NC' else r['Net'] for r in csv.DictReader((base/'inputs'/(b+'-connections.csv')).open(encoding='utf-8-sig'))}
 assert compiled==prior,list(set(compiled.items())^set(prior.items()))[:5]
 raw=(before/(oldname+'.html.baseline')).read_text(encoding='latin1')
 warnings=re.findall(r'Net (\w+) has no driving source',raw)
 assert len(warnings)=={'RX':5,'S1':14,'T3':18}[b]==len(set(warnings))
 assert re.findall(r'<td class="column1">([^<]+)</td>',html)==['Successful Compile; No Violations Found.']
 assert not re.search('has no driving source',html)
 sheet=next(folder.glob('*.SchDoc'))
 def read(p):
  with olefile.OleFileIO(p) as d:
   return [params(r) for r, in records(d.openstream('FileHeader').read())]
 old=read(before/('01_'+oldname+'.SchDoc.baseline'));new=read(sheet)
 expected=deepcopy(old[1:])
 roles,networks=apply(expected,b)
 assert len(expected)==len(new[1:])
 assert not any(e.get('RECORD')=='22' for e in new)
 refs={i['OWNERINDEX']:i['TEXT'] for i in new[1:] if i.get('RECORD')=='34'}
 def key(r):return refs[r['OWNERINDEX']]+'.'+r['DESIGNATOR']
 oldtypes={key(r):int(r['ELECTRICAL']) for r in old[1:] if r.get('RECORD')=='2'}
 newtypes={key(r):int(r['ELECTRICAL']) for r in new[1:] if r.get('RECORD')=='2'}
 assert {p for p in newtypes if newtypes[p]!=oldtypes[p]}==set(roles)
 for p,(t,n) in roles.items():
  assert oldtypes[p]==4 and newtypes[p]==t and compiled[tuple(p.split('.'))]==n
 evidence=paths(folder,compiled)
 assert set(warnings)==set(evidence)==set(networks)
 baseline={r['ERC warning net']:list(r.values())[2:] for r in csv.DictReader((before/'paths.csv').open(encoding='utf-8-sig')) if r['Board']==b}
 assert evidence==baseline
 rows=[];tests=0
 for n in sorted(evidence):
  src,via,targets,up,check=evidence[n]
  driver,feed,port=networks[n]
  assert compiled[tuple(driver.split('.'))]==n
  assert all(newtypes[p]==0 for p in targets.split() if p.startswith(('U','DS')))
  assert any(newtypes[p]==0 for p in targets.split())
  assert newtypes[driver]==(3 if driver.startswith('SW') else 2)
  assert compiled[tuple(feed.split('.'))]==('GND' if driver.startswith('SW') else up)
  # Disconnect a different real endpoint in a copy of the compiled netlist.
  # Verify failure of the upstream check, the series path and the receiving IC.
  for pin in {src.split()[0],feed,driver,*targets.split()}:
   trial=compiled.copy();trial[tuple(pin.split('.'))]=None
   try:paths(folder,trial)
   except AssertionError:tests+=1
   else:raise RuntimeError('Undetected break on '+pin+' '+n)
  rows.append([b,n,'Clean',driver,'Sink or open' if driver.startswith('SW') else 'Passive transfer',src,via,targets,up,check])
 with (folder/'engineering/ERC-paths.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['Board','Net','Altium ERC','Signal terminal','Role','Origin pins','Series or bias','Receiving pins','Origin net','Bench check']);w.writerows(rows)
 with (folder/'engineering/Pin-roles.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['Board','Pin','Net','Before','Signal flow model'])
  for p,(t,n) in sorted(roles.items()):w.writerow([b,p,n,'Passive',{0:'Input',2:'Output',3:'Open collector'}[t]])
 print('Baseline comparison: F1 pin-to-net assignment retained. No added directives.')
 print('Electrical model:',len(roles),'contextual terminal roles,',tests,'simulated broken endpoints rejected by path audit.')
 print('Altium ERC: 0 errors, 0 warnings.',len(warnings),'historical paths rechecked. Hardware verification pending.')



