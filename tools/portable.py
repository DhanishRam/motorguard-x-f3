"""Minimal offline checks using Clang and the Python standard library."""
import subprocess as sp,tempfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'Lab/firmware'
with tempfile.TemporaryDirectory() as tmp:
 count=0
 for platform,files in [('S1',['safety_matrix','test_controller']),('T3',['safety_matrix','test_controller']),('RX',['test_reserve','test_modem']),('OBSERVER',['proof_test'])]:
  for name in files:
   exe=str(Path(tmp)/name)
   sp.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-D'+platform,'-DIO_TEST','-fsanitize=undefined','-fno-sanitize-recover=all',str(src/(name+'.c')),'-o',exe],check=True)
   sp.run([exe],stdin=sp.DEVNULL,check=True)
   print('PASS',platform,name,flush=True)
   count+=1
 print('PASS',count,'isolated host programs. No physical I/O.')
