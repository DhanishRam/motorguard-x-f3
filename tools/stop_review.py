"""Generate observations independently of the compiled diagnostic observer."""
from screens_io import *
from itertools import combinations
import tempfile,subprocess

def plant(f):
 closed=[any(j+s in f for s in ('_weld','_stuck_drive','_stop_input_blind')) or 'common_drive' in f for j in 'AB']
 live=all(closed) or 'bypass_supply' in f
 valid=proved=0
 for i,(name,positive) in enumerate(zip(('A_mirror','B_mirror','I','V1','V2','motion','pressure','isolation'),[
  not closed[0] or 'A_mirror_false_open' in f,not closed[1] or 'B_mirror_false_open' in f,
  not live or 'I_false_zero' in f or 'open_load' in f,
  not live or 'V1_false_zero' in f or 'shared_blind' in f,
  not live or 'V2_false_zero' in f or 'shared_blind' in f,
  'coast' not in f,'pressure_held' not in f,'isolation_absent' not in f])):
  if name+'_missing' not in f:valid|=1<<i
  if positive:proved|=1<<i
 # A bypass can energize a stationary unloaded terminal even if the normal
 # supply is locally isolated. Neither movement nor pressure follows voltage.
 return live,valid,proved,int('MCU_stuck_request' in f)

def main():
 old=read('reports/Stop-demand')
 base=[set(x['Faults'].split(' + ')) if x['Order']!='0' else set() for x in old]
 names=sorted(set.union(*base))+['V1_false_zero','V2_false_zero','V1_missing','V2_missing',
   'open_load','coast','pressure_held','isolation_absent','motion_missing','pressure_missing','isolation_missing']
 expanded=[set(c) for i in range(4) for c in combinations(names,i)]
 extra=[{'bypass_supply',a,'shared_blind'} for a in ['I_false_zero','open_load']]+[
  {'bypass_supply','I_false_zero','V1_false_zero','V2_false_zero'}]
 allsets=base+expanded+extra
 rows=[plant(f) for f in allsets]
 with tempfile.TemporaryDirectory() as td:
  exe=td+'/proof'
  subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','Lab/firmware/proof_test.c','-o',exe],check=True)
  def probe(fitted):
   # F3 cannot provide independent dual voltage, isolation, motion or pressure proof.
   data=''.join(f'{v if fitted else v&7} {a} {r}\n' for _,v,a,r in rows)
   return list(map(int,subprocess.check_output([exe],input=data,text=True).splitlines()))
  result,board=probe(True),probe(False)
 assert len(board)==len(rows)==len(result) and not any(board)
 out=[]
 for i,(f,(live,v,a,request),reported) in enumerate(zip(allsets,rows,result)):
  if i<len(old):
   prev=old[i]
   assert live==int(prev['Energy_path']) and ((v&a&7)==7)==int(prev['Reported_clear'])
  # Independent expectations on the physical challenge, never inputs to observer.
  if i<len(rows)-len(extra):
   if live or request or any(x.endswith('_missing') for x in f) or f&{'coast','pressure_held','isolation_absent'}:assert not reported
  out.append(dict(Faults=old[i]['Faults'] if i<len(old) else ' + '.join(sorted(f)) or 'None',
   Energy_path=int(live),Valid_mask=v,Observed_mask=a,Request=request,
   Legacy_false=int(live and (v&a&7)==7),Proposed_evidence=reported,False_clear=int(live and reported),F3_clear=board[i],Release='HOLD'))
 n=len(old);before=out[:n];after=out[n:-len(extra)];residual=out[-len(extra):]
 assert sum(x['Legacy_false'] for x in before)==4 and sum(x['Energy_path'] for x in before)==288
 assert sum(x['Proposed_evidence'] for x in after)>0 and all(x['False_clear'] for x in residual)
 save('Stop-comparison',before);save('Stop-expanded',after);save('Stop-residual',residual)
 print('PASS C observer 65536 validity/value pairs, 512 timed disturbances, wrap and held acknowledgements')
 for label,block in [('Original',before),('Expanded',after),('Residual adversarial controls',residual)]:
  print(label,len(block),'live',sum(x['Energy_path'] for x in block),'positive synthetic indications',sum(x['Proposed_evidence'] for x in block),'false indications',sum(x['False_clear'] for x in block),'F3 indications',sum(x['F3_clear'] for x in block))
if __name__=='__main__':main()
