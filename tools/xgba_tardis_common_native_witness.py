"""Native bag-only R23 witness, separate cold cartridges, no public payload.

Use the exact authorised H&S Route29 test checkpoint and exact reviewed EE
debug ROM. The H&S quantities are diagnostic seeded; the actual Use/Toss,
Save and cold Continue run through native menus. EE's original six debug
party records stay local: this is NOT a resident TARDIS or party-transfer
test. All files created stay inside a fresh caller-supplied private folder.
"""
import argparse, ctypes as C, json, struct, subprocess, sys
from pathlib import Path
from PIL import Image
from xgba_tardis_shared_transition import (
    native, read_roster, partition, depart, rewrite_bag, load_profiles,
    RegionalLedger, EE_PARTY, EE_PARTY_COUNT, digest,
)

HNS_ROM='cdfb9e1f83f72c05cb47af40fdf5635567b1973bcb759e070ad0971f67a49191'
EE_ROM='3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd'
FR_ROM='3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac'
CORE='1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f'
HNS_BASE='bfe458abb9ea12a05bd264e3af4a94de8b1ff322458ac928a50c55a71ea813e1'
HNS_START='idle=180 start=1 idle=60 a=1 idle=120 a=1 idle=180 start=1 idle=30 down=1 idle=10 a=1 idle=80'
EE_START='idle=120 start=1 idle=100 a=1 idle=200 start=1 idle=100 a=1 idle=180 start=1 idle=30 down=1 idle=20 a=1 idle=80'
SCRIPTS={
 'hns-use':[(HNS_START,'hns-initial-bag'),
    ('a=1 idle=20 a=1 idle=70 a=1 idle=40','hns-repel-after'),
    ('right=1 idle=25 right=1 idle=25 right=1 idle=25 right=1 idle=30','hns-berries-before'),
    ('a=1 idle=20 down=1 idle=10 right=1 idle=10 a=1 idle=20 a=1 idle=30 a=1 idle=40 a=1 idle=30','hns-berries-after'),
    ('b=1 idle=60 down=1 idle=10 down=1 idle=10 down=1 idle=10 a=1 idle=100 b=1 idle=70 down=1 idle=20 a=1 idle=120 a=1 idle=1200','hns-saved')],
 'ee-new':[('idle=300 start=1 idle=60 down=1 idle=20 down=1 idle=20 down=1 idle=20 a=1 idle=100 idle=120 a=1 idle=1200 a=1 idle=1500','ee-native-debug-saved')],
 'ee-use':[(EE_START,'ee-projected-bag'),
    ('down=1 idle=20 a=1 idle=20 a=1 idle=100 a=1 idle=50 idle=250 a=1 idle=100','ee-repel-consumed'),
    ('b=1 idle=100 down=1 idle=25 down=1 idle=25 a=1 idle=350 a=1 idle=1500 a=1 idle=1800','ee-saved')],
 'hns-cold':[(HNS_START,'hns-cold-bag')],
 'ee-cold':[(EE_START,'ee-cold-bag')],
 'hns-return':[(HNS_START,'hns-return-bag')],
}

def check(ok,msg):
    if not ok:raise ValueError(msg)

def worker(mode,rom,core,save,out):
    check(digest(rom.read_bytes())==(HNS_ROM if mode.startswith('hns') else FR_ROM if mode.startswith('fr') else EE_ROM) and digest(core.read_bytes())==CORE,'Wrong reviewed ROM/core')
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
    def key(port,device,index,button):return int(port==0 and button in keys)
    @C.CFUNCTYPE(None,C.c_int16,C.c_int16)
    def audio(l,r):pass
    @C.CFUNCTYPE(S,V,S)
    def batch(p,n):return n
    for n,cb in [('environment',env),('video_refresh',video),('input_poll',poll),('input_state',key),('audio_sample',audio),('audio_sample_batch',batch)]:getattr(g,'retro_set_'+n)(cb)
    g.retro_init();g.retro_load_game.restype=C.c_bool;g.retro_get_memory_size.restype=S;g.retro_get_memory_data.restype=V
    class Game(C.Structure):_fields_=[('path',C.c_char_p),('data',V),('size',S),('meta',V)]
    data=rom.read_bytes();buf=C.create_string_buffer(data);game=Game(str(rom.resolve()).encode(),C.cast(buf,V),len(data),None)
    check(g.retro_load_game(C.byref(game)),'Native core refused ROM')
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
                    z=struct.unpack_from('<H',b,y*pitch+x*2)[0];shift,mask=(11,63) if fmt==2 else (10,31)
                    pixels.extend((((z>>shift)&31)*255//31,((z>>5)&mask)*255//mask,(z&31)*255//31))
        Image.frombytes('RGB',(240,160),bytes(pixels)).save(out/(name+'.png'))
    try:
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        check(addr and n==131072,'Wrong native Flash geometry')
        if mode not in ('ee-new','fr-new'):
            raw=save.read_bytes();check(len(raw)==n,'Wrong private save size');C.memmove(addr,raw,n)
        drive('idle=1000')
        for seq,name in SCRIPTS[mode]:drive(seq);snap(name)
        (out/(mode+'.sav')).write_bytes(C.string_at(addr,n))
    finally:g.retro_unload_game();g.retro_deinit()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('hns_rom','ee_rom','core','hns_fixture','output'):p.add_argument(name,type=Path)
    p.add_argument('--worker',choices=SCRIPTS);p.add_argument('--input',type=Path)
    a=p.parse_args()
    if a.worker:
        worker(a.worker,a.hns_rom if a.worker.startswith('hns') else a.ee_rom,a.core,a.input,a.output);return
    pins=(HNS_ROM,EE_ROM,CORE,HNS_BASE);inputs=(a.hns_rom,a.ee_rom,a.core,a.hns_fixture)
    check(tuple(digest(x.read_bytes()) for x in inputs)==pins,'Wrong authorised input pin')
    a.output.mkdir(exist_ok=False,parents=True);r=a.output
    def run(mode,source=None):
        args=[sys.executable,__file__,*map(str,inputs),str(r),'--worker',mode]
        if source:args+=['--input',str(source)]
        subprocess.run(args,check=True);return (r/(mode+'.sav')).read_bytes()
    profiles=load_profiles();hns=profiles['johto'];ee=profiles['hoenn'];h=a.hns_fixture.read_bytes()
    shared,local=partition(hns,native(h,'hns')[2]);check(shared==(('item:POTION','single-use',1),),'Wrong native H&S fixture')
    seeded=RegionalLedger(tuple(sorted((*shared,('item:REPEL','single-use',2),('item:LEAF_STONE','single-use',1),('item:ORAN_BERRY','single-use',2)))),(('johto',local),),'johto',1)
    h0=rewrite_bag(h,'hns',seeded,profiles);(r/'hns-seeded.sav').write_bytes(h0)
    h1=run('hns-use',r/'hns-seeded.sav')
    check(native(h1,'hns')[0]==6 and set(native(h1,'hns')[2])=={('items',28,1),('berries',520,1),('ordinary',114,1),('ordinary',214,1)},'H&S actual use/toss/save failed')
    check(read_roster(h0,'hns')==read_roster(h1,'hns'),'H&S party changed')
    check(run('hns-cold',r/'hns-use.sav')==h1,'H&S cold changed Flash')
    e0=run('ee-new')
    eg,es,ev=native(e0,'ee')
    check(eg==1 and e0[es[1]+EE_PARTY_COUNT]==6 and not ev,'Expected original EE debug party and empty bag')
    def ee_party(raw):
        _,s,_=native(raw,'ee');b=s[1];return raw[b+EE_PARTY_COUNT:b+EE_PARTY+600]
    hs,hl=partition(hns,native(h1,'hns')[2]);_,el=partition(ee,ev)
    ledger=RegionalLedger(hs,(('hoenn',el),('johto',hl)),'johto',1)
    ledger=depart(ledger,hns,native(h1,'hns')[2],1,ee)
    e1=rewrite_bag(e0,'ee',ledger,profiles);check(ee_party(e0)==ee_party(e1),'EE projection changed original party')
    (r/'ee-projected.sav').write_bytes(e1)
    e2=run('ee-use',r/'ee-projected.sav')
    check(native(e2,'ee')[0]==2 and set(native(e2,'ee')[2])=={('items',28,1),('items',214,1),('berries',520,1)},'EE actual repel use/save failed')
    check(ee_party(e1)==ee_party(e2),'EE native party changed')
    check(run('ee-cold',r/'ee-use.sav')==e2,'EE cold changed Flash')
    ledger=depart(ledger,ee,native(e2,'ee')[2],2,hns)
    h2=rewrite_bag(h1,'hns',ledger,profiles)
    check(set(native(h2,'hns')[2])=={('items',28,1),('berries',520,1),('ordinary',214,1)} and read_roster(h1,'hns')==read_roster(h2,'hns'),'Return projection wrong')
    (r/'hns-projected-return.sav').write_bytes(h2)
    check(run('hns-return',r/'hns-projected-return.sav')==h2,'Return cold changed Flash')
    check(tuple(digest(x.read_bytes()) for x in inputs)==pins,'Original changed')
    receipt=dict(scope='Diagnostic seeded bag-only native use/save/cold; not resident TARDIS or shared-party proof',inputs=list(pins),
        flash={k:digest(v) for k,v in [('hns_seeded',h0),('hns_saved',h1),('ee_debug',e0),('ee_projected',e1),('ee_saved',e2),('hns_return',h2)]},
        ledger=ledger.shared,hns_party_preserved=True,ee_debug_party_preserved=True,cold_flash_exact=True)
    print(json.dumps(receipt,indent=2))
    print('PASS_NATIVE_COMMON_ITEM_BAG_ONLY_ROUNDTRIP repels_used=2 oran_tossed=1 leaf_stone_retained=1 cold=3')
if __name__=='__main__':main()
