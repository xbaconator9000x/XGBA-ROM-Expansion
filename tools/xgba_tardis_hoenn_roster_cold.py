"""Actual native mGBA six-party and PC storage witness; no savestates."""
import argparse,ctypes as C,struct,hashlib
from pathlib import Path
from PIL import Image
from xgba_tardis_party import digest
from xgba_tardis_shared_native import CORE
from xgba_tardis_hoenn_party import EE_ROM
HNS='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
ORACLES={'party-hns':{'party':'5be0f0f199ddfeab9673bb61100b6a97f2c90d955fba3d627f1f4ebd974b397c'},'party-ee':{'party':'d516d6e70e66da07700268c12f709466753355a7ce2db5473d7d7ad650d85a60'},'hns-pc-move':{'box1':'0545b19d77cd0d635e3ee0e9e8ed7d6c6cc0f2c5c96e0e3f6c33967607ad1a4f','placed':'e0539303f5d66a806b308e704a80e2abd36113c79d2738c7f91a0531d8629b0a'},'hns-pc-cold':{'moved-slot':'1cea8d3ae8ceb949bcce986bfec2f3d3df4194d740f293f6af3af98e1b156282','box14':'1e21e2117667d5e888f00a49658e8440f54cfdd3fddd3e8fabae093107a3c863'},'ee-pc-cold':{'moved-slot':'798fe45cb4d5d44ec9821e4cde2e14027b84b96c434396f56aa27a1e1f9ac892','box14':'1e21e2117667d5e888f00a49658e8440f54cfdd3fddd3e8fabae093107a3c863','box2':'6a96387d085e96808406f492bcf6add52971e3892a60213e9fad80a8ce8e0993'}}
ORACLES.update({'mixed-hns':{'party':'42c30bf3a0d213e5a371bc15d2f893818a444b555493035d52d3329c9738d486','second-summary':'618f4b2c4425cb6a71ba30cf09bfbf17bcc46b70c2b7bfcc1b0c09c462e9c75d','second-moves':'ba29224e7bef3aec484490246d1e40a0bc861f9d6b5e9989ce9ca6b7ae1d9ec2','third-moves':'6193016df5282b48123cc967c49470a87463dfd3562a88481a7cdbec8868e958'},'mixed-ee':{'party':'24493b4b6ac943039e753ccc58696b777b564bb91f3fa420fae84cbb3c19c7b3','second-summary':'a14b5bf9b1dbfc38a0017895c7dc60084619dff0d1d43dcc40102fd21014308a','second-moves':'b75bff514b3076ffd4b9e16ab0f9ad162acc9153d4bc9d70ced7f98944dcd747','third-moves':'3b766f3fe7777e1a175751117eb2c710897c64ba202da8b250355828d7953338'}})
def run(rom,core,sav,out,scenario):
    mode="hns" if "hns" in scenario else "ee"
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
        if name in ORACLES[scenario] and sha!=ORACLES[scenario][name]:raise ValueError('Native party/PC LCD mismatch: '+name)

    try:
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=len(flash):raise ValueError('Wrong native Flash geometry')
        C.memmove(addr,flash,n)
        if scenario in ('party-hns','mixed-hns'):
            drive('idle=1500 start=8 idle=90 a=8 idle=180 start=8 idle=90 a=8 idle=110');snap('party')
        elif scenario in ('party-ee','mixed-ee'):
            drive('idle=1000 start=1 idle=100 a=1 idle=150 a=1 idle=150 a=1 idle=300 idle=300 start=1 idle=100 a=1 idle=180');snap('party')
        elif scenario.startswith('hns-pc-'):
            drive('idle=1500 start=8 idle=90 a=8 idle=180')
            if scenario=='hns-pc-move':drive('right=64 idle=30 up=40 idle=20')
            else:drive('up=1 idle=20')
            drive('a=1 idle=100 a=1 idle=100 a=1 idle=100 a=1 idle=180 a=1 idle=120 a=1 idle=180');snap('box1')
            if scenario=='hns-pc-move':
                drive('a=1 idle=40 a=1 idle=60 right=1 idle=20 a=1 idle=60 a=1 idle=60');snap('placed')
                drive('b=1 idle=80 a=1 idle=120 b=1 idle=100 b=1 idle=100 b=1 idle=100 start=1 idle=100 down=1 idle=20 down=1 idle=20 down=1 idle=20 a=1 idle=120 start=1 idle=100')
                drive('down=1 idle=20 down=1 idle=20 down=1 idle=20 down=1 idle=20 down=1 idle=20 a=1 idle=120 a=1 idle=120 a=1 idle=240 a=1 idle=240');snap('saved')
                (out/'native-saved.sav').write_bytes(C.string_at(addr,n))
            else:
                drive('right=1 idle=20');snap('moved-slot');drive('up=1 idle=20 left=1 idle=120');snap('box14')
        elif scenario=='ee-pc-cold':
            drive('idle=1000 start=1 idle=100 a=1 idle=150 a=1 idle=150 a=1 idle=300 idle=300 left=32 idle=20 up=32 idle=20 a=1 idle=100')
            drive('a=1 idle=100 a=1 idle=100 a=1 idle=100 a=1 idle=100 a=1 idle=120 a=1 idle=120 a=1 idle=120 a=1 idle=200');snap('box1')
            drive('right=1 idle=30');snap('moved-slot');drive('up=1 idle=20 left=1 idle=120');snap('box14')
            drive('right=1 idle=120 right=1 idle=120');snap('box2')
        else:raise ValueError('Unknown native witness scenario')
        if scenario in ('mixed-hns','mixed-ee'):
            drive('down=1 idle=30 a=1 idle=120 a=1 idle=180');snap('second-summary')
            drive('right=1 idle=120 right=1 idle=120');snap('second-moves')
            drive('down=1 idle=120');snap('third-moves')
        if scenario!='hns-pc-move' and C.string_at(addr,n)!=flash:raise ValueError('Cold witness modified Flash')
    finally:g.retro_unload_game();g.retro_deinit()

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=tuple(ORACLES));p.add_argument('rom',type=Path);p.add_argument('core',type=Path);p.add_argument('save',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.rom,a.core,a.save,a.output,a.mode)

