"""Native New Bark Professor introduction and cold-save witness; no savestates."""
import argparse,ctypes as C,struct,hashlib
from pathlib import Path
from PIL import Image
from xgba_tardis_party import digest
from xgba_tardis_shared_native import CORE
from xgba_tardis_shared_potion import checked_sections, EXPECTED_TABLE
HNS='d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c'
def run(rom,core,sav,out,mode):
    data=rom.read_bytes();flash=sav.read_bytes()
    expected=(HNS,)
    if digest(data) not in expected or digest(core.read_bytes())!=CORE or len(flash)!=131072 or (mode=='hns' and digest(flash)!='ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83'):raise ValueError('Wrong exact native profile')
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
        

    try:
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=len(flash):raise ValueError('Wrong native Flash geometry')
        C.memmove(addr,flash,n)
        if mode=='hns':
            drive('idle=1500 start=8 idle=90 a=8 idle=180');snap('initial')
            drive('up=12 idle=100');snap('house')
            drive('down=14 idle=180 idle=100 idle=180');snap('intro')
            for i in range(6):
                drive('a=1 idle=180');snap('intro-%d'%i)
            drive('start=1 idle=120');snap('save-menu')
            drive('down=1 idle=20 '*3+'a=1 idle=120 a=1 idle=120 a=1 idle=240 a=1 idle=240');snap('saved')
            native=C.string_at(addr,n);(out/'native-saved.sav').write_bytes(native)
            check_save(flash,native)
        elif mode=='cold':
            drive('idle=1500 start=8 idle=90 a=8 idle=180');snap('cold')
            drive('left=48 idle=30 up=16 idle=160');snap('house-again')
            drive('down=16 idle=180 idle=180');snap('second-exit')
            if C.string_at(addr,n)!=flash:raise ValueError('Cold witness modified Flash')
            if save_fields(flash)[1:]!=(1,2,(23,12,0,0),0):raise ValueError('Wrong accepted Professor checkpoint')
            print('PASS_NATIVE_PROFESSOR_COLD_FLASH_UNCHANGED',flush=True)
        else:
            drive('idle=1500 start=8 idle=90 a=8 idle=180');snap('cold')
            drive('a=1 idle=180');snap('phonebox')
            for i in range(3):
                drive('a=1 idle=180');snap('menu-%d'%i)
            if C.string_at(addr,n)!=flash:raise ValueError('Menu witness modified Flash')

    finally:g.retro_unload_game();g.retro_deinit()

def save_fields(raw):
    g,slots=checked_sections(raw,EXPECTED_TABLE);sb=b''.join(raw[slots[i]:slots[i]+EXPECTED_TABLE[i][1]] for i in range(1,5))
    val=lambda var:struct.unpack_from('<H',sb,0x1abc+2*(var-0x4000))[0]
    return g,val(0x40f7),val(0x4075),struct.unpack_from('<hhBB',sb,4),sb[0x238]
def check_save(before,after):
    a,b=save_fields(before),save_fields(after)
    if a[1:]!=(0,2,(20,12,0,0),0) or b!=(a[0]+1,1,2,(23,12,0,0),0):raise ValueError('Wrong native intro progression or unexpected story/party')
    print('PASS_NATIVE_PROFESSOR_INTRO one_time_var=1 current_story=2 player=23,12 generation='+str(b[0]),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('hns','cold','menu'));p.add_argument('rom',type=Path);p.add_argument('core',type=Path);p.add_argument('save',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.rom,a.core,a.save,a.output,a.mode)

