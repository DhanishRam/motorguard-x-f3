from screens_io import *
from itertools import product
import tempfile,subprocess
def main():
 src={x['ID']:x for x in read('review/Start-investigation')}
 points=[x for x in read('reports/Measurement') if x['Start_basis']=='Assumed 10x']
 hashes={x['File ID']:x['SHA256'] for x in read('reports/Sources')}
 assert len(src)==18 and len(points)==28 and set(src)=={x['ID'] for x in points}
 motors={x['ID']:x for x in read('reports/Motors')}
 shots=[];audit=[]
 for x in points:
  a=src[x['ID']];oem=motors[x['ID']]
  shakti=int(x['ID'])<8
  assert a['Code']==x['Code'] and a['SHA256']==hashes['1' if shakti else x['ID']]
  assert not a['Verified_start_A'] and a['Release']=='HOLD' and oem['Evidence']=='Missing'
  assert all(a['Query_'+str(j)] for j in range(1,5))
  # Shakti only. No QF ratio assigned to a Kirloskar estimate.
  if shakti:
   j=oem['V'].split(' / ').index(x['V'])
   fla=float(oem['Full_A'].split(' / ')[j])
  audit.append(dict(ID=x['ID'],Code=x['Code'],V=x['V'],Phase=x['Phase'],Hz=x['Hz'],
    OEM_start_A='',Family_scenario_low_A=r(4*fla) if shakti else '',Family_scenario_high_A=r(6*fla) if shakti else '',
    Scope='QF family only' if shakti else 'No applicable ratio',Required='Exact winding and starter, RMS line amps vs time at hot and cold, voltage, duty and test record',Release='HOLD'))
 with tempfile.TemporaryDirectory() as td:
  for board in ('S1','T3'):
   exe=td+'/'+board
   subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined,address','-fno-sanitize-recover=all','-D'+board,'Lab/firmware/start_test.c','-o',exe],check=True)
   trials=list(product([x for x in points if x['Board']==board],[1,4,6,9,10,12],[200,980,1000,1600],range(6)))
   feed=''.join('%s %d %d %d %d\n'%(x['V'],round(1000*float(x['FLA_high_A'])),k,d,f) for x,k,d,f in trials)
   results=subprocess.check_output([exe],input=feed,text=True).splitlines()
   assert len(results)==len(trials)
   for (x,k,d,f),res in zip(trials,results):
    time,cause=map(int,res.split())
    expected=(20,4) if k>=10 else (100,[0,2048,2048,1,0,128 if board=='S1' else 131072][f]) if f else (1000,2) if d>=1000 and k>2 else (-1,0)
    assert time==expected[0] and (bool(cause&expected[1]) if expected[1] else not cause),(x['ID'],k,d,f,res,expected)
    shots.append(dict(ID=x['ID'],Code=x['Code'],V=x['V'],Board=board,Ratio=k,Duration_ms=d,
      At_100ms=['none','invalid','stale','sag','stop','lost_current'][f],Drop_ms=time,Cause_mask=cause,Release='HOLD'))
 save('Start-status',audit);save('Start-challenges',shots)
 print('PASS',len(shots),'synthetic controller starts,',len(points),'points,',len(src),'missing OEM currents preserved')
if __name__=='__main__':main()
