"""Exact local Odyssey cold input driver, optional --pc-diagnostic; never run against canonical save. Arguments: ROM, libretro core, private input save, private output. Native input sequences on stdin. Protected inputs not included."""
import ctypes as C,struct,sys
from pathlib import Path
from PIL import Image
from xgba_tardis_odyssey_profile_probe import bank_candidates
from xgba_tardis_unbound_bag_witness import checksum,LAYOUT
rom=Path(sys.argv[1]); data=rom.read_bytes()
flash=Path(sys.argv[3]).read_bytes(); output=Path(sys.argv[4]); output.mkdir(exist_ok=True)
group,mapid,x,y=8,0,10,5
from hashlib import sha256
assert sha256(data).hexdigest()=='cf763fdf82055ff01fa78176fa2574e0eb3c3b919cef39e6d61da73fa096aad4'
b=bytearray(flash)
if len(sys.argv)>5 and sys.argv[5]=="--pc-diagnostic":
 _,_,sec=bank_candidates(flash)
 b[sec[0]+9]|=1;struct.pack_into("<bbbBhh",b,sec[1]+0xc,11,5,-1,0,10,5)
 for i in (0,1):struct.pack_into("<H",b,sec[i]+0xff6,checksum(b[sec[i]:sec[i]+LAYOUT[i][1]]))
g=C.CDLL(str(Path(sys.argv[2]).resolve()));U,V,S=C.c_uint,C.c_void_p,C.c_size_t
keys=set();fmt=0;last=None
@C.CFUNCTYPE(C.c_bool,U,V)
def env(op,p):
 global fmt
 if op==10:fmt=C.cast(p,C.POINTER(C.c_int))[0];return fmt in (0,1,2)
 if op==3:C.cast(p,C.POINTER(C.c_bool))[0]=False;return True
 return False
@C.CFUNCTYPE(None,V,U,U,S)
def video(p,w,h,pitch):
 global last
 if p and (w,h)==(240,160):last=C.string_at(p,pitch*h),pitch,fmt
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
buf=C.create_string_buffer(data);game=Game(str(rom).encode(),C.cast(buf,V),len(data),None)
assert g.retro_load_game(C.byref(game))
addr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0);assert n==len(b);C.memmove(addr,bytes(b),n)
def drive(seq):
 ids=dict(Start=3,A=8,B=0,Up=4,Down=5,Left=6,Right=7)
 for pair in seq.split():
  k,n=pair.split('=');keys.clear()
  if k!='-':keys.add(ids[k])
  for _ in range(int(n)):g.retro_run()
 keys.clear()
def snap(path):
 b,pitch,fmt=last;out=bytearray()
 for y in range(160):
  for x in range(240):
   if fmt==1:
    z=struct.unpack_from('<I',b,y*pitch+x*4)[0];out.extend(((z>>16)&255,(z>>8)&255,z&255))
   else:
    z=struct.unpack_from('<H',b,y*pitch+x*2)[0];shift,mask=(11,63) if fmt==2 else (10,31);out.extend((((z>>shift)&31)*255//31,((z>>5)&mask)*255//mask,(z&31)*255//31))
 Image.frombytes('RGB',(240,160),bytes(out)).save(output/(path+'.png'))
drive('-=1000 Start=1 -=90 A=1 -=180 A=1 -=180 -=180');snap('arrival')
print('ready',flush=True)
for line in sys.stdin:
 line=line.strip()
 if line=='quit':break
 if line.startswith('shot '):snap(line[5:])
 elif line.startswith('flash '):(output/(line[6:]+'.sav')).write_bytes(C.string_at(addr,n))
 else:drive(line)
 print('OK',line,flush=True)
g.retro_unload_game();g.retro_deinit()
