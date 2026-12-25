"""Offline review of an external pilot evidence directory. Never releases product."""
from pathlib import Path
import csv,hashlib,itertools,re,sys,tempfile
from datetime import date
from production import ROOT,require
fields='Lot Serial Board Rev PCB_SHA256 Firmware_SHA256 Assembly_lot Inspection Calibration Test_date Calibration_due Nonconformance Disposition'.split()
steps='Receiving Bare_board Assembly Visual Electrical Functional Final_review'.split()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def references(board):
 return digest(ROOT/f'CAD/MGX-{board}-F3/MGX-{board}-F3.PcbDoc'),digest(ROOT/f'Lab/out/{board}-diagnostic.elf')
def inspect(path):
 with (path/'Traveler.csv').open(encoding='utf-8-sig',newline='') as f:
  r=csv.DictReader(f);require(r.fieldnames==fields,'schema');records=list(r)
 require(records,'empty submission')
 seen=set();lot=None;proofs=set();issues=[]
 for index,x in enumerate(records):
  require(None not in x and None not in x.values(),'malformed row')
  for k in ['Lot','Serial','Assembly_lot','Calibration','Inspection']:
   require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{1,47}',x[k]),'invalid identifier')
  b=x['Board'];sn=x['Serial'];lot=lot or x['Lot']
  require(x['Lot']==lot and b in ('S1','T3','RX') and x['Rev']=='F3','mixed lot or unknown revision')
  require((x['PCB_SHA256'],x['Firmware_SHA256'])==references(b),'build mismatch')
  require(x['Disposition']=='HOLD' and x['Nonconformance'] in ('OPEN','NONE'),'invalid disposition')
  require(date.fromisoformat(x['Test_date'])<=date.fromisoformat(x['Calibration_due']),'calibration expired')
  if x['Nonconformance']=='OPEN':issues.append(sn)
  require(sn not in seen,'duplicate serial');seen.add(sn)
  folder=path/sn;require(folder.is_dir() and not folder.is_symlink() and folder.resolve().parent==path.resolve(),'record directory')
  for phase in steps:
   # Strict naming prevents a CSV from selecting arbitrary files.
   p=folder/(phase+'.txt')
   require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=1_000_000,'evidence missing')
   h=digest(p);require(h not in proofs,'reused proof');proofs.add(h)
   head,_,body=p.read_text(encoding='utf-8').partition('\n')
   require(head=='|'.join((lot,sn,b,phase,x['Inspection'])) and body.strip(),'identity or empty evidence')
 require(not issues,'unresolved nonconformance')
 return f'{len(seen)} records, {len(proofs)} files. Structure only. Independent review required. HOLD'
def template(path,records=()):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(records)
def test():
 require((ROOT/'manufacturing/Traveler.csv').read_text()==' '.join(fields).replace(' ',',')+'\n','template')
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);records=[]
  for b in ('S1','T3','RX'):
   sn='TEST-'+b
   records.append(dict(zip(fields,('TEST',sn,b,'F3',*references(b),'LOT01','DEMO','CAL01','2026-01-02','2026-01-02','NONE','HOLD'))))
   (d/sn).mkdir()
   for phase in steps:(d/sn/(phase+'.txt')).write_text('|'.join(('TEST',sn,b,phase,'DEMO'))+'\nSynthetic test only')
  p=d/'Traveler.csv';template(p,records);require(inspect(d).endswith('HOLD'),'hold')
  bad=0
  def reject():
   try:inspect(d)
   except ValueError:return 1
   raise AssertionError('bad lot accepted')
  for i,x in enumerate(records):
   for k,v in [('Board','X'),('Rev','F4'),('Serial','../escape'),('Serial',records[i-1]['Serial']),('Lot','BAD'),('Test_date','2026-01-03'),('Test_date','invalid'),('Disposition','RELEASE'),('Nonconformance','OPEN'),('PCB_SHA256','0'*64),('Firmware_SHA256','0'*64),('Inspection','OTHER')]:
    changed=records.copy();changed[i]={**x,k:v};template(p,changed);bad+=reject()
   template(p,records)
   for phase in steps:
    f=d/x['Serial']/(phase+'.txt');original=f.read_bytes();f.unlink();bad+=reject()
    f.write_bytes((d/records[i-1]['Serial']/(phase+'.txt')).read_bytes());bad+=reject();f.write_bytes(original)
  template(p);bad+=reject()
  require(bad==79,'tests incomplete')
  print('PASS',bad,'invalid submissions rejected. Complete synthetic lot held.')
if __name__=='__main__':
 if sys.argv[1:]==['--test']:test()
 elif len(sys.argv)==2:print(inspect(Path(sys.argv[1])))
 else:raise SystemExit('Use --test or an external evidence directory')
