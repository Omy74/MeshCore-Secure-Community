"""Simulate the device, including Arduino boot_app0's unused second record."""
import sys, os, struct, tempfile, shutil, zlib
from pathlib import Path
from unittest.mock import patch, MagicMock
from types import SimpleNamespace
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
import flash

def record(n):
    raw=struct.pack('<I',n)
    return raw+b'\xff'*24+struct.pack('<I',zlib.crc32(raw,0xffffffff))+b'\xff'*4064

empty=b'\xff'*4096
assert flash.active(empty*2)==0
for bad in (b'',bytes(8192),record(1)[:-4065]+b'\x11'+empty[:4064]+empty,empty+b'\x00'*4+empty[4:]):
    try: flash.active(bad)
    except SystemExit: pass
    else: raise AssertionError('Invalid OTA accepted')
for slot,ota in enumerate((record(1)+b'\0'*4+empty[4:],record(1)+record(2))):
    assert flash.active(ota)==slot
    with tempfile.TemporaryDirectory() as tmp:
        prev=Path.cwd()
        os.chdir(tmp)
        for f in ('SHA256SUMS','firmware.bin','partitions.bin'):
            shutil.copy(root/f,'.')
        addr=(65536,3407872)[slot]
        app=Path('firmware.bin').read_bytes()
        original=app.ljust(3342336,b'\xff')
        blocks={0x8000:Path('partitions.bin').read_bytes(),0xe000:ota,addr:original}
        writes=[]
        def execute(cmd,check):
            op=cmd[9]
            if op=='flash-id':return
            pos=int(cmd[10],16)
            if op=='read-flash':
                assert len(blocks[pos])==int(cmd[11],16)
                Path(cmd[12]).write_bytes(blocks[pos])
            elif op=='write-flash':
                assert pos==addr
                writes.append(Path(cmd[11]).read_bytes())
            elif op=='verify-flash':
                assert pos==addr and writes[-1]==Path(cmd[11]).read_bytes()
            else: raise AssertionError(cmd)
        ports=MagicMock()
        ports.comports.return_value=[SimpleNamespace(device='COM5',description='simulated V3')]
        with patch.dict(sys.modules,{'serial':MagicMock(),'serial.tools':MagicMock(),'serial.tools.list_ports':ports}),patch.object(flash,'version',return_value='5.6.0'),patch('subprocess.run',side_effect=execute):
            for answers in (['COM5',''],['COM5','I','HELTEC V3'],['COM5','R','0','HELTEC V3']):
                with patch('builtins.input',side_effect=answers): flash.main()
            assert writes==[app,original]
            blocks[0x8000]=bytes(3072)
            with patch('builtins.input',side_effect=['COM5','I']):
                try: flash.main()
                except SystemExit: pass
                else: raise AssertionError('Unexpected layout accepted')
            assert len(writes)==2
        os.chdir(prev)
print('PASS installer simulation')
