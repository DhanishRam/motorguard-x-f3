import math as m,numpy as np,csv,collections
from pathlib import Path
def read(f):return list(csv.DictReader(open(f+'.csv',encoding='utf-8-sig')))
def save(k,rows):
 with open('reports/'+k+'.csv','w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
def r(x):return round(float(x),5)
