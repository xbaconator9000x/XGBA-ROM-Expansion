"""Actual native witness for restricted fictional trainer + Potion migration.
Runs original H&S Medicine, FireRed Continue/Bag/Toss/Save, a fresh FireRed
Continue, then H&S Continue on reconciled Flash. Publishes both staged copies
via an atomic pointer only after every witness. No user save is overwritten.
Separate from the guest-driven mount test; no automatic shared party yet.
"""
import argparse,ctypes as C,hashlib,json,os,struct,subprocess,sys
from pathlib import Path
from xgba_tardis_shared_potion import (stage_forward,stage_return,hns_read,fr_read,
    digest,HNS_FIXTURE,FR_FIXTURE,FR_SHA,durable_write,flush_directory)
HNS_ART='2943c31b8ae129bf757a1ceb416bc8f661ed0740bcee0327f8c7afa0c7210fd5'
HNS_REVIEWED_ART=(HNS_ART,'8ab9caf771a6d44972b182726c15cbc83e89b6d41847789e2daf4b390cd88b11','b81f9eeb990bf6152d80807012c1fd73b68dba687485969712147005befba4cc')
CORE='1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f'
HNS_FULL='947bbe2cded8cbc87e1a6273cbc65c379a1a7e9df96e183b8371fb912b5c2255'
HNS_EMPTY='cb6d7a0deff4a84dc4fd1e9ae9b2276ba893f1aa9e6628ec2b80e4203d4512f9'
FR_NAME='82e3722039e03f48ea1de8917a5cf7037e5fec65425d347f55851fbcdae241e6'
FR_FULL='00e7a81031d520504e5749f09c286ebc6716f9fd0d6850fdfc1737e7e98a2b2f'
FR_EMPTY='d45a5dde895fc2be71c6a7db8678d276a1176c572b4f80cf7c6c26d4d36bf37b'

def worker(mode,rom,core,save,out=None):
    hns=mode.startswith('hns')
    if digest(rom.read_bytes())!=(HNS_ART if hns else FR_SHA) or digest(core.read_bytes())!=CORE:raise ValueError('Unreviewed native source/core')
    flash=save.read_bytes()
    if len(flash)!=131072:raise ValueError('Expected 128 KiB Flash')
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
    buf=C.create_string_buffer(rom.read_bytes());game=Game(str(rom.resolve()).encode(),C.cast(buf,V),rom.stat().st_size,None)
    if not g.retro_load_game(C.byref(game)):raise ValueError('Native core refused cartridge')
    def act(seq):
        ids=dict(start=3,a=8,b=0,down=5,right=7)
        for pair in seq.split():
            k,n=pair.split('=');keys.clear()
            if k!='idle':keys.add(ids[k])
            for _ in range(int(n)):g.retro_run()
        keys.clear()
    def oracle(rect,expected):
        b,pitch,fmt=last;result=bytearray()
        for y in range(rect[1],rect[3]):
            for x in range(rect[0],rect[2]):
                if fmt==1:
                    z=struct.unpack_from('<I',b,y*pitch+x*4)[0];result.extend(((z>>16)&255,(z>>8)&255,z&255))
                else:
                    z=struct.unpack_from('<H',b,y*pitch+x*2)[0];shift,mask=(11,63) if fmt==2 else (10,31);result.extend((((z>>shift)&31)*255//31,((z>>5)&mask)*255//mask,(z&31)*255//31))
        if hashlib.sha256(result).hexdigest()!=expected:raise ValueError('Native trainer/Bag LCD oracle failed: '+mode)
    try:
        addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
        if not addr or n!=len(flash):raise ValueError('Incorrect native Flash geometry')
        C.memmove(addr,flash,n)
        act('idle=1000')
        if hns:
            act('idle=500 start=8 idle=90 a=8 idle=180 start=8 idle=30 a=8 idle=100 right=1 idle=40')
            oracle((108,0,240,68),HNS_FULL if mode=='hns-before' else HNS_EMPTY)
        else:
            act('start=1 idle=100 a=1 idle=150 start=8 idle=60 a=8 idle=80 idle=180')
            oracle((20,24,150,43),FR_NAME)
            act('a=1 idle=300 b=1 idle=400 start=8 idle=40 a=8 idle=80')
            oracle((92,0,240,64),FR_FULL if mode=='fr-toss' else FR_EMPTY)
            if mode=='fr-toss':
                act('idle=1 a=1 idle=40 idle=1 down=1 idle=12 down=1 idle=12 a=1 idle=60 a=1 idle=120 a=1 idle=120')
                oracle((92,0,240,64),FR_EMPTY)
                act('b=1 idle=120 down=1 idle=12 down=1 idle=12 a=1 idle=150 a=1 idle=180 a=1 idle=800 a=1 idle=1600')
        final=C.string_at(addr,n)
        if mode=='fr-toss':
            if final==flash or not out:raise ValueError('Native Save did not write new Flash')
            durable_write(out,final)
        elif final!=flash:raise ValueError('Cold native witness mutated Flash')
        print('PASS_NATIVE_SHARED_WITNESS '+mode)
    finally:g.retro_unload_game();g.retro_deinit()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('hns_original',type=Path);p.add_argument('hns_art',type=Path);p.add_argument('fr',type=Path);p.add_argument('core',type=Path);p.add_argument('hns_save',type=Path);p.add_argument('fr_save',type=Path);p.add_argument('root',type=Path)
    p.add_argument('--worker',choices=('hns-before','fr-toss','fr-cold','hns-after'));p.add_argument('--output',type=Path)
    a=p.parse_args()
    if a.worker:
        worker(a.worker,a.hns_art if a.worker.startswith('hns') else a.fr,a.core,a.hns_save if a.worker.startswith('hns') else a.fr_save,a.output);return
    src,dst=a.hns_save.read_bytes(),a.fr_save.read_bytes()
    h,f,who=stage_forward(a.hns_original,a.fr,src,dst)
    a.root.mkdir(exist_ok=False)
    pending=a.root/'generation-01';pending.mkdir()
    def proof(mode,hfile,ffile,out=None):
        command=[sys.executable,__file__,str(a.hns_original),str(a.hns_art),str(a.fr),str(a.core),str(hfile),str(ffile),str(a.root),'--worker',mode]
        if out:command+=['--output',str(out)]
        r=subprocess.run(command,check=True,capture_output=True,text=True,timeout=180)
        print(r.stdout.strip(),flush=True)
    hpend=pending/'hns-debited.private.sav';fpend=pending/'fr-credited.private.sav';resaved=pending/'fr-native-resaved.private.sav'
    durable_write(hpend,h);durable_write(fpend,f)
    proof('hns-before',a.hns_save,a.fr_save)
    proof('fr-toss',hpend,fpend,resaved)
    proof('fr-cold',hpend,resaved)
    actual=resaved.read_bytes()
    gen,_,fwho,qty,_=fr_read(a.fr,actual)
    if gen!=fr_read(a.fr,f)[0]+1 or fwho!=who or qty!=0:raise ValueError('Native destination generation, identity or tossed value not verified')
    hfinal,ffinal=stage_return(a.hns_original,a.fr,h,actual,who)
    hf=pending/'heart-soul.private.sav';ff=pending/'firered.private.sav'
    durable_write(hf,hfinal);durable_write(ff,ffinal);proof('hns-after',hf,ff)
    if hf.read_bytes()!=hfinal or ff.read_bytes()!=ffinal or a.hns_save.read_bytes()!=src or a.fr_save.read_bytes()!=dst:raise ValueError('Source or staged Flash changed unexpectedly')
    record={'scope':'fictional trainer identity and one Potion only','source_before':digest(src),'destination_before':digest(dst),'heart-soul':digest(hfinal),'firered':digest(ffinal),'native_toss':True,'hns_return_quantity':0,'trainer_name_gender_id_preserved':True,'guest_return':False,'party_migration':False}
    durable_write(pending/'accepted.json',json.dumps(record,sort_keys=True).encode()+b'\n');flush_directory(pending)
    pointer=a.root/'.CURRENT-ready';durable_write(pointer,b'generation-01\n');os.replace(pointer,a.root/'CURRENT');flush_directory(a.root)
    print('PASS_NATIVE_SHARED_TRAINER_POTION name_gender_id=1 native_toss=1 cold_return_qty=0 flash_atomic=1 guest_return=0 party_migration=0')
if __name__=='__main__':main()
