"""One-minute read-only design review. No external dependencies."""
from pathlib import Path
from math import pi,sqrt,hypot,isclose
import json,csv,itertools
ROOT=Path(__file__).resolve().parents[1]
def read(p):
 with (ROOT/(p+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def need(condition):
 if not condition:raise ValueError('Design changed. Review supporting evidence.')
def review():
 board=json.loads((ROOT/'CAD/MGX-T3-F3/engineering/board.json').read_text())
 nets={x['Component']+'.'+x['Pin']:x['Altium compiled'] for x in read('All-pins') if x['Board']=='T3'}
 bom={x['ref']:x['value'] for x in read('BOM') if x['Board']=='T3'}
 for line,pins in {'SEC_I1':'J5.1 R12.1','ADC_I1':'R12.2 R13.1 C11.1 U1.8','VMID':'J5.2 R13.2','GND':'C11.2'}.items():
  for pin in pins.split():need(nets[pin]==board['pads'][pin]['net']==line)
 need(bom['R12']==bom['R13']=='1k8 0.1%' and bom['C11']=='100n')
 def gain(r1,r2,c,rs,f):
  g=r2/(r1+r2+rs);tau=c*(r1+rs)*g
  return g/hypot(1,2*pi*f*tau)
 print('01  T3  /  J5.1  ->  R12  ->  ADC_I1  ->  U1.8 (PA1)')
 print('Ideal low-frequency gain 0.5000. Pole %.2f Hz.'%(1/(2*pi*900*100e-9)))
 for f in [50,1600,3200]:
  trials=[gain(1800*a,1800*b,100e-9*c,r,f) for a,b,c,r in itertools.product([.999,1.001],[.999,1.001],[.9,1.1],[0,100])]
  print(f'{f:4d} Hz   {min(trials):.5f} to {max(trials):.5f} V/V over 16 corners')
 print('02  RX  /  Check every pair of proposed fixture contacts')
 pts=read('manufacturing/RX-staggered');need(len(pts)==14)
 def closest(prefix,suffix):
  xy=[(float(x[prefix+'X'+suffix]),float(x[prefix+'Y'+suffix])) for x in pts]
  return min(hypot(x-u,y-v) for (x,y),(u,v) in itertools.combinations(xy,2))
 old,new=closest('Old_',''),closest('','_mm')
 need(old<2.54<new)
 print(f'91 pairs. Limiting pitch {old:.3f} -> {new:.3f} mm. Margin {(new-2.54)*1000:.1f} um.')
 print('03  S1  /  Why wider copper routes alone cannot fix modem bursts')
 row=next(x for x in read('reports/Rails') if x['Board']=='S1' and x['Net']=='CELL5')
 hot=float(row['Hot_mV'])/float(row['A'])
 available=(4950-4750-50)/2.1-hot
 need(isclose(available,67.00592,abs_tol=.00001))
 print(f'4.95 V source, 2.1 A peak. {available:.2f} milliohms left for the rest of the loop.')
 print('04  Stop demand  /  Original false indications')
 old=read('reports/Stop-demand');revised=read('reports/Stop-comparison')
 need(len(old)==len(revised)==576)
 tests=[(x,y) for x,y in zip(old,revised) if x['False_clear']=='1']
 need(len(tests)==4 and all(x['Faults']==y['Faults'] and y['Energy_path']=='1' and y['Proposed_evidence']=='0' for x,y in tests))
 for _,x in tests:print('  Indication withheld, bypass live  | ',x['Faults'])
 need(sum(int(x['False_clear']) for x in read('reports/Stop-residual'))==3)
 print('Three shared or combined failures still defeat the concept. All motors on HOLD.')
if __name__=='__main__':review()
