"""Native FireRed party witness for one projected common Pokémon, no guest mount."""
import argparse,ctypes as C,struct,hashlib,json,subprocess,sys
from pathlib import Path
from PIL import Image
from xgba_tardis_party import FR_SHA,digest,fr_party,decode,restore_hns,common_equal,stage
from xgba_tardis_shared_potion import durable_write,flush_directory
from xgba_tardis_shared_native import CORE
ORACLES={
 'party':'1d7b289549eb5f3103c389cc8f4a85a9fd66506abbee4e5b202a062efb004d93',
 'summary':'9ad283cacd89aec97b924df24aa5627ff1573d0ae2818c00f37488123fa78e98',
 'stats':'9dcbfbacf048fe9a15df712dd14a98180a9190fba33a083967eef5804f43fa0f',
 'moves':'091bb6ef807786c1e0d9879035dc823b6f55b97bd29106f261e7301a01b8dc73',
}


def run(rom,core,sav,out,action):
    data=rom.read_bytes();flash=sav.read_bytes()
    if digest(data)!=FR_SHA or digest(core.read_bytes())!=CORE:raise ValueError('Wrong native profile')
    gen,_,rec=fr_party(flash);mon=decode(rec,False)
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
        if name in ORACLES and sha!=ORACLES[name]:raise ValueError('Native party LCD oracle mismatch: '+name)
    try:
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=len(flash):raise ValueError('Wrong native Flash geometry')
        C.memmove(addr,flash,n)
        drive('idle=1000 start=1 idle=100 a=1 idle=150 start=8 idle=60 a=8 idle=80 idle=180');snap('continue')
        drive('a=1 idle=300 b=1 idle=400 start=8 idle=40');snap('menu')
        drive('a=1 idle=100');snap('party')
        drive('a=1 idle=60');snap('party-action')
        drive('a=1 idle=120');snap('summary')
        drive('right=1 idle=90');snap('stats')
        drive('right=1 idle=90');snap('moves')
        if action=='save':
            drive('b=1 idle=100 b=1 idle=100 b=1 idle=100');snap('after-summary')
            # Calibrate the native Save route from the actual menu before using.
            snap('save-menu')
            drive('down=1 idle=12 down=1 idle=12 down=1 idle=12 a=1 idle=90');snap('save-prompt')
            drive('a=1 idle=100 a=1 idle=100 a=1 idle=100 a=1 idle=100 a=1 idle=1600');snap('saved');actual=C.string_at(addr,n)
            ng,_,nr=fr_party(actual)
            if ng!=gen+1 or not common_equal(mon,decode(nr,False)):raise ValueError('Native save did not preserve party data')
            durable_write(out/'native-resaved.private.sav',actual)
        elif C.string_at(addr,n)!=flash:raise ValueError('Read-only cold witness modified Flash')
    finally:g.retro_unload_game();g.retro_deinit()

def acceptance(hns,fr,core,hs,fs,out):
    source,destination=hs.read_bytes(),fs.read_bytes()
    staged,escrow=stage(hns,fr,source,destination)
    out.mkdir(exist_ok=False);f=out/'projected.private.sav';durable_write(f,staged)
    # Each call uses a fresh process; no savestate is shared.
    for mode,save,target in [('save',f,out/'fire-red-save'),('view',out/'fire-red-save/native-resaved.private.sav',out/'fire-red-continue')]:
        cmd=[sys.executable,__file__,str(fr),str(core),str(save),str(target)]+(['--save'] if mode=='save' else [])
        subprocess.run(cmd,check=True,timeout=180)
    actual=(out/'fire-red-save/native-resaved.private.sav').read_bytes();gen,_,rec=fr_party(actual)
    if restore_hns(escrow,rec)!=escrow or gen!=fr_party(staged)[0]+1:raise ValueError('Cold party return fields did not reconcile')
    if source!=hs.read_bytes() or destination!=fs.read_bytes():raise ValueError('Original input changed')
    durable_write(out/'accepted.json',(json.dumps({'scope':'one reviewed native Cyndaquil record, not guest party transport','native_firered_save':True,'cold_native_continue':True,'source_record_bit_exact':True,'native_save_sha256':digest(actual),'source_fixture':digest(source),'destination_fixture':digest(destination),'guest_mount':False},sort_keys=True)+'\n').encode());flush_directory(out)
    print('PASS_NATIVE_CYNDAQUIL_PROJECTION party=1 identity=1 moves=1 iv_ev=1 save=1 cold=1 reverse_record=1 guest_mount=0',flush=True)

if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--acceptance':
  p=argparse.ArgumentParser(description=__doc__);[p.add_argument(n,type=Path) for n in ('hns','fr','core','hns_save','fr_save','output')];a=p.parse_args(sys.argv[2:]);acceptance(a.hns,a.fr,a.core,a.hns_save,a.fr_save,a.output);sys.exit(0)
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('rom',type=Path);p.add_argument('core',type=Path);p.add_argument('save',type=Path);p.add_argument('output',type=Path);p.add_argument('--save',dest='do_save',action='store_true');a=p.parse_args();run(a.rom,a.core,a.save,a.output,'save' if a.do_save else 'view')
