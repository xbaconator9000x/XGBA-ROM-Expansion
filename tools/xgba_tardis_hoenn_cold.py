"""Native Hoenn common-party/TM cold witness; no savestates."""
import argparse,ctypes as C,struct,hashlib
from pathlib import Path
from PIL import Image
from xgba_tardis_party import digest
from xgba_tardis_shared_native import CORE
from xgba_tardis_hoenn_party import EE_ROM
HNS='b81f9eeb990bf6152d80807012c1fd73b68dba687485969712147005befba4cc'
ORACLES={'hns': {'flamethrower': '3b86f3d0e0cb9eb62d72bc72f32b05bed02b5f1de8cf08578e538dbc8b919fc4', 'machines': 'c2012893ab6bf2f650b5f199ad6ed270e5e61b7569328a04a53332e1bce83db1', 'medicine': '739b9f8fd2c67f096a0da3aad7928d460f8b4eede48a23189e5061e47964ce6e'}, 'ee': {'flamethrower': '7f24b80b769967a05e7555db0c8c2eee85ce870b9b3b68db83fa734fb3302d76', 'machines': 'bb18f392aff43ffba7481c6f40162f0d178b78f96bd6a7a20b1665df717ca197', 'medicine': '9e29798298b26f68dccf6166f8227ce66384ae741b009692f8a03ba259f6fe59'}}
def run(rom,core,sav,out,mode):
    data=rom.read_bytes();flash=sav.read_bytes()
    expected=(HNS,) if mode=='hns' else (EE_ROM,)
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
        if name in ORACLES[mode] and sha!=ORACLES[mode][name]:raise ValueError('Native cold move/bag LCD mismatch: '+name)

    try:
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=len(flash):raise ValueError('Wrong native Flash geometry')
        C.memmove(addr,flash,n)
        if mode=='hns':
            drive('idle=1500 start=8 idle=90 a=8 idle=180 start=8 idle=90 a=8 idle=110');snap('party')
            drive('a=1 idle=110 a=1 idle=150 right=1 idle=100 right=1 idle=100');snap('flamethrower')
            drive('b=1 idle=120 b=1 idle=120 b=1 idle=120 down=1 idle=20 a=1 idle=180 right=1 idle=100');snap('medicine')
            drive('right=1 idle=100 right=1 idle=100');snap('machines')
        else:
            drive('idle=1000 start=1 idle=100 a=1 idle=150 a=1 idle=150 a=1 idle=300 idle=300 start=1 idle=100 a=1 idle=180');snap('party')
            drive('a=1 idle=120 a=1 idle=180 right=1 idle=120 right=1 idle=120');snap('flamethrower')
            drive('b=1 idle=120 b=1 idle=120 b=1 idle=120 down=1 idle=20 a=1 idle=180');snap('medicine')
            drive('right=1 idle=100 right=1 idle=100');snap('machines')
        if C.string_at(addr,n)!=flash:raise ValueError('Cold witness modified Flash')
    finally:g.retro_unload_game();g.retro_deinit()

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('hns','ee'));p.add_argument('rom',type=Path);p.add_argument('core',type=Path);p.add_argument('save',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.rom,a.core,a.save,a.output,a.mode)
