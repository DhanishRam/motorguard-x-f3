import tempfile,subprocess as sp,sys
with tempfile.TemporaryDirectory() as d:
 sp.run(['clang','-std=c11','-Werror','-Wall','-Wextra','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all','Lab/firmware/dma_review.c','-o',d+'/dma','-lm'],check=True)
 sp.run([d+'/dma'],check=True)
sp.run([sys.executable,'Lab/service/offline_record.py'],check=True)
with tempfile.TemporaryDirectory() as d:
 for k in ('S1','T3'):
  sp.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined','-fno-sanitize-recover=all','-D'+k,'Lab/firmware/soak.c','-o',d+'/soak'],check=True)
  sp.run([d+'/soak'],check=True)
