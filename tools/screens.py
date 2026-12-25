import math as m,numpy as np,csv,collections
from pathlib import Path
def read(f):return list(csv.DictReader(open(f+'.csv',encoding='utf-8-sig')))
def save(k,rows):
 with open('reports/'+k+'.csv','w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
def r(x):return round(float(x),5)
assert __debug__
stress=read('history/Stress')
for i,x in enumerate(stress):
 v=float(x['Result'])
 if i<10:
  v=.8473*2727*int(x['Assumption'].split()[0])*.001
  why='2k7 1% fitted design. Standard mode target only. Measure installed capacitance and parallel pulls.'
 elif i<34:why='Original thermal sensitivity retained. See Thermal for package scenarios. Bound load or redesign.'
 elif i<48:why='Require isolated upstream fault limit and rail-off containment. No protection credit.'
 elif i<60:why='Cap-only bound retained. Separate input path proposed. See Spice for source dependence.'
 elif i<64:why='Measure aperture times and transducer phase. Prohibit derived billing.'
 elif i<66:why='Only 1k retained. 10k rejected counterfactual.'
 else:why='Continuous stress retained. Duty-cycle alternative in Power. No measured savings.'
 x.update(F3_result=r(v),F3_screen='Review' if v>float(x['Review criterion']) else 'Within assumption',Disposition=why)
print('Common grid exceptions',sum(x['Screen']=='Review' for x in stress),sum(x['F3_screen']=='Review' for x in stress))
save('Stress',stress)
thermal=[]
for theta in [100.8,180,231.1]:
 for ta in [25,60,75]:
  for vin in [4.75,5.25]:
   for ma in (40,100,120,200,300):
    power=(vin-.15-3.3)*ma/1000+.0005
    tj=ta+theta*power
    thermal.append(dict(KperW=theta,Ta=ta,Vin=vin,Load_mA=ma,Power_W=r(power),Tj_C=r(tj),Review=tj>110))
save('Thermal',thermal)
rx=[]
for name,logic,screen,dim,on,active,idle,duty,alarm,conv,usable,ret in [
 ('Minimum connected estimate',.14,1.6,.06,1,.55,.16,.1,.01,.9,.85,1),
 ('Typical scheduled',.18,1.6,.06,3,1.3,.22,.18,.03,.85,.8,.9),
 ('Weak scheduled',.20,1.6,.06,4,1.3,.30,.25,.07,.85,.8,.9),
 ('Retry scheduled',.22,1.8,.08,3,2,.22,.2,.09,.85,.8,.9),
 ('Worst continuous',.22,1.8,.08,60,2,.22,1,.14,.78,.75,.8)]:
 hmi=dim+(screen-dim)*on/60;radio=idle+(active-idle)*duty;w=logic+hmi+radio+alarm;eff=conv*usable*ret
 rx.append(dict(Scenario=name,Logic_W=logic,Screen_W=screen,Dim_W=dim,Minutes_per_hour=on,LTE_active_W=active,LTE_idle_W=idle,Duty=duty,Alarm_W=alarm,Efficiency=conv,Accessible=usable,Retention=ret,Mean_W=r(w),Hours=r(44.4*eff/w),Wh_for_24h=r(24*w/eff),Max_duty_24h=r((44.4*eff/24-logic-hmi-alarm-idle)/(active-idle)),Verified='NO'))
save('Power',rx)
rng=np.random.default_rng(32142);N=50000
def varies(n,t):return n*rng.uniform(1-t,1+t,N)
def tf(a,b,z):
 x=varies(a,.001)+z;y=varies(b,.001);k=2*m.pi*50*varies(1e-7,.1)*x*y/(x+y)
 return y/(x+y)/np.hypot(1,k),np.degrees(np.arctan(k))
ct,pc=tf(1800,1800,rng.uniform(0,100,N));vt,pv=tf(10000,1000,0)
vs=rng.uniform(4.75,5.25,N);drop=rng.uniform(.15,.45,N)
tj=rng.uniform(25,60,N)+rng.uniform(100.8,231.1,N)*((vs-drop-3.3)*rng.uniform(.04,.2,N)+.0005)
metrics={'CT gain':ct,'VT gain':vt,'Absolute pole skew deg':abs(pc-pv),'Junction C':tj,'I2C rise ns':.8473*varies(2700,.01)*rng.uniform(50,400,N)*.001}
save('MonteCarlo',[dict(Metric=k,N=N,**dict(zip(['min','p05','median','p95','max'],map(r,np.percentile(a,[0,5,50,95,100]))))) for k,a in metrics.items()])
ad=[]
for freq in [45,49,50,51,55]:
 for rms in [0,2,10,100,1000,1500]:
  for noise in [0,1,3]:
   ph=np.arange(128)[:,None]*m.pi/64
   samples=np.rint(2048+2**.5*rms*np.sin(ph+2*m.pi*freq*np.arange(64)/3200)+rng.normal(0,noise,(128,64)))
   clip=np.any((samples<=0)|(samples>=4095),axis=1)
   err=abs(np.std(samples[~clip],axis=1)-rms)
   ad.append(dict(Hz=freq,RMS_counts=rms,Noise_sigma=noise,Frames=128,Clipped=int(clip.sum()),Peak_abs_error_counts=r(max(err)) if len(err) else 'Rejected',Interpretation='Flat input ambiguous' if not rms else 'Synthetic'))
save('ADC',ad)
ctrows=[]
for x in read('Kirloskar-estimates'):
 i=int(x['ID']);a=746*float(x['HP'])/float(x['V'])/(1 if x['Board']=='S1' else m.sqrt(3))
 low=a/.65**2*11;high=a/.9**2*25
 trial=m.ceil((low+high)/2)
 assert low<=trial<=high
 for tol in (0,.05,.1):
  ctrows.append(dict(ID=i,Model=x['Model'],Board=x['Board'],Bound_expansion=tol,Min_FS_A=r(low*(1+tol)),Max_FS_A=r(high*(1-tol)),Trial_FS_A=trial,Trial_covers=low*(1+tol)<=trial<=high*(1-tol),Quarter_counts_ideal=r((a/.9**2*.25)/trial*.1665*4096/3.3),Original_grid=x['First CT covering grid A'],Status='Mathematical only. HOLD'))
save('CT-window',ctrows)
assert sum(x['Original_grid']=='None' for x in ctrows)==12
print('50k draws, synthetic ADC',sum(x['Frames'] for x in ad),'clipped',sum(x['Clipped'] for x in ad))
# Independent host estimator. Fit at a supplied frequency, include bias, third and fifth.
sensitivity=[]
for freq in [45,49,50,51,55]:
 t=np.arange(64)/3200;ph=np.arange(128)[:,None]*m.pi/64
 for amp in [3,100,900]:
  for harm in [0,.15]:
   f=2*m.pi*freq*t+ph
   y=np.rint(2048+amp*m.sqrt(2)*(np.sin(f)+harm*np.sin(3*f+.4))+rng.normal(0,1,f.shape))
   target=amp*m.sqrt(1+harm*harm)
   for delta in [-.2,0,.2]:
    theta=2*m.pi*(freq+delta)*t
    design=np.stack([np.ones(64)]+[fn(h*theta) for h in (1,3,5) for fn in (np.cos,np.sin)],axis=1)
    beta=np.linalg.lstsq(design,y.T,rcond=None)[0]
    err=abs(np.sqrt((beta[1:]**2).sum(axis=0)/2)-target)
    naive=abs(y.std(axis=1)-target)
    sensitivity.append(dict(Frequency=freq,Reference_error_Hz=delta,Fundamental=amp,Third_fraction=harm,Frames=128,Original_peak_counts=r(naive.max()),Fit_peak_counts=r(err.max()),Status='Host only. Needs qualified frequency.'))
save('Frequency',sensitivity)
for name in ['Original_peak_counts','Fit_peak_counts']:
 print(name,max(x[name] for x in sensitivity if x['Fundamental']==900))
