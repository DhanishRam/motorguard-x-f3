from screens_io import *
import tempfile,subprocess
with tempfile.TemporaryDirectory() as td:
 exe=td+'/endurance'
 subprocess.run(['clang','-std=c11','-O2','-Wall','-Wextra','-Werror','-DRX','-fsanitize=undefined','-fno-sanitize-recover=all','Lab/firmware/endurance.c','-o',exe],check=True)
 rows=list(csv.DictReader(subprocess.check_output([exe],text=True).splitlines()))
assert len(rows)==720
summary=[]
for x in rows:
 capacity=float(x['Wh'])*.75*.80
 alarm=x['Network']=='sustained_alarm'
 a,b,u=map(int,[x['Radio_s'],x['Bright_s'],x['Priority_s']])
 assert 86400>=min(a,b)>=u and max(a,b)<=86400
 if alarm:assert a==b==u==86400
 if x['Traffic']=='forced':assert a==86400
 if x['Traffic']=='batch' and not alarm:assert a==4*864+240
 # Independent integral over component on-times. Input-side overhead follows conversion.
 out=(24*(.22+(.14 if alarm else .09)+.08+.22)+(a*1.78+b*1.72)/3600)*int(x['Load_pct'])/100
 used=out/.78+24*.06
 left=capacity-used
 assert abs(used-float(x['Input_Wh']))<1e-6 and abs(out-float(x['Output_Wh']))<1e-6 and abs(left-float(x['Left_Wh']))<1e-6
 assert (left<0)==(0<float(x['Empty_h'])<=24)
 if alarm and left<0:assert abs(float(x['Empty_h'])-24*capacity/used)<1e-6
 x.update(Min_nominal_Wh=r(used/.60),Reserve_pct=r(100*left/capacity),Result='Miss' if left<0 else 'Within',Qualified='NO')
for wh in ('44.4','108.0','360.0'):
 for policy in ('unrestricted','batch','tail10','forced'):
  for load in ('100','120'):
   for scenario in ('regular','sustained_alarm'):
    group=[x for x in rows if x['Wh']==wh and x['Traffic']==policy and x['Load_pct']==load and (x['Network']=='sustained_alarm')==(scenario=='sustained_alarm')]
    ok=sum(x['Result']=='Within' for x in group)
    worst=min(x['Reserve_pct'] for x in group)
    summary.append(dict(Wh=wh,Traffic=policy,Load_pct=load,Scenario=scenario,Pass=ok,Total=len(group),Min_reserve_pct=worst))
    if wh=='360.0':assert ok==len(group) and worst>=25
    if wh=='44.4' and scenario=='regular' and load=='100' and policy=='batch':assert ok==24
    if wh=='44.4' and policy=='forced':assert not ok
save('Endurance',rows);save('Endurance-summary',summary)
print('PASS',len(rows),'degraded 24 h C traces cross-checked, worst 360 Wh residual',min(x['Reserve_pct'] for x in rows if x['Wh']=='360.0'),'%')
