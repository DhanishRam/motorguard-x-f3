from pathlib import Path
import math,json,csv,struct,re,hashlib
from collections import Counter
root=Path(__file__).resolve().parents[1]
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def save(file,rows):
 with (root/file).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
proof=read(root/'All-pins.csv')
src=root/'review/Source-motors.csv'
rows=read(src)
assert [int(q['ID']) for q in rows]==list(range(1,31))
assert Counter(q['Phase'] for q in rows)=={'Single':10,'Three':20}
for row in rows:
 i=int(row['ID'])
 row['D1 ideal range']=row.pop('CT screen if nominal at full load')
 peak=None
 if row['Multiple']:
  ratio=float(row['Locked rotor or IA A'])/float(row['Catalogue full load A'])
  peak=ratio*.1665*math.sqrt(2/(1+(math.pi*100*900*1e-7)**2))
 row['F2 ideal ADC min V']=round(1.65-peak,4) if peak else 'Unknown'
 row['F2 ideal ADC max V']=round(1.65+peak,4) if peak else 'Unknown'
 row['F2 screening']='Within ideal rails only' if peak and peak<1.65 else 'Missing start data' if not peak else 'Clips'
 row['Trial priority']='First group' if i in (17,8,12,2,27,21,16) else 'Separate variants' if i in (19,20) else 'Exact rating needed' if i>=28 else 'Subsequent'
 row['Blocker']=('Exact voltage, ' if i>=28 else '')+('start current, ' if not peak else '')+'nameplate, measured start duration, CT range, coil interface, protection, leads, rest interval and five calibrated sensors'
 row['Owner']='Motor and panel engineer'
 row['Enabled']='NO';assert row['Release']=='HOLD'
assert sum(r['F2 screening']=='Within ideal rails only' for r in rows)==9
from motor_fit import evaluate
evaluate(root,rows,proof,save)
