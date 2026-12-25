"""Optional check against the original F2 tree. Does not modify either design."""
from screens_io import *
import olefile,sys,hashlib,struct,json
parent=Path(sys.argv[1]);manifest=Path('history/SHA256SUMS.txt')
assert manifest.read_bytes()==(parent/'SHA256SUMS.txt').read_bytes()
for row in manifest.read_text().splitlines():
 h,f=row.split('  ',1);assert hashlib.sha256((parent/f).read_bytes()).hexdigest()==h
out=[]
for b in ['S1','T3','RX']:
 name='MGX-'+b+'-F3';base=name[:-1]+'2'
 a=parent/'CAD'/base;d=Path('CAD')/name
 counts=0
 for ext in ['PcbLib','step']:
  assert (a/(base+'.'+ext)).read_bytes()==(d/(name+'.'+ext)).read_bytes()
 for ext in ['PrjPcb','OutJob']:
  assert (a/(base+'.'+ext)).read_bytes().replace(base.encode(),name.encode())==(d/(name+'.'+ext)).read_bytes()
 for ext in ['PcbDoc','SchDoc']:
  with olefile.OleFileIO(next(a.glob('*.'+ext))) as old,olefile.OleFileIO(next(d.glob('*.'+ext))) as new:
   assert old.listdir()==new.listdir()
   for key in old.listdir():
    p=old.openstream(key).read();q=new.openstream(key).read()
    if p==q:continue
    path='/'.join(key)
    if path=='Tracks6/Data':
     pos=0;assert len(p)==len(q)
     while pos<len(p):
      n=struct.unpack_from('<I',p,pos+1)[0]+5
      if p[pos:pos+n]!=q[pos:pos+n]:
       assert p[pos+5]==1 and p[pos:pos+34]==q[pos:pos+34] and p[pos+38:pos+n]==q[pos+38:pos+n]
       assert struct.unpack_from('<i',p,pos+34)[0]<struct.unpack_from('<i',q,pos+34)[0]
       counts+=1
      pos+=n
    else:
     assert path in ['FileHeader','Board6/Data','Components6/Data','Texts6/Data']
     assert p.replace(base.encode(),name.encode()).replace(b'   F2',b'   F3').replace(b'|TEXT=F2|NAME=Revision',b'|TEXT=F3|NAME=Revision').replace(b'4k7',b'2k7')==q
    out.append(dict(Board=b,File=ext,Stream=path,Bytes=len(q),F2=hashlib.sha256(p).hexdigest(),F3=hashlib.sha256(q).hexdigest()))
 assert counts==len(read(str(d/'engineering/widths')))
 print(b,'width changes',counts,'other copper, holes, rules, placement, libraries, STEP unchanged')
save('CAD-delta',out)
