"""Offline authorization envelope validator. No private key storage or install path."""
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
import struct,hashlib
FMT=struct.Struct('>4s2s16sBQQQ32s')
def admit(pub,record,blob,board,serial,kind,floor,utc):
 if type(utc)!=int or utc<=0 or type(floor)!=int or floor<0 or len(record)!=FMT.size+64 or not blob:return False
 try:pub.verify(record[-64:],record[:-64])
 except InvalidSignature:return False
 m,b,s,k,v,start,stop,h=FMT.unpack(record[:-64])
 return (m==b'MGX3' and b==board and b in (b'S1',b'T3',b'RX') and len(serial)==16 and s==serial and
         k==kind and k in (1,2) and v>floor and start<=utc<stop and stop-start<=86400 and
         len(blob)<=(256 if k==1 else 65536) and hashlib.sha256(blob).digest()==h)
if __name__=='__main__':
 assert __debug__
 sk=Ed25519PrivateKey.generate();pk=sk.public_key();serial=b'TEST-UNIT-000001'
 for kind in (1,2):
  blob=bytes([kind])*256
  meta=FMT.pack(b'MGX3',b'T3',serial,kind,7,110,140,hashlib.sha256(blob).digest())
  signed=meta+sk.sign(meta)
  args=[pk,signed,blob,b'T3',serial,kind,6,110]
  assert admit(*args)
  for i in range(len(signed)*8):
   q=bytearray(signed);q[i//8]^=1<<(i%8)
   assert not admit(pk,bytes(q),*args[2:])
  for i,v in [(0,Ed25519PrivateKey.generate().public_key()),(1,signed[:-1]),(2,b'wrong'),(3,b'S1'),(4,b'0'*16),(5,3-kind),(6,7),(6,8),(7,None),(7,109),(7,140)]:
   a=args.copy();a[i]=v;assert not admit(*a)
 print('PASS ephemeral signed configuration and image envelopes, all',len(signed)*8*2,'single-bit mutations, wrong key, body, device, kind, rollback and expiry')
