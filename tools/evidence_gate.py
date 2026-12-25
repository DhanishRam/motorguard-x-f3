"""Read-only audit of future motor evidence. This has no approval path."""
from screens_io import *
from decimal import Decimal,InvalidOperation
import sys
identity=('ID','Code','Model','Board','Phase','V','Hz')
numbers=('Rated_A','Cold_start_A','Hot_start_A','Cold_seconds','Hot_seconds','Starts_hour','Rest_seconds')
references=('Plate','Winding','Starter','CT_curve','VT_curve','Protection_review','Calibration','Reviewer')
def match(x):return tuple(x[k] for k in identity)
def assess(template,rows):
 if len(rows)!=50 or any(set(x)!=set(template[0]) for x in rows):raise ValueError('Wrong schema or count')
 expected=set(map(match,template))
 if len(expected)!=50 or set(map(match,rows))!=expected:raise ValueError('Missing, duplicate or substituted variant')
 result=[]
 for x in rows:
  if x['Release']!='HOLD':raise ValueError('Release prohibited')
  missing=[];errors=[]
  for k in references:
   if not x[k].strip() or x[k].strip().lower() in ('?','unknown','n/a','none','tbd','pending','-'):missing.append(k)
  for k in numbers:
   if not x[k].strip():missing.append(k);continue
   try:v=Decimal(x[k])
   except InvalidOperation:errors.append(k);continue
   if not v.is_finite() or v<=0 or v>1000000 or (k=='Starts_hour' and v!=int(v)):errors.append(k)
  if errors:raise ValueError('Invalid numeric fields '+str(errors))
  result.append(dict(ID=x['ID'],V=x['V'],Missing=' '.join(missing),Verdict='Incomplete' if missing else 'Independent review required',Release='HOLD'))
 return result
def read_submission(path):
 with open(path,newline='',encoding='utf-8-sig') as f:
  r=csv.DictReader(f)
  if not r.fieldnames or len(r.fieldnames)!=len(set(r.fieldnames)):raise ValueError('Duplicate or absent columns')
  rows=list(r)
  if any(None in x or None in x.values() for x in rows):raise ValueError('Malformed row')
  return rows
def test():
 t=read('review/Point-evidence')
 actual=assess(t,t);assert all(x['Verdict']=='Incomplete' for x in actual)
 bad=0
 for j,x in enumerate(t):
  for k in identity+('Release',)+numbers:
   for v in (['0','-1','NaN','Inf','bad'] if k in numbers else ['OTHER']):
    rows=t.copy();rows[j]={**x,k:v}
    try:assess(t,rows)
    except ValueError:bad+=1
    else:raise AssertionError(k)
  rows=t.copy();rows[j]=t[(j+1)%len(t)]
  try:assess(t,rows)
  except ValueError:bad+=1
  else:raise AssertionError('Duplicate')
 full=[dict(x,**{k:'test-ref' for k in references},**{k:'1' for k in numbers}) for x in t]
 assert all(x['Verdict']=='Independent review required' and x['Release']=='HOLD' for x in assess(t,full))
 save('Evidence-gaps',actual)
 print('PASS',bad,'malformed or swapped rows blocked, 50 complete synthetic rows still held')
if __name__=='__main__':
 if len(sys.argv)==1:test()
 else:
  for x in assess(read('review/Point-evidence'),read_submission(sys.argv[1])):print(x)
