"""Exact receipt integration plus independent C guard negative domains."""
import ctypes,json,os,struct,subprocess,tempfile,unittest
from pathlib import Path
from xgba_guest_live_plan import *
from xgba_tardis_shared_potion import checked_sections,checksum
from xgba_tardis_fr_roster import FR_LAYOUT,FR_KEY_OFFSET
from xgba_tardis_unbound_bag_witness import banks as ub_banks,TAILS,EXT_BASE
from xgba_tardis_odyssey_shared import banks as od_banks

@unittest.skipUnless(os.getenv('XGBA_GUEST_HANDSHAKE_MANIFEST'),'actual private frozen native guest receipts required')
class GuestLiveGuard(unittest.TestCase):
    def test_whole_group(self):
        m=json.loads(Path(os.environ['XGBA_GUEST_HANDSHAKE_MANIFEST']).read_text())
        inc=Path(__file__).resolve().parents[1]/'integration/mgba'
        with tempfile.TemporaryDirectory() as t:
            src=Path(t)/'guard.c';so=Path(t)/'guard.so'
            src.write_text('#include <stdint.h>\n#include <stdbool.h>\n#include <stdlib.h>\n#include <string.h>\nstatic unsigned rd16(const uint8_t*p){return p[0]|(unsigned)p[1]<<8;}\nstatic unsigned rd32(const uint8_t*p){return rd16(p)|(uint32_t)rd16(p+2)<<16;}\n#include "xgba_guest_live_guard.h"\nbool guard(unsigned w,const uint8_t*a,const uint8_t*b,size_t n){return xgl_guard(w,a,b,n);}\n')
            subprocess.run(['cc','-shared','-fPIC','-O2','-I',str(inc),str(src),'-o',str(so)],check=True)
            lib=ctypes.CDLL(str(so));g=lib.guard;g.argtypes=[ctypes.c_uint,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t];g.restype=ctypes.c_bool
            for world,(id,donor,runtime,before,after,staged) in m.items():
                a,b,c=(Path(x).read_bytes() for x in (before,after,staged));f=b[RAM+IWRAM:RAM+IWRAM+FLASH]
                self.assertEqual(b,c);self.assertEqual(b,guest_plan(world,Path(donor).read_bytes(),Path(runtime).read_bytes(),a,f,expected_before_sha=digest(a),expected_after_sha=digest(f)));self.assertTrue(g(id,a,b,len(a)))
                for at in (0x10,RAM+0x100,RAM+IWRAM+FLASH-1):
                    bad=bytearray(b);bad[at]^=1;self.assertFalse(g(id,a,bytes(bad),len(a)))
                # Mutate a native regional key with matching live alias and
                # valid native bank CRC. Independent guard must still reject,
                # rather than rely on a generic checksum or unrelated RAM.
                bad=bytearray(b);flash=bytearray(f)
                if world=='firered':
                    _,sec=checked_sections(f,FR_LAYOUT);sb1,sb2=struct.unpack_from('<II',b,RAM+0x5008)
                    sk=struct.unpack_from('<H',f,sec[0]+FR_KEY_OFFSET)[0];lk=struct.unpack_from('<H',b,sb2-BASE+FR_KEY_OFFSET)[0]
                    off=sec[1]+0x3b8;struct.pack_into('<HH',flash,off,364,1^sk);struct.pack_into('<HH',bad,sb1-BASE+0x3b8,364,1^lk)
                    struct.pack_into('<H',flash,sec[1]+0xff6,checksum(flash[sec[1]:sec[1]+FR_LAYOUT[1][1]]))
                elif world=='unbound':
                    _,sec=ub_banks(f);ext=[x for i,j,z in TAILS for x in range(sec[i]+j,sec[i]+z)]+[x for i in (30,31) for x in range(i*4096,i*4096+0xff0)]
                    off=0x0203c228-EXT_BASE
                    # Exact existing native local key row, quantity changed.
                    for j,v in enumerate(struct.pack('<HH',364,2)):flash[ext[off+j]]=v
                    struct.pack_into('<HH',bad,0x0203c228-BASE,364,2)
                elif world=='emerald':
                    from xgba_general_ee_inventory import EE_LAYOUT,read_ee
                    n=read_ee(Path(donor).read_bytes(),f);sec=n.pc.sections
                    sb2,sb1=struct.unpack_from('<II',b,RAM+0x51d0)
                    sk=struct.unpack_from('<H',f,sec[0]+0xac)[0];lk=struct.unpack_from('<H',b,sb2-BASE+0xac)[0]
                    off=sec[1]+0x5d8;oldid,oldq=struct.unpack_from('<HH',flash,off)
                    self.assertEqual((oldid,oldq^sk),(709,1))
                    struct.pack_into('<HH',flash,off,oldid,2^sk);struct.pack_into('<HH',bad,sb1-BASE+0x5d8,oldid,2^lk)
                    struct.pack_into('<H',flash,sec[1]+0xff6,checksum(flash[sec[1]:sec[1]+EE_LAYOUT[1][1]]))
                else:
                    _,sec=od_banks(f);struct.pack_into('<HH',flash,sec[13]+0x7fc,364,2);ptr=struct.unpack_from('<I',b,0x39894)[0];struct.pack_into('<HH',bad,ptr-BASE,364,2)
                bad[RAM+IWRAM:RAM+IWRAM+FLASH]=flash
                self.assertFalse(g(id,a,bytes(bad),len(a)),'local key change accepted')
if __name__=='__main__':unittest.main()
