import hashlib, struct, zlib, subprocess, sys, re, tempfile
from pathlib import Path
from datetime import datetime
from importlib.metadata import version

def require(ok, reason):
    if not ok:
        raise SystemExit(reason)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def active(data):
    require(len(data)==8192, 'Dimensione otadata errata')
    seqs=[]
    for i in [0,4096]:
        rec=data[i:i+32]
        if rec==b'\xff'*32 or (i==4096 and seqs and rec==b'\0'*4+b'\xff'*28):
            continue
        seq,state,crc=struct.unpack('<I20xII',rec)
        require(0<seq<0xffffffff and state in (2,0xffffffff)
                and crc==zlib.crc32(rec[:4],0xffffffff),'Stato OTA ambiguo o non stabile')
        seqs.append(seq)
    return (max(seqs,default=1)-1)%2

def image(b):
    require(len(b)>32 and b[0]==233 and b[12:14]==b'\x09\0' and b[23]==1,'Immagine ESP32-S3 non riconosciuta')
    end=24
    for _ in range(b[1]):
        end+=8+struct.unpack_from('<I',b,end+4)[0]
    end=(end+16)&~15
    require(end+32<=len(b) and hashlib.sha256(b[:end]).digest()==b[end:end+32],'SHA interno immagine non valido')
    return end+32

def main():
    from serial.tools.list_ports import comports
    require(version('esptool').startswith('5.'),'Serve esptool 5.x')
    ports={p.device.upper():p.description for p in comports()}
    for name,desc in ports.items():
        print(name,desc)
    port=input('Porta della sola Heltec V3 (es. COM5): ').strip().upper()
    require(port in ports and re.fullmatch('COM[0-9]+',port),'Porta non valida')
    def tool(*args):
        subprocess.run([sys.executable,'-m','esptool','--chip','esp32s3','--port',port,
                        '--baud','460800',*args],check=True)
    def read(offset,n):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'read.bin'
            tool('read-flash',hex(offset),hex(n),str(f))
            b=f.read_bytes()
            require(len(b)==n,'Lettura incompleta')
            return b
    fw=Path('firmware.bin')
    table=Path('partitions.bin')
    hashes={line.split()[1]:line.split()[0] for line in Path('SHA256SUMS').read_text().splitlines()}
    for f in (fw,table):
        require(sha(f.read_bytes())==hashes[f.name],'SHA256 errato '+f.name)
    require(image(fw.read_bytes())==fw.stat().st_size and b'v1.19.0c' in fw.read_bytes(),'Firmware inatteso')
    choice=input('INVIO per sola verifica, I per installare, R per ripristinare: ').strip().upper()
    require(choice in ('','I','R'),'Scelta non valida')
    tool('flash-id')
    pt=read(0x8000,3072)
    require(pt==table.read_bytes(),'Layout diverso dal V3 di riferimento. Nessuna scrittura.')
    slots={}
    for i in range(0,len(pt),32):
        magic,t,s,start,size=struct.unpack_from('<HBBII',pt,i)
        if magic!=0x50aa: break
        if t==0: slots[s-16]=(start,size)
        if t==1 and s==0: ota=(start,size)
    require(set(slots)=={0,1},'Partizioni inattese')
    slot=active(read(*ota))
    start,size=slots[slot]
    print('V3 ESP32-S3, app',slot,hex(start),'capacita',size)
    if not choice: return
    backups=Path('backup')
    backups.mkdir(exist_ok=True)
    if choice=='R':
        options=sorted(backups.glob('app%d-*.bin'%slot))
        require(options,'Nessun backup trovato per questa partizione')
        for i,p in enumerate(options): print(i,p)
        pos=int(input('Indice backup della stessa scheda: '))
        require(0<=pos<len(options),'Indice errato')
        fw=options[pos]
        require(sha(fw.read_bytes())==fw.with_suffix('.sha256').read_text(),'Backup corrotto')
        image(fw.read_bytes())
    else:
        old=read(start,size)
        image(old)
        path=backups/('app%d-%s.bin'%(slot,datetime.now().strftime('%Y%m%d-%H%M%S-%f')))
        with path.open('xb') as f: f.write(old)
        path.with_suffix('.sha256').write_text(sha(old))
        require(sha(path.read_bytes())==sha(old),'Backup non verificato')
        print('Backup locale',path)
    require(fw.stat().st_size<=size,'Immagine troppo grande')
    print(fw,sha(fw.read_bytes()),port,hex(start))
    require(input('Conferma scrivendo HELTEC V3: ')=='HELTEC V3','Annullato')
    tool('write-flash',hex(start),str(fw))
    tool('verify-flash',hex(start),str(fw))
    print('Scrittura verificata. Controlla ora la versione nella app.')
if __name__=='__main__':
    main()
