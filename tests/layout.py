from pathlib import Path
import struct,hashlib
app=Path('firmware.bin').read_bytes()
pt=Path('partitions.bin').read_bytes()
assert app[0]==0xe9 and app[12:14]==b'\x09\x00' and b'v1.19.0c' in app
assert app[23]==1 and hashlib.sha256(app[:-32]).digest()==app[-32:]
for i in range(0,len(pt),32):
 magic,t,sub,start,size,label,flags=struct.unpack_from('<HBBII16sI',pt,i)
 if magic!=0x50aa: break
 print(label.strip(b'\0'),hex(start),hex(size))
 if t==0:
  assert len(app)<=size
  print('first app',hex(start),len(app))
  break
else: raise ValueError()
assert magic==0x50aa and t==0
