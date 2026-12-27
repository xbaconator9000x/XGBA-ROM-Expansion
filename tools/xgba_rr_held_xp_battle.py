"""Private silent mGBA native battle/Save acceptance for exact RR held-XP hook."""
import ctypes as C
from pathlib import Path
from hashlib import sha256
import argparse,json,struct,zipfile
from xgba_rr_held_xp_live import *

KEYS={'s':3,'a':8,'b':0,'u':4,'d':5,'l':6,'r':7,'x':10,'y':11,'e':2}
class NativeSession:
    def __init__(self,core,rom,seed):
        self.C=C;self.lib=C.CDLL(str(Path(core).resolve()));lib=self.lib
        U,V,S=C.c_uint,C.c_void_p,C.c_size_t
        self.memory={};self.frame=None;self.fmt=0;self.key_id=0
        class Desc(C.Structure):
            _fields_=[('flags',C.c_uint64),('ptr',V),('offset',S),('start',S),('select',S),('disconnect',S),('length',S),('addrspace',C.c_char_p)]
        class Map(C.Structure):_fields_=[('descriptors',C.POINTER(Desc)),('count',U)]
        @C.CFUNCTYPE(C.c_bool,U,V)
        def env(op,p):
            if op==(36|0x10000):
                maps=C.cast(p,C.POINTER(Map)).contents
                for i in range(maps.count):
                    d=maps.descriptors[i]
                    if d.ptr:self.memory[d.start]=(d.ptr+d.offset,d.length)
                return True
            if op==10:self.fmt=C.cast(p,C.POINTER(C.c_int))[0];return self.fmt in (0,1,2)
            if op==3:C.cast(p,C.POINTER(C.c_bool))[0]=False;return True
            return False
        @C.CFUNCTYPE(None,V,U,U,S)
        def video(p,w,h,pitch):
            if p and (w,h)==(240,160):self.frame=(C.string_at(p,pitch*h),pitch)
        @C.CFUNCTYPE(None)
        def poll():pass
        @C.CFUNCTYPE(C.c_int16,U,U,U,U)
        def key(port,device,index,button):return int(port==0 and device==1 and not index and self.key_id==button+1)
        @C.CFUNCTYPE(None,C.c_int16,C.c_int16)
        def audio(*_):pass
        @C.CFUNCTYPE(S,V,S)
        def batch(_,n):return n
        self.callbacks=[env,video,poll,key,audio,batch]
        for n,cb in zip(('environment','video_refresh','input_poll','input_state','audio_sample','audio_sample_batch'),self.callbacks):
            getattr(lib,'retro_set_'+n)(cb)
        lib.retro_init();lib.retro_load_game.restype=C.c_bool
        lib.retro_get_memory_size.restype=S;lib.retro_get_memory_data.restype=V
        class Game(C.Structure):_fields_=[('path',C.c_char_p),('data',V),('size',S),('meta',V)]
        self.buf=C.create_string_buffer(rom)
        self.mounted=lib.retro_load_game(C.byref(Game(b'Private-RR-held-xp-battle.gba',C.cast(self.buf,V),len(rom),None)))
        require(self.mounted,'mGBA refused private candidate')
        ptr,n=lib.retro_get_memory_data(0),lib.retro_get_memory_size(0)
        require(ptr and n==len(seed)==131072,'private Flash geometry differs')
        C.memmove(ptr,seed,n)
    def close(self):
        if self.mounted:self.lib.retro_unload_game()
        self.lib.retro_deinit()
    def drive(self,spec):
        for tok in spec.split():
            k,n=tok[0],tok[1:]
            self.key_id=KEYS[k]+1 if k in KEYS else 0
            for _ in range(int(n or 1)):self.lib.retro_run()
        self.key_id=0
    def ram(self,addr,n):
        ptr,size=self.memory[addr&0xff000000]
        off=addr&0x00ffffff; require(0<=off<=size-n,'native RAM span')
        return C.string_at(ptr+off,n)
    def party(self):
        r=self.ram(PARTY,100)
        return {'pid':struct.unpack_from('<I',r,0)[0],'species':struct.unpack_from('<H',r,0x20)[0],
            'held':struct.unpack_from('<H',r,0x22)[0],'xp':struct.unpack_from('<I',r,0x24)[0],
            'moves':list(struct.unpack_from('<4H',r,0x2c)),'level':r[0x54],
            'hp':struct.unpack_from('<H',r,0x56)[0],'max_hp':struct.unpack_from('<H',r,0x58)[0]}
    def enemy(self):
        r=self.ram(PARTY-600,100)
        return {'pid':struct.unpack_from('<I',r,0)[0],'species':struct.unpack_from('<H',r,0x20)[0],
                'level':r[0x54]}
    def flash(self):
        ptr,n=self.lib.retro_get_memory_data(0),self.lib.retro_get_memory_size(0)
        require(ptr and n==131072,'native flash size');return C.string_at(ptr,n)
    def image(self):
        from PIL import Image
        raw,stride=self.frame
        if self.fmt==1:return Image.frombytes('RGB',(240,160),raw,'raw','BGRX',stride)
        rows=[]
        for y in range(160):
            for v in struct.unpack_from('<240H',raw,y*stride):
                if self.fmt==2:rows.append(((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31))
                else:rows.append((((v>>10)&31)*255//31,((v>>5)&31)*255//31,(v&31)*255//31))
        i=Image.new('RGB',(240,160));i.putdata(rows);return i
    def shot(self,path):
        self.image().save(path)
    def lcd_hash(self):return sha256(self.image().tobytes()).hexdigest()

BOOT='-900 s15 -60 a8 -140 a12 -75 a10 -155 a10 -395'
LAB_ROUTE='d10 -30 l30 -30 d70 -100 l16 -20 d90 -180'
BATTLE_START='a10 -300 a8 -160 a8 -160 -100'
BATTLE_FINISH='a8 -60 a8 -180 '+' '.join(['a8 -180']*30)
SUMMARY='s8 -70 a8 -100 a8 -60 a8 -100'
NORMAL_SAVE='b8 -100 b8 -100 b8 -100 d8 -15 d8 -15 d8 -15 a8 -100 a8 -100 a8 -1200'

def flash_card(raw):
    gen,sections=checked_sections(raw,RR_LAYOUT)
    at=sections[1]+0x38
    require(struct.unpack_from('<I',raw,sections[1]+0x34)[0]==1,'native save party count differs')
    r=raw[at:at+100]
    return gen,dict(pid=struct.unpack_from('<I',r,0)[0],species=struct.unpack_from('<H',r,0x20)[0],
         held=struct.unpack_from('<H',r,0x22)[0],xp=struct.unpack_from('<I',r,0x24)[0],
         moves=list(struct.unpack_from('<4H',r,0x2c)),level=r[0x54],
         hp=struct.unpack_from('<H',r,0x56)[0],max_hp=struct.unpack_from('<H',r,0x58)[0])

def case(core,candidate,rr,seed,held,private_dir=None):
    f=fixture(rr,seed,held)
    session=NativeSession(core,candidate,f)
    def shot(s,label):
        h=s.lcd_hash()
        if private_dir is not None:s.shot(Path(private_dir)/f'{held}-{label}.png')
        return h
    try:
        session.drive(BOOT);initial=session.party()
        require((initial['pid'],initial['species'],initial['held'],initial['xp'],initial['moves'][0])==(485410070,155,held,134,85),'native test starter did not hydrate')
        session.drive(LAB_ROUTE+' '+BATTLE_START);opponent=session.enemy()
        require((opponent['pid'],opponent['species'],opponent['level'])==(745341,7,5),'native rival opponent differs')
        encounter=shot(session,'encounter')
        session.drive(BATTLE_FINISH);after=session.party()
        require(after['pid']==initial['pid'] and after['species']==initial['species'] and after['held']==held,'native winner held identity or party differs')
        require(after['xp']=={0:195,197:286,375:256}[held],'native reward differs')
        field=shot(session,'field')
        session.drive(SUMMARY);summary=shot(session,'summary')
        require(session.party()==after,'native summary changed battle reward or held slot')
        session.drive(NORMAL_SAVE);saved=session.flash();g,card=flash_card(saved)
        require(g==2 and card==after,'normal Save did not preserve exact winner fields')
        _,old=checked_sections(f,RR_LAYOUT)
        require(all(saved[at:at+4096]==f[at:at+4096] for at in old.values()),'previous valid fixture Flash bank changed')
    finally:session.close()
    # Independent native core mount, Continue from ordinary save only (no savestate).
    fresh=NativeSession(core,candidate,saved)
    try:
        fresh.drive(BOOT);cold=fresh.party()
        require(cold==after and fresh.flash()==saved,'cold Continue did not preserve ordinary save state')
        fresh.drive(SUMMARY);cold_summary=shot(fresh,'cold-summary')
        require(fresh.party()==after and fresh.flash()==saved,'cold summary altered native data')
    finally:fresh.close()
    return {'held_native_id':held,'fixture_sha256':digest(f),'candidate_sha256':digest(candidate),
        'initial':initial,'opponent':opponent,'after':after,'native_xp_gain':after['xp']-initial['xp'],
        'native_normal_save_generation':g,'native_normal_save_sha256':digest(saved),
        'prior_flash_bank_unchanged':True,'independent_cold_continue':True,'cold_party':cold,
        'lcd_sha256':{'encounter':encounter,'field':field,'summary':summary,'cold_summary':cold_summary},
        'automatic_tardis_transfer':False}

def accept(core,rr,ghost,seed,private_dir=None):
    candidate,binding=materialize(rr,ghost)
    results=[case(core,candidate,rr,seed,held,private_dir) for held in (0,197,375)]
    require([r['native_xp_gain'] for r in results]==[61,152,122],'native held-XP comparative proof failed')
    require(len({r['candidate_sha256'] for r in results})==1,'comparison did not use one alias candidate')
    require(all(r['opponent']==results[0]['opponent'] for r in results),'comparison opponent differs')
    return {'schema':'xgba-rr-active-held-xp-battle-v1','binding':binding,'rows':results,
        'automatic_tardis_transfer':False,'private_fixture_held_and_thunderbolt_seeded':True,
        'active_rr_local_lucky_percent':250,'foreign_kinder_percent':200,'native_stock_150_percent_routine_active':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('core','rr','ghost','seed_zip'):p.add_argument(name,type=Path)
    p.add_argument('--private-dir',type=Path,help='Existing private directory for optional LCD captures; no automatic sharing')
    args=p.parse_args()
    if args.private_dir is not None:require(args.private_dir.is_dir(),'private screenshot directory must exist')
    with zipfile.ZipFile(args.seed_zip) as z:seed=z.read('repro.sav')
    print(json.dumps(accept(args.core,args.rr.read_bytes(),args.ghost.read_bytes(),seed,args.private_dir),indent=2))
if __name__=='__main__':main()
