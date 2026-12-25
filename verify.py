"""Verify evidence without touching it. Full replay runs in a temporary copy."""
from pathlib import Path
import argparse,csv,hashlib,os,sys,tempfile,shutil,subprocess,json
if not __debug__:raise RuntimeError('Assertions required')
root=Path(__file__).resolve().parent
def read(path):return list(csv.DictReader((root/path).open(encoding='utf-8-sig')))
def digest(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def check():
 expected={}
 for row in (root/'SHA256SUMS.txt').read_text().splitlines():
  h,n=row.split('  ',1)
  assert n not in expected and not Path(n).is_absolute() and '..' not in Path(n).parts
  expected[n]=h
 actual={f.relative_to(root).as_posix():digest(f) for f in root.rglob('*') if f.is_file() and f!=root/'SHA256SUMS.txt' and '.git' not in f.relative_to(root).parts}
 assert expected==actual,sorted(set(expected.items())^set(actual.items()))[:5]
 assert len(read('BOM.csv'))==295 and len(read('All-pins.csv'))==911
 assert all(x['Pad']==x['Schematic'] ==x['Altium compiled'] for x in read('All-pins.csv'))
 assert len(read('reports/Returns.csv'))==171 and len(read('reports/Fixture.csv'))==77
 assert len(read('reports/Traceability.csv'))==54 and len(read('reports/Options.csv'))==7
 assert len(read('reports/Costs.csv'))==84
 assert len(read('Motor-register.csv'))==30 and all(x['Enabled']=='NO' and x['Release']=='HOLD' for x in read('Motor-register.csv'))
 assert all(x['Enabled']=='NO' for x in read('reports/Motors.csv'))
 assert sum(int(x['Wider']) for x in read('reports/Boards.csv'))==192
 assert sum(x['F3_screen']=='Review' for x in read('reports/Stress.csv'))==28
 assert len(read('review/CT-trials.csv'))==792
 score=read('reports/Score.csv')
 assert sum(int(x['Weight']) for x in score)==100
 assert sum(int(x['Weight'])*round(float(x['F3'])*10) for x in score)==7033
 assert sum(int(x['Weight'])*round(float(x['F3_previous'])*10) for x in score)==6802
 portfolio=read('reports/Portfolio.csv')
 assert sum(int(x['Weight']) for x in portfolio)==100
 assert sum(int(x['Weight'])*round(float(x['Score'])*10) for x in portfolio)==8670
 before=read('reports/Stop-demand.csv');after=read('reports/Stop-comparison.csv')
 assert len(after)==576 and sum(int(x['Energy_path']) for x in after)==288
 assert all((a['Faults'],a['Energy_path'],a['False_clear'])==(b['Faults'],b['Energy_path'],b['Legacy_false']) for a,b in zip(before,after))
 expanded=read('reports/Stop-expanded.csv')
 assert len(expanded)==2952 and sum(int(x['Proposed_evidence']) for x in expanded)==84
 assert all(x['F3_clear']==x['False_clear']=='0' and x['Release']=='HOLD' and not(int(x['Energy_path']) and int(x['Proposed_evidence'])) for x in expanded+after)
 controls=read('reports/Stop-residual.csv')
 assert len(controls)==3 and all(x['False_clear']=='1' and x['F3_clear']=='0' for x in controls)
 lookups=read('review/Start-investigation.csv')
 assert len(lookups)==18 and all(not x['Verified_start_A'] and x['Release']=='HOLD' for x in lookups)
 assert {x['ID'] for x in lookups}=={str(i) for i in [*range(1,8),*range(17,28)]}
 starts=read('reports/Start-status.csv');challenges=read('reports/Start-challenges.csv')
 assert len(starts)==28 and len(challenges)==4032 and all(not x['OEM_start_A'] and x['Release']=='HOLD' for x in starts)
 for x in starts:assert sum(y['Code']==x['Code'] and y['V']==x['V'] and y['Release']=='HOLD' for y in challenges)==144
 cases=read('reports/Endurance.csv')
 assert len({tuple(x.values())[:6] for x in cases})==len(cases)==720
 assert all(x['Qualified']=='NO' for x in cases)
 for x in cases:
  remaining=.6*float(x['Wh'])-float(x['Output_Wh'])/.78-1.44
  assert abs(remaining-float(x['Left_Wh']))<1e-6 and (remaining>=0)==(x['Result']=='Within')
 assert len([x for x in cases if x['Wh']=='360.0' and x['Result']=='Within' and float(x['Reserve_pct'])>=28.22])==240
 assert len([x for x in cases if x['Wh']=='44.4' and x['Result']=='Within'])==24
 assert len(read('reports/Transfer.csv'))==480 and len(read('reports/Regulation.csv'))==324
 assert all((root/x['Evidence']).is_file() for x in read('reports/Tests.csv'))
 assert len(read('manufacturing/Routing.csv'))==295 and all(x['Disposition'] in {'DNI','HOLD'} for x in read('manufacturing/Routing.csv'))
 assert len(read('manufacturing/Stencil.csv'))==5344 and len(read('manufacturing/Separation.csv'))==5311
 assert len(read('manufacturing/Contact-loss.csv'))==821 and all(x['Result']=='Detected in model' for x in read('manufacturing/Contact-loss.csv'))
 assert len(read('manufacturing/RX-staggered.csv'))==14 and min(float(x['Nearest_mm']) for x in read('manufacturing/RX-staggered.csv'))>=2.54
 assert len(read('manufacturing/Traveler.csv'))==0
 inventory=read('reports/Altium-files.csv')
 assert len(set(x['File'] for x in inventory))==len(inventory)==87
 edits={x['Path']:x for x in read('reports/Path-edits.csv')}
 assert len(edits)==22 and all(actual[k]==x['Repository_SHA256'] for k,x in edits.items())
 assert len([k for k in edits if k.startswith('CAD/')])==18
 for x in inventory:
  key=x['File']
  assert actual[key]==x['Repository_SHA256'] and x['Run_SHA256']==x['Archive_SHA256']
  if key in edits:
   assert x['Role']=='Export' and x['Archive_SHA256']==edits[key]['Original_SHA256']
  else:assert actual[key]==x['Run_SHA256']
 for b in ('S1','T3','RX'):
  assert len([x for x in inventory if x['Board']==b and x['Role']=='Export'])==22
  c=next(x for x in read('reports/CAM.csv') if x['Board']==b)
  assert c['Rules']=='15' and c['Violations']=='0'
 assert len(read('reports/Placement.csv'))==295 and len(read('reports/Apertures.csv'))==1837
 assert len(read('reports/Bare-board.csv'))==650 and min(float(x['Gap_mm']) for x in read('reports/Gaps.csv'))>=.175
 assert len(read('reports/Burst-grid.csv'))==108
 assert (root/'reports/arm.txt').read_text().count('foreground pause latched')==2
 assert len(read('reports/Stop-demand.csv'))==576 and sum(int(x['False_clear']) for x in read('reports/Stop-demand.csv'))==4
 assert len(read('reports/Measurement.csv'))==50 and all(x['Release']=='HOLD' for x in read('reports/Measurement.csv'))
 assert len(read('reports/Reserve-replay.csv'))==96 and len(read('reports/Range-noise.csv'))==300
 assert (root/'reports/build.txt').read_text().count('PASS 131072')==2
 print('PASS',len(expected),'hashes, exact inventory, board counts, traceability, screens and 30 motor holds',flush=True)
def full(d):
 global root
 source=root;shutil.copytree(root,d,ignore=shutil.ignore_patterns('.git'));root=d
 import playwright
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','MGX_PY':sys.executable,'PLAYWRIGHT_PACKAGE':str(Path(playwright.__file__).parent/'driver/package')}
 def run(*cmd,lab=False):
  print('RUN',*cmd[1:],flush=True)
  subprocess.run(cmd,cwd=d/'Lab' if lab else d,env=env,check=True)
 def py(path,*args):run(sys.executable,path,*args)
 py('tools/boards.py')
 py('tools/production.py','--check')
 py('tools/traveler.py','--test')
 py('tools/plates.py','--check')
 py('tools/walkthrough.py')
 py('tools/portable.py')
 for b in ('S1','T3','RX'):py('tools/step_check.py',f'CAD/MGX-{b}-F3/MGX-{b}-F3.step')
 py('tools/build.py');py('tools/extras.py');py('Lab/firmware/emulate.py');py('Lab/firmware/virtual_uart.py')
 for k in ['check-telemetry','check-farmer','check-review','check-relay','check','check-browser']:run('node','service/'+k+'.mjs',lab=True)
 for k in ['contracts','models','compatibility','stress']:py('verification/'+k+'.py')
 for k in ['screens','spice','economics','trace','motor_review','evidence_gate','system_review','stop_review','start_review','endurance','transfer','viewer','dashboard','ui_test']:py('tools/'+k+'.py')
 for f in ['Lab/out/'+k+suffix for k in ('S1','T3','RX') for suffix in ('.wasm','-diagnostic.elf')]+['BOM.csv','All-pins.csv','MCU.csv','Input-sweep.csv','Frame-results.csv','Motor-compatibility.csv','review/CT-trials.csv','review/Point-evidence.csv','Dashboard.html','Board-explorer.html','verification/frame-summary.json']+['reports/'+k+'.csv' for k in ['Stop-comparison','Stop-expanded','Stop-residual','Start-status','Start-challenges','Endurance','Endurance-summary','Transfer','Regulation','Motors','Traceability','Boards','Measurement','Range-noise','Evidence-gaps','OEM-crosscheck','Duty','Reserve-replay','Stop-demand','Cut-sets','Feed','Thermal-limits','Gaps','Bare-board','Apertures','CAM','Placement','Burst-grid','Costs','Fixture','Returns','Decoupling','Rails','Stress','Spice','Frequency','Power','MonteCarlo','CT-window','ADC','Thermal']]:
  assert digest(d/f)==digest(source/f),f
 print('PASS deterministic result files and dashboards agree with archived evidence')
 root=source
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--full',action='store_true');args=parser.parse_args()
 check()
 if args.full:
  with tempfile.TemporaryDirectory(prefix='mgx-f3-') as tmp:full(Path(tmp)/'audit')
  check()
