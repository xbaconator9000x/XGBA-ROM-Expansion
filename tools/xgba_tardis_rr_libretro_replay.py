"""Private replay driver for the exact two known RR native starter traces."""
import ctypes as C,sys
from pathlib import Path
from PIL import Image
from xgba_tardis_rr_party_witness import RR_SHA, digest, exact_file
core,rom,outdir,spec=sys.argv[1:5]; root=Path(outdir); assert root.is_dir()
rom_bytes=exact_file(Path(rom),32<<20)
if digest(rom_bytes)!=RR_SHA: raise ValueError('Unreviewed RR build')
g=C.CDLL(core); U,V,S=C.c_uint,C.c_void_p,C.c_size_t; fmt=0; active=0; out=None
@C.CFUNCTYPE(C.c_bool,U,V)
def env(op,p):
 global fmt
 if op==10:fmt=C.cast(p,C.POINTER(C.c_int))[0];return fmt in (0,1,2)
 if op==3:C.cast(p,C.POINTER(C.c_bool))[0]=False;return True
 return False
@C.CFUNCTYPE(None,V,U,U,S)
def video(p,w,h,pitch):
 global out
 if p and (w,h)==(240,160):out=(C.string_at(p,pitch*h),pitch)
@C.CFUNCTYPE(None)
def poll():pass
@C.CFUNCTYPE(C.c_int16,U,U,U,U)
def key(port,device,index,button):return int(port==0 and device==1 and not index and active==button+1)
@C.CFUNCTYPE(None,C.c_int16,C.c_int16)
def audio(l,r):pass
@C.CFUNCTYPE(S,V,S)
def batch(p,n):return n
for n,cb in [('environment',env),('video_refresh',video),('input_poll',poll),('input_state',key),('audio_sample',audio),('audio_sample_batch',batch)]:getattr(g,'retro_set_'+n)(cb)
g.retro_init();g.retro_load_game.restype=C.c_bool;g.retro_get_memory_size.restype=S;g.retro_get_memory_data.restype=V;
class Game(C.Structure):_fields_=[('path',C.c_char_p),('data',V),('size',S),('meta',V)]
b=C.create_string_buffer(rom_bytes); assert g.retro_load_game(C.byref(Game(rom.encode(),C.cast(b,V),len(b)-1,None)))
def flash(data=None):
 ptr,n=g.retro_get_memory_data(0),g.retro_get_memory_size(0)
 assert ptr and n==131072,(ptr,n)
 if data is not None:
  assert len(data)==n;C.memmove(ptr,data,n)
 return C.string_at(ptr,n)
def img(p):
 b,s=out
 if fmt==1:i=Image.frombytes('RGB',(240,160),b,'raw','BGRX',s)
 else:
  from struct import unpack_from
  rows=[]
  for y in range(160):
   for v in unpack_from('<240H',b,y*s):
    if fmt==2:rows.append(((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31))
    else:rows.append((((v>>10)&31)*255//31,((v>>5)&31)*255//31,(v&31)*255//31))
  i=Image.new('RGB',(240,160));i.putdata(rows)
 with p.open('xb') as f:i.save(f,format='PNG')
keys={'s':3,'a':8,'b':0,'u':4,'d':5,'l':6,'r':7,'x':10,'y':11,'e':2}
for tok in spec.split():
 k,n=tok[0],tok[1:]
 if k=='?':img(root/(n+'.png'))
 elif k=='%':
  with (root/(n+'.sav')).open('xb') as f:f.write(flash())
 elif k=='&':flash((root/(n+'.sav')).read_bytes())
 else:
  active=keys[k]+1 if k in keys else 0
  for _ in range(int(n or 1)):g.retro_run()
g.retro_unload_game();g.retro_deinit()
