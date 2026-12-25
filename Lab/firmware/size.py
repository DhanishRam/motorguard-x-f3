from pathlib import Path
import sys,struct
b=Path(sys.argv[1]).read_bytes()
assert b[:6]==b'\x7fELF\x01\x01' and b'commit_state' in b and b'recover_state' in b
offset=struct.unpack_from('<I',b,32)[0]
size,n=struct.unpack_from('<HH',b,46)
flash=ram=0
for i in range(n):
 name,t,flags,addr,pos,length=struct.unpack_from('<6I',b,offset+i*size)
 if not flags&2:continue
 if addr==0x08000000:assert b[pos:pos+8]==bytes(8)
 if addr>=0x20000000:
  ram=max(ram,addr+length-0x20000000)
  if t!=8:flash+=length
 else:flash=max(flash,addr+length-0x08000000)
assert 2000<flash<=65536 and 0<ram<=6144
print(sys.argv[2],flash,'bytes flash including placeholder vectors,',ram,'bytes static RAM, no startup or peripheral backend')
