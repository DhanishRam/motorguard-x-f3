"""Offline design comparisons. No PLC, contactor, charging or switching interface."""
from screens_io import *
from itertools import product,combinations
# Model of two proposed external independent paths, each demanded open.
# Evaluate electrical current separately from reported feedback and mirror contacts.
def protection():
 faults=['A_weld','B_weld','A_stuck_drive','B_stuck_drive','A_stop_input_blind','B_stop_input_blind','A_mirror_false_open','B_mirror_false_open','I_false_zero','I_missing','A_mirror_missing','B_mirror_missing','common_drive','bypass_supply','MCU_stuck_request']
 rows=[]
 def demand(f):
  closed=[any(k in f for k in (j+'_weld',j+'_stuck_drive',j+'_stop_input_blind','common_drive')) for j in 'AB']
  energized=all(closed) or 'bypass_supply' in f
  reported=[None if j+'_mirror_missing' in f else state and j+'_mirror_false_open' not in f for j,state in zip('AB',closed)]
  amp=None if 'I_missing' in f else energized and 'I_false_zero' not in f
  clear=amp is False and all(x is False for x in reported)
  return energized,clear,any(closed)
 # Single, paired and triple faults. Include expected failures as evidence.
 minimal=[];misses=[]
 for n in range(4):
  for comb in combinations(faults,n):
   f=set(comb);live,clear,closed=demand(f)
   if live and not any(t<=f for t in minimal):minimal.append(f)
   if live and clear and not any(t<=f for t in misses):misses.append(f)
   if n==1 and comb[0] not in ('common_drive','bypass_supply'):assert not live
   if any('missing' in k for k in f):assert not clear
   rows.append(dict(Faults=' + '.join(comb) or 'None',Order=n,Energy_path=int(live),Reported_clear=int(clear),False_clear=int(live and clear),Latent_closed=int(closed and clear and not live),Disposition='Unacceptable path' if live else 'Inspect hidden fault' if closed and clear else 'Inhibited model'))
 assert len(rows)==576 and {'bypass_supply','I_false_zero'} in misses and {'A_weld','B_weld'} in minimal
 save('Stop-demand',rows)
 save('Cut-sets',[dict(Outcome=label,Order=len(g),Contributors=' + '.join(sorted(g))) for label,groups in [('Path remains',minimal),('False clear',misses)] for g in groups])
 print('Stop demand',len(rows),'energy paths',sum(x['Energy_path'] for x in rows),'false clears',sum(x['False_clear'] for x in rows),'minimal paths',len(minimal),'minimal false clears',len(misses))
 # Synthetic independent state monitor. Local reset needs release then a new
 # edge, healthy conditions and open feedback. Fresh demand also needs release.
 edges=0
 for release,reset,held,missing,stop,overload,phase,watchdog,loss in product([False,True],repeat=9):
  state='LOCK';prev_reset=True;prev_start=True
  for tick in range(7):
   fault=tick==0 or (tick>=3 and any([stop,overload,phase,watchdog,loss]))
   rst=tick==0 or (tick==1 and not release) or (tick==2 and reset)
   start=held or tick in [0,5]
   feedback=not missing
   if fault or not feedback:state='LOCK'
   elif state=='LOCK':
    if rst and not prev_reset and not start:state='READY'
   elif state=='READY' and not rst and start and not prev_start:state='RUN'
   prev_reset=rst;prev_start=start
   if tick<5 or fault or missing or not release or not reset or held:assert state!='RUN'
   if state=='RUN':edges+=1
 assert edges==2
 print('PASS 512 reset sequences, only one trace admits a fresh synthetic demand')
def energy():
 rows=[]
 # Three events per hour in baseline, or six or twelve. Ten-minute
 # blocks of weak coverage at beginning of each hour. Time step 1 second.
 sec=np.arange(3600*24)
 for condition,eff,available,health in [('reference',.85,.80,.90),('degraded',.78,.75,.80)]:
  for demand,normal,retry in [('scheduled',.10,.30),('weak',.20,.50),('search',.45,.90),('continuous',1.,1.)]:
   radio=np.where(sec%3600<600,sec%100<retry*100,sec%100<normal*100)
   for wakes,delay in product([3,6,12],[30,15,8]):
    bright=sec%(3600//wakes)<delay
    # 10 s local alarm override every hour, separate from switch wakes.
    bright|=(sec%3600>=1760)&(sec%3600<1770)
    W=.22+.09+np.where(bright,1.8,.08)+np.where(radio,2.,.22)
    gross=W.mean()*24/(eff*available*health)
    cap=44.4*eff*available*health
    depleted=np.where(np.cumsum(W)/3600>=cap)[0]
    rows.append(dict(Pack=condition,Network=demand,Wakes_h=wakes,Idle_s=delay,Radio_pct=r(radio.mean()*100),Mean_W=r(W.mean()),Needed_Wh=r(gross),Remaining_Wh=r(cap-W.mean()*24),First_empty_h=r((depleted[0]+1)/3600) if len(depleted) else 'Beyond 24',Budget='Within' if gross<=44.4 else 'Miss'))
 save('Duty',rows)
 print('RX 24 h schedules',len(rows),'misses',sum(x['Budget']=='Miss' for x in rows))
 therm=[]
 for t,vs,diode,thermal in product([40,50,60,70,75],[4.75,5,5.25],[.15,.45],[100.8,180,231.1]):
  vin=vs-diode;loss=vin*.0001
  imax=min(.5,((110-t)/thermal-loss)/(vin-3.3*.985))
  therm.append(dict(Ambient_C=t,Source_V=vs,Diode_V=diode,Theta=thermal,Ceiling_mA=r(imax*1000),With_20pct_reserve_mA=m.floor(.8*imax*1000),Tj_at_100mA=r(t+thermal*(loss+.1*(vin-3.3*.985)))))
 save('Thermal-limits',therm)
 print('Thermal cases',len(therm),'min reserved mA',min(x['With_20pct_reserve_mA'] for x in therm))
 # Total passive branch loop budget at the sustained peak and low input.
 rails=read('reports/Rails');feed=[]
 for p in rails:
  if p['Net']!='CELL5':continue
  for v,current,guard in product([4.75,4.90,4.95,5.0],[2.1,2.5],[0,50]):
   hot=float(p['Hot_mV'])/float(p['A'])
   total=(1000*(v-4.75)-guard)/current
   other=total-hot
   feed.append(dict(Board=p['Board'],Source_V=v,Peak_A=current,Reserve_mV=guard,Forward_hot_mOhm=r(hot),Total_max_mOhm=r(total),Remaining_mOhm=r(other),Status='Infeasible' if other<=0 else 'Bound only'))
 save('Feed',feed)
 print('Loop budget cases',len(feed),'infeasible',sum(x['Status']=='Infeasible' for x in feed))


def replay_reserve():
 import subprocess,tempfile
 with tempfile.TemporaryDirectory() as td:
  exe=td+'/energy'
  subprocess.run(['clang','-Wall','-Wextra','-Werror','-std=c11','-DRX','-fsanitize=undefined','-fno-sanitize-recover=all','Lab/firmware/reserve_day.c','-o',exe],check=True)
  text=subprocess.check_output([exe],text=True)
 rows=list(csv.DictReader(text.splitlines()))
 assert len(rows)==96
 for a,b in zip(rows[::2],rows[1::2]):
  assert a['Policy']=='fixed30' and b['Policy']=='adaptive'
  assert float(b['Hours'])>=float(a['Hours']) and float(b['Remaining_Wh'])>=float(a['Remaining_Wh'])
 save('Reserve-replay',rows)
 print('PASS',len(rows),'fixed and adaptive one-second policy traces. Adaptive misses',sum(x['Result']=='Miss' for x in rows[1::2]),'of 48')
if __name__=='__main__':protection();energy();replay_reserve()
