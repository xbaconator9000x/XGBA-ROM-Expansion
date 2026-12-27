"""Trusted Python ResidentPC adapter to the actual native mCore C ABI."""
import ctypes as C
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from xgba_shared_pc_ledger import require
GBA_KEYS={'a':1,'b':2,'e':4,'s':8,'r':16,'l':32,'u':64,'d':128,'x':512,'y':256}
FLASH=0x20000
class DirectCore:
    def __init__(self, library, rom, flash):
        self.lib=C.CDLL(str(Path(library).resolve()))
        p,n,u=C.c_void_p,C.c_size_t,C.c_uint
        signatures={
            'open':([p,n,p,n],p),'close':([p],None),
            'frame':([p,u],C.c_bool),'read':([p,u,p,n],C.c_bool),
            'compare_byte':([p,u,C.c_uint8,C.c_uint8],C.c_bool),
            'flash':([p,p,n],C.c_bool),'restore':([p,p,n],C.c_bool),
            'rgb':([p,p,n],C.c_bool)}
        for name,(args,ret) in signatures.items():
            f=getattr(self.lib,'xgba_pc_core_'+name);f.argtypes=args;f.restype=ret
        self.buf=SimpleNamespace(raw=rom)
        self.key_id=0
        self.handle=self.lib.xgba_pc_core_open(rom,len(rom),flash,len(flash))
        require(self.handle,'direct native mCore refused exact paired selector')
    def _read(self, name, size, *args):
        out=C.create_string_buffer(size)
        require(getattr(self.lib,'xgba_pc_core_'+name)(self.handle,*args,out,size),
                'direct native read refused')
        return out.raw
    def ram(self,addr,n):
        require(type(addr)==int and 0<=addr<=0xffffffff and 0<n<=0x40000,'native RAM span')
        return self._read('read',n,addr)
    def flash(self):return self._read('flash',FLASH)
    def pc_write_flash(self,raw):
        require(len(raw)==FLASH and self.lib.xgba_pc_core_restore(self.handle,raw,len(raw)),
                'direct native Flash restore refused')
    def pc_compare_byte(self,addr,expected,want):
        require(self.lib.xgba_pc_core_compare_byte(self.handle,addr,expected,want),
                'direct native EWRAM write refused')
    def run_frame(self,key):
        self.key_id=GBA_KEYS[key] if key is not None else 0
        try:
            require(self.lib.xgba_pc_core_frame(self.handle,self.key_id),'direct native frame refused')
        finally:self.key_id=0
    def image(self):
        from PIL import Image
        return Image.frombytes('RGB',(240,160),self._read('rgb',240*160*3))
    def lcd_hash(self):return sha256(self.image().tobytes()).hexdigest()
    def close(self):
        if self.handle:
            self.lib.xgba_pc_core_close(self.handle);self.handle=None
