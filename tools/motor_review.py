"""OEM identity checks and hypothetical isolated measurement paths. No control output."""
from screens_io import *
import subprocess,re,json
from pathlib import Path
def key(x):return (x['ID'],x['Board'],x['Model'],x['Phase'],x['V at 50 Hz'])
def catalog():
 urls=['https://www.kirloskarpumps.com/kirloskar-pumps/wp-content/uploads/'+z for z in
  ['2024/12/KDS-single-phase-pump.pdf#page=3','2024/12/KDS_GMC-Three-Phase-Monobloc-Pump.pdf#page=3','2020/03/KOS.pdf#page=2']]
 # ID, chart row, phase, voltage, kW, pipe pair, nominal HP, model, reference head, L/s
 data=[(17,2,'Single',210,.75,50,50,1,'KDS-112',8,5.5),
 (20,20,'Three',415,2.2,65,50,3,'KDS-325++',20,7.0),
 (21,22,'Three',400,3.7,100,100,5,'KDS-515+',10,28),
 (22,25,'Three',400,3.7,65,50,5,'KDS-538+',20,8.45),
 (23,35,'Three',400,3.7,50,50,5,'KDS-550++',40,3.7),
 (24,26,'Three',400,5.5,100,100,7.5,'KDS-822++',20,20),
 (25,29,'Three',400,5.5,65,65,7.5,'KDS-844++',30,9),
 (27,13,'Three',380,3.7,65,50,5,'KOS-538+',32,6.8)]
 rows=[];src={int(q['ID']):q for q in read('Online-evidence')}
 for i,row,ph,v,kw,s,d,hp,model,head,q in data:
  x=src[i];url=x['OEM data']
  pipe=tuple(map(int,re.search(r'size-(\d+)-?mm-x-(\d+)-?mm',url).groups()))
  assert x['Model'].replace(' ','-')==model and x['Phase']==ph and float(x['HP'])==hp and float(x['50 Hz V'])==v
  outcome='Cross-reference' if pipe==(s,d) else 'Reject pipe mismatch'
  hydraulic=9.80665*head*q/1000
  assert 0<hydraulic<kw
  rows.append(dict(ID=i,SKU=x['OEM lookup code'],Model=model,Phase=ph,V=v,Chart_kW=kw,Chart_pipe=f'{s}x{d}',Listing_pipe=f'{pipe[0]}x{pipe[1]}',Head_m=head,Flow_Lps=q,Water_kW=r(hydraulic),Result=outcome,Row=row,Chart=urls[0 if i==17 else 2 if i==27 else 1],Listing=url,Release='HOLD'))
 assert [t['ID'] for t in rows if t['Result'].startswith('Reject')]==[23]
 save('OEM-crosscheck',rows)
 return {z['ID']:z for z in rows}
def analyze():
 chart=catalog()
 points=read('Rating-check');official=read('Online-evidence')
 assert len(points)==len(set(map(key,points)))==50
 screens=[];series=[];templates=[];frames=[]
 gmin=.333*.95*4096/3.45*(1798.2/m.hypot(1801.8+100+1798.2,2*m.pi*50*110e-9*1901.8*1798.2))
 gmax=.333*1.05*4096/3.15*(1801.8/(1798.2+1801.8))
 for p in points:
  i=int(p['ID']);v=int(p['V at 50 Hz']);master=official[i-1];ph=p['Phase'];code=master['OEM lookup code']
  assert all(p[k]==master[k] for k in ('Model','Board','Phase','ID')) and p['Release']=='HOLD'
  assert str(v) in master['50 Hz V'].split(' / ') and p['Board']==('S1' if ph=='Single' else 'T3')
  if p['Full load A']:
   low=high=float(p['Full load A'])
  else:
   assert 17<=i<=27
   a=float(master['HP'])*746/(v*(m.sqrt(3) if ph=='Three' else 1))
   low=a/.9**2;high=a/.65**2
  scenario=float(p['Starting A']) if p['Starting A'] else high*10
  basis='Assumed 10x' if not p['Starting A'] else p['Basis']
  lo=.9*low;hi=1.1*high;surge=1.1*scenario
  # Exploratory sizes, rounded upward to whole amperes. No hardware selection.
  fine=m.ceil(1.25*hi);coarse=m.ceil(1.10*surge)
  quarter=.25*lo
  min_ct=coarse*12/gmin
  max_ct=fine*.90
  assert surge<=coarse/1.10+1e-8
  k=dict(ID=i,Code=code,Model=p['Model'],Board=p['Board'],Phase=ph,V=v,Hz=50)
  worst={}
  for window,fs in [('single',coarse),('split',fine)]:
   # Independent quantization/noise trial at 1/4 load. 50 Hz is coherent only at 50.
   angles=np.arange(64)[None,:]/3200
   freq=np.repeat(np.array([47.,50.,53.]),16)[:,None]
   phase=np.tile(np.arange(16)*np.pi/8,3)[:,None]
   rng=np.random.default_rng(100000*i+v)
   signal=np.sqrt(2)*np.sin(2*np.pi*freq*angles+phase)
   for noise in [0,1,3]:
    z=rng.normal(0,noise,signal.shape)
    actual=quarter*gmin/fs
    codes=np.rint(2048+actual*signal+z)
    assert codes.min()>0 and codes.max()<4095
    frames.append((p["Board"],codes.astype(int).tolist()))
    error=abs(codes.std(axis=1)/actual-1)*100
    worst[window,noise]=float(error.max())
    series.append(dict(**k,Path=window,Noise_counts=noise,Frames=48,Counts_RMS=r(actual),Max_abs_pct=r(error.max()),P95_abs_pct=r(np.percentile(error,95)),Release='HOLD'))
  screen=quarter*gmin/fine>=12 and min_ct<=max_ct and worst['split',1]<=10
  screens.append(dict(**k,Run_basis='HP sensitivity' if not p['Full load A'] else 'Family' if i>=28 else 'Catalogue',Start_basis=basis,FLA_low_A=r(lo),FLA_high_A=r(hi),Start_test_A=r(surge),Fine_FS_A=fine,Wide_FS_A=coarse,Single_counts=r(quarter*gmin/coarse),Split_counts=r(quarter*gmin/fine),Overlap_low_A=r(min_ct),Overlap_high_A=r(max_ct),Wide_peak_counts_at_CF3=r(3*gmax*surge/coarse),Single_err_pct=r(worst['single',1]),Split_err_pct=r(worst['split',1]),Candidate='Simulated only' if screen else 'Insufficient',Release='HOLD'))
  templates.append(dict(**k,Plate='',Winding='',Rated_A='',Cold_start_A='',Hot_start_A='',Cold_seconds='',Hot_seconds='',Starts_hour='',Rest_seconds='',Starter='',CT_curve='',VT_curve='',Protection_review='',Calibration='',Reviewer='',Release='HOLD'))
 assert len(screens)==50 and len(series)==300
 save('Measurement',screens);save('Range-noise',series)
 out=Path('review/Point-evidence.csv')
 with out.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,templates[0]);w.writeheader();w.writerows(templates)
 subprocess.run(['node','tools/range_rms.mjs'],input=json.dumps(frames).encode(),check=True)
 print('50 voltage points, 30 identities, 8 chart checks, 1 port mismatch. Synthetic frames',len(series)*48)
 print('Worst quarter-load error with noise sigma 1 count',[(k,max(x[k] for x in screens)) for k in ['Single_err_pct','Split_err_pct']])
 print('Hypothetical split candidates',sum(x['Candidate']=='Simulated only' for x in screens),'of 50. All held.')
if __name__=='__main__':analyze()
