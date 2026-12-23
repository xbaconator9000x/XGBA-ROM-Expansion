"""Native reconciled party cold-Continue witness; exact local cartridge profiles."""
import argparse,ctypes as C,struct,hashlib
from pathlib import Path
from PIL import Image
from xgba_tardis_party import digest
from xgba_tardis_shared_native import CORE,HNS_ART,HNS_REVIEWED_ART
FR_RETURN='22cafed80823645aff907faa14ec98dfed4f0cdda3c387277286c89a5a8aab87'
FR_REVIEWED_RETURN=(FR_RETURN,'a4c63532c555e9d1549de948fd673860f6d5483af9500bfba1cee4633f3330c2')
ORACLES={'hns':{'party':'1e6b40b7fbdafc1e414e469e0824451ef9cb64cd04743c8b1609f41ab519ef87','medicine':'739b9f8fd2c67f096a0da3aad7928d460f8b4eede48a23189e5061e47964ce6e'},'fr':{'party':'dad317fe3a41bdc2bee940ddcbdbfb5585d76785fd7bd277aa815bdf5a247b85','medicine':'8ab94d6a93de8568ffc8e587602783a8d9d54c5a3cbd301838a6fc49f51d80b5'}}
def run(rom,core,sav,out,mode):
    data=rom.read_bytes();flash=sav.read_bytes()
    expected=HNS_REVIEWED_ART if mode=='hns' else FR_REVIEWED_RETURN
    if digest(data) not in expected or digest(core.read_bytes())!=CORE or len(flash)!=131072:raise ValueError('Wrong cold profile')
    out.mkdir(exist_ok=False)
    g=C.CDLL(str(core.resolve()));U,V,S=C.c_uint,C.c_void_p,C.c_size_t;keys=set();fmt=0;last=None
    @C.CFUNCTYPE(C.c_bool,U,V)
    def env(op,p):
        nonlocal fmt
        if op==10:fmt=C.cast(p,C.POINTER(C.c_int))[0];return fmt in (0,1,2)
        if op==3:C.cast(p,C.POINTER(C.c_bool))[0]=False;return True
        return False
    @C.CFUNCTYPE(None,V,U,U,S)
    def video(p,w,h,pitch):
        nonlocal last
        if p and (w,h)==(240,160):last=(C.string_at(p,pitch*h),pitch,fmt)
    @C.CFUNCTYPE(None)
    def poll():pass
    @C.CFUNCTYPE(C.c_int16,U,U,U,U)
    def key(port,device,index,button):return int(port==0 and device==1 and not index and button in keys)
    @C.CFUNCTYPE(None,C.c_int16,C.c_int16)
    def audio(l,r):pass
    @C.CFUNCTYPE(S,V,S)
    def batch(p,n):return n
    for n,cb in [('environment',env),('video_refresh',video),('input_poll',poll),('input_state',key),('audio_sample',audio),('audio_sample_batch',batch)]:getattr(g,'retro_set_'+n)(cb)
    g.retro_init();g.retro_load_game.restype=C.c_bool;g.retro_get_memory_size.restype=S;g.retro_get_memory_data.restype=V
    class Game(C.Structure):_fields_=[('path',C.c_char_p),('data',V),('size',S),('meta',V)]
    buf=C.create_string_buffer(data);game=Game(str(rom.resolve()).encode(),C.cast(buf,V),len(data),None)
    if not g.retro_load_game(C.byref(game)):raise ValueError('Native core refused cartridge')
    def drive(seq):
        ids=dict(start=3,a=8,b=0,up=4,down=5,left=6,right=7)
        for pair in seq.split():
            k,n=pair.split('=');keys.clear()
            if k!='idle':keys.add(ids[k])
            for _ in range(int(n)):g.retro_run()
        keys.clear()
    def snap(name):
        b,pitch,fmt=last;pixels=bytearray()
        for y in range(160):
            for x in range(240):
                if fmt==1:
                    z=struct.unpack_from('<I',b,y*pitch+x*4)[0];pixels.extend(((z>>16)&255,(z>>8)&255,z&255))
                else:
                    z=struct.unpack_from('<H',b,y*pitch+x*2)[0];shift,mask=(11,63) if fmt==2 else (10,31);pixels.extend((((z>>shift)&31)*255//31,((z>>5)&mask)*255//mask,(z&31)*255//31))
        Image.frombytes('RGB',(240,160),bytes(pixels)).save(out/(name+'.png'));sha=hashlib.sha256(pixels).hexdigest();print(name,sha,flush=True)
        if name in ORACLES[mode] and sha!=ORACLES[mode][name]:raise ValueError('Native cold party/Medicine LCD mismatch: '+name)

    try:
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=len(flash):raise ValueError('Wrong native Flash geometry')
        C.memmove(addr,flash,n)
        if mode=='hns':
            drive('idle=1500 start=8 idle=90 a=8 idle=180');snap('continue')
            drive('start=8 idle=50');snap('menu')
            drive('a=8 idle=100');snap('party')
            drive('b=1 idle=120 down=1 idle=15 a=8 idle=100 right=1 idle=50');snap('medicine')
        else:
            drive('idle=1000 start=1 idle=100 a=1 idle=150 start=8 idle=60 a=8 idle=80 idle=180');snap('continue')
            drive('a=1 idle=300 b=1 idle=400 start=8 idle=40');snap('menu')
            drive('a=1 idle=100');snap('party')
            drive('b=1 idle=120 down=1 idle=12 a=1 idle=100');snap('medicine')
        if C.string_at(addr,n)!=flash:raise ValueError('Cold witness modified Flash')
    finally:g.retro_unload_game();g.retro_deinit()

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('hns','fr'));p.add_argument('rom',type=Path);p.add_argument('core',type=Path);p.add_argument('save',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.rom,a.core,a.save,a.output,a.mode)
