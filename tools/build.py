"""Build and exercise only non-actuating targets. Run from project root."""
import os,sys,subprocess as sp,struct,tempfile,shutil
from pathlib import Path
assert __debug__
os.chdir('Lab')
def run(*args):sp.run(args,check=True)
def zz(*args):run(sys.executable,'-m','ziglang','cc',*args)
target=['-target','thumb-freestanding-eabi','-mcpu=cortex_m0plus']
with tempfile.TemporaryDirectory() as td:
 for board in ['S1','T3','RX']:
  macro='-D'+board
  opts=['-Os','-Wall','-Wextra','-Werror',macro,'-ffreestanding','-fno-builtin']
  name='out/'+board
  zz('-std=c11',*opts,'-target','wasm32-freestanding','-nostdlib','-Wl,--no-entry','-rdynamic','firmware/runtime.c','-o',name+'.wasm')
  zz('-std=gnu11',*target,*opts,'-ffunction-sections','-fstack-usage','-c','firmware/device.c','-o',td+'/'+board+'.o')
  zz(*target,'-nostdlib','-Wl,--entry=Reset_Handler','-Wl,--gc-sections','-Wl,-T,firmware/device.ld','-s',td+'/'+board+'.o','-o',name+'-diagnostic.elf')
  elf=Path(name+'-diagnostic.elf').read_bytes()
  off=struct.unpack_from('<I',elf,28)[0];sz,n=struct.unpack_from('<HH',elf,42)
  seg=[struct.unpack_from('<8I',elf,off+sz*i) for i in range(n)]
  flash=max(x[3]+x[4]-0x08000000 for x in seg if x[0]==1 and x[4] and x[3]<0x20000000)
  ram=max(x[2]+x[5]-0x20000000 for x in seg if x[0]==1 and x[2]>=0x20000000)
  assert 0<flash<=65536 and 0<ram<=6144
  print(board,'flash high-water bytes',flash,'static RAM span',ram,'stack space',8192-ram,flush=True)
  for f in Path(td).glob(board+'*.su'):shutil.copy(f,'../reports/'+board+'-stack.tsv')
  for unit in ['core','ports','test_transport','test_modem']+(['display','interaction','test_reserve'] if board=='RX' else ['test_controller','test_meter','safety_matrix']):
   flags=[] if unit in ('interaction','safety_matrix','test_reserve') else ['-DIO_TEST' if unit.startswith('test_') else '-DTEST']
   src='firmware/'+unit+'.c'
   run('clang','-std=c11','-Wall','-Wextra','-Werror',macro,*flags,'-fsanitize=undefined,address','-fno-sanitize-recover=all',src,'-o',td+'/unit')
   run(td+'/unit')
   run('clang','--analyze',macro,*flags,src,'-o',os.devnull)
   print('Sanitized',board,unit,flush=True)
 for path in Path('.').rglob('*.mjs'):run('node','--check',str(path))
