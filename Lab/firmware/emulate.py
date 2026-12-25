"""Run diagnostic ARM images with scripted MMIO. No hardware access."""
import struct,sys,os
from pathlib import Path
sys.path.append(str(Path(os.getenv('TEMP','.'))/'MGX_C1_build_deps'))
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_MODE_MCLASS,UC_HOOK_MEM_WRITE,UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR
def run(board,bad,virtual=None):
 b=virtual.read_bytes() if virtual else (Path(__file__).resolve().parents[1]/'out'/(board+'-diagnostic.elf')).read_bytes()
 assert b[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<H',b,18)[0]==40
 cpu=Uc(UC_ARCH_ARM,UC_MODE_THUMB|UC_MODE_MCLASS)
 base=0x8000000
 for a,n in [(base,65536),(0x20000000,8192),(0x40000000,0x30000),(0x50000000,0x3000),(0xe000e000,4096)]:cpu.mem_map(a,n)
 entry,offset=struct.unpack_from('<II',b,24)
 step,count=struct.unpack_from('<HH',b,42)
 for i in range(count):
  t,pos,va,pa,n,m,flags,align=struct.unpack_from('<8I',b,offset+i*step)
  if t==1 and n:
   assert base<=pa<pa+n<=base+65536
   cpu.mem_write(pa,b[pos:pos+n])
 def word(a):return int.from_bytes(cpu.mem_read(a,4),'little')
 def put(a,v):cpu.mem_write(a,v.to_bytes(4,'little'))
 vec=struct.unpack('<48I',cpu.mem_read(base,192))
 assert vec[0]==0x20002000 and entry==vec[1] and all(base<x<base+65536 and x&1 for x in vec[1:])
 sections=struct.unpack_from('<I',b,32)[0]
 stride,total,index=struct.unpack_from('<HHH',b,46)
 strings=struct.unpack_from('<I',b,sections+stride*index+16)[0]
 addresses={}
 for k in range(total):
  label,t,flags,addr=struct.unpack_from('<4I',b,sections+k*stride)
  addresses[b[strings+label:].split(bytes(1),1)[0]]=addr
 cpu.mem_write(vec[0]-2048,b"\xcc"*2048)
 cpu.reg_write(UC_ARM_REG_SP,vec[0])
 a,bp,adc,i2c,uart,modem,tim=0x50000000,0x50000400,0x40012400,0x40005400,0x40013800,0x40004400,0x40000400
 wd=a+20 if board=='RX' else bp+20
 events=[];screen=bytearray();at=bytearray();devices=set();writes=[];samples=[]
 def checksum(buf):
  val=65535
  for x in buf:
   val^=x
   for _ in range(8):val=(val>>1)^(0xa001 if val&1 else 0)
  return val
 eeprom=bytearray(2560)
 eeprom[512:533]=struct.pack('<5IB',0,4096,12,7,0,2)
 eeprom[533:536]=struct.pack('<HB',checksum(eeprom[512:533]),165)
 gauge={0:10,32:208,33:57,34:0,35:0,36:76,37:0}
 dev=pos=index=0
 def wr(u,op,addr,size,v,data):
  nonlocal dev,pos,index
  if addr==i2c+4:
   dev=(v>>1)&127
   if not v&1024:pos=index=0
  if addr==i2c+40 and dev==45:pos=v&255
  if addr==i2c+40 and dev==80:
   if index<2:pos=pos*256+(v&255)
   else:
    assert 512<=pos<2560
    eeprom[pos]=v&255
    pos+=1
   index+=1
  if addr==wd:events.append(v)
  if addr==uart+40:screen.append(v&255)
  if addr==modem+40:at.append(v&255)
  if addr==i2c+4:devices.add((v>>1)&127)
  if addr==i2c+40:writes.append(v&255)
  if board!='RX':
   if addr in (a+20,a+24):assert not v&32768
   if addr in (bp+20,bp+24):assert not v&8
 incoming=[];meter=[]
 def rd(u,op,addr,size,v,data):
  nonlocal pos
  if addr==i2c+36 and dev==45:put(addr,gauge[pos]);pos+=1
  if addr==i2c+36 and dev==80:
   put(addr,eeprom[pos]);pos+=1
  if addr==adc:put(addr,0 if bad else 0x280d)
  if addr==adc+8:put(addr,1)
  if addr==adc+64:samples.append(addr);put(addr,2000+len(samples)%100)
  if addr==i2c+24:put(addr,16 if bad else 102)
  if addr in (uart+28,modem+28):put(addr,160 if incoming and addr==modem+28 else 128)
  if addr==uart+28:put(addr,224 if meter else 192)
  if addr==uart+36 and meter:put(addr,meter.pop(0))
  if addr==modem+36 and incoming:put(addr,incoming.pop(0))
 for addr,end in [(0x40000000,0x4002ffff),(a,a+0x2fff)]:
  cpu.hook_add(UC_HOOK_MEM_WRITE,wr,begin=addr,end=end)
 cpu.hook_add(UC_HOOK_MEM_READ,rd,begin=0x40000000,end=0x4002ffff)
 def irq(idx):
  c=cpu.context_save()
  cpu.reg_write(UC_ARM_REG_LR,base+65535)
  cpu.emu_start(vec[idx],base+65534,count=3000)
  assert cpu.reg_read(UC_ARM_REG_PC)==base+65534
  cpu.context_restore(c)
 if board!='RX':
  trace=addresses[b'.trace']
  energy=addresses[b'.meter']
  put(a+16,128);put(bp+16,192);put(a+0x810,0x4000 if board=='S1' else 0xc000)
 if virtual and board=='RX':
  put(a+16,128);put(bp+16,3)
 cpu.emu_start(entry,0,count=400000)
 if virtual:
  assert word(modem+12)==139
  def advance(payload=b'',ticks=0,supply=True):
   if board!='RX':put(a+16,128 if supply else 0)
   incoming.extend(payload)
   while incoming:irq(44)
   for _ in range(ticks):irq(15)
   cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=90000)
   result=bytes(at),bytes(screen)
   at.clear();screen.clear()
   return result
  at.clear();screen.clear()
  advance.last_ack=lambda:word(addresses[b".wire"])
  return advance
 assert word(0xe000e014)==15999 and word(bp+36)&255==0x66
 if board!='RX':
  assert word(energy)==0
  put(energy,1)
  assert word(a)>>30==1 and (word(bp)>>6)&3==1
  if not bad:
   assert word(adc+40)==(3 if board=='S1' else 0x333)
   for i in range(64):irq(32)
   assert len(samples)==64*(2 if board=='S1' else 6),len(samples)
   assert word(tim)==0
 def service_frame(i):
  if board!='RX' and not bad and i%4==3 and word(tim)==1:
   for j in range(64):irq(32)
 for i in range(160):
  service_frame(i)
  if board!='RX':
   if i==20:put(bp+16,128)
   if i==40:put(a+16,0)
   if i==65:put(a+16,128)
   if i==90:put(bp+16,64)
   if i==110:put(a+0x810,0xc000 if board=='S1' else 0x4000)
  for j in range(10):irq(15)
  cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=24000)
  if board!='RX' and i==103:
   for _ in range(9):irq(43)
   assert screen[:6]==bytes([1,4,0,72,0,2]),screen
   if not bad:
    meter.extend([1,4,4,63,192,0,0])
    crc=65535
    for octet in meter:
     crc^=octet
     for _ in range(8):crc=(crc>>1)^(0xa001 if crc&1 else 0)
    meter.extend([crc&255,crc>>8])
    for _ in range(9):irq(43)
  if board!='RX' and i in (30,55,80,105,150):
   stamp,trip,flags,losses,restored,invalid,valid,seq=struct.unpack('<8I',cpu.mem_read(trace,32))
   assert seq>0 and stamp>=i*10-60 and trip&4096 and not flags&3 and not valid
   assert bool(flags&4)==(i!=55) and bool(flags&8)==(i!=150)
   assert losses==int(i>=55) and bool(restored)==(i>=80)
 if bad and board!="RX":assert len(events)==0,events
 else:assert len(events)>=7 and all(x!=y for x,y in zip(events,events[1:])),events
 assert at==b'AT\r',at
 if not bad:
  for response,command in [(b'OK',b'ATI'),(b'OK',b'AT+CPIN?'),(b'+CPIN: READY\r\nOK',b'AT+CSQ'),(b'+CSQ: 18,99\r\nOK',b'AT+CEREG?')]:
   incoming.extend(response+b'\r\n')
   while incoming:irq(44)
   for k in range(14):
    service_frame(k)
    for j in range(10):irq(15)
    cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=24000)
   assert at.endswith(command+b'\r'),at
  print('UART',board,'four replies drove five diagnostic queries')
 assert 80 in devices
 if board=='RX':
  if not bad:
   assert b'OFFLINE - STHITI AGYAAT' in screen
   print('RX MUTE long hold toggles Roman Hindi')
  assert 45 in devices and b'OFFLINE - STATE UNKNOWN' in screen
  if not bad:
   put(a+16,128);put(bp+16,3)
   for i in range(170):
    for j in range(100):irq(15)
    cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=18000)
   assert b'dim=12\xff\xff\xff' in screen
   put(bp+16,1)
   cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=18000)
   assert b'dim=95\xff\xff\xff' in screen
   print("PASS RX 15 s idle dim and switch wake, no control command")
   assert b"76%" in screen
   gauge[36]=7
   start=len(screen)
   for i in range(105):
    for j in range(100):irq(15)
    cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=18000)
   assert b"7%" in screen[start:] and b"dim=12" in screen[start:]
   gauge[0]=0
   start=len(screen)
   for i in range(60):
    for j in range(100):irq(15)
    cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=18000)
   assert b"BAT --" in screen[start:] or b"BATTERY --" in screen[start:]
   print("PASS RX critical gauge, held key dim and invalid ID fallback")
 else:
  assert word(energy+4)==int(not bad) and word(energy+8)==int(bad)
  assert word(energy+12)==(0 if bad else 1500000) and not word(energy+24)
  put(energy,0)
  cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=10000)
  assert not word(energy+12) and not word(energy+24)
  if not bad:
   for k in range(32):
    service_frame(k)
    for j in range(10):irq(15)
    cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=24000)
   put(energy+28,2)
   for _ in range(15):
    irq(15)
    cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=24000)
   for _ in range(9):irq(43)
   assert screen[-8:-2]==bytes([2,4,1,0,0,10]),screen
   meter.extend(bytes([2,4,20])+struct.pack('>10H',0x4d01,1,63,23,250,400,3600,1000,20,50))
   crc=65535
   for octet in meter:
    crc^=octet
    for _ in range(8):crc=(crc>>1)^(0xa001 if crc&1 else 0)
   meter.extend([crc&255,crc>>8])
   for _ in range(25):irq(43)
   for _ in range(5):irq(15)
   cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=16000)
   assert word(energy+32)==1 and word(energy+36)==0
   print('GATEWAY',board,'FC04 ten-register frame accepted')
  print('METER',board,'reply timeout' if bad else '1.5 kWh, no ratio without valid flow')
  assert {72,73}<=devices and (bad or word(tim)==1)
  if not bad:assert all(k in writes for k in [195,211,227,243])
 if board!='RX' and not bad:
  assert eeprom[:512]==bytes(512)
  valid_slots=[]
  for addr in range(512,2560,64):
   if eeprom[addr+23]==165:
    assert checksum(eeprom[addr:addr+23])==0 and eeprom[addr+20]==2
    record=struct.unpack_from('<5I',eeprom,addr)
    assert record[0]%32==(addr-512)//64
    valid_slots.append(record)
  assert len(valid_slots)>=2 and all(k[0]==i for i,k in enumerate(valid_slots))
  latest,sticky,secs,litres,cuts=max(valid_slots)
  assert latest>=1 and sticky&4096 and (secs,litres,cuts)==(12,7,1),(latest,sticky,secs,litres,cuts)
  print('EEPROM',board,'outage saved, previous totals preserved')
 if board!='RX':print('TRACE',board,seq,'decisions, outage and restore, variant mismatch, profile held')
 if board!='RX' and not bad:
  # Let existing work finish and pause the foreground for 180 ms.
  # Subsequent valid acquisitions must not restore watchdog kicks.
  initial=len(events)
  for k in range(32):
   service_frame(k)
   for _ in range(10):irq(15)
   cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=24000)
   if len(events)>initial:break
  assert len(events)>initial,'No edge before injection'
  for _ in range(4):cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=24000)
  pre_seq=word(trace+28)
  pre_samples=len(samples)
  n_before=len(events)
  for _ in range(180):irq(15)
  for k in range(65):
   service_frame(k)
   for _ in range(10):irq(15)
   cpu.emu_start(cpu.reg_read(UC_ARM_REG_PC)|1,0,count=24000)
  assert len(events)==n_before,(board,'watchdog resumed after missed decision',len(events)-n_before)
  assert word(trace+28)>pre_seq and len(samples)>pre_samples and not word(trace+8)&3
  print('PASS',board,'180 ms foreground pause latched watchdog hold across 650 ms of resumed work')
 stack=bytes(cpu.mem_read(vec[0]-2048,2048))
 used=len(stack.lstrip(b"\xcc"));assert 0<used<2048
 print('Stack watermark bytes in scripted run, excluding hardware exception stacking',used)
 print('PASS',board,'I2C NACK and ADC unavailable' if bad else 'scripted peripheral flags',len(samples),'ADC samples',len(events),'watchdog transitions',len(screen),'USART1 bytes')
if __name__=='__main__':
 for board in ('S1','T3','RX'):
  for bad in (False,True):run(board,bad)


