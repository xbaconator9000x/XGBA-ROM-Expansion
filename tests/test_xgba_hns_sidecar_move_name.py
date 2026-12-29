import struct, unittest
from xgba_hns_sidecar_move_name import TEXT,SITES,digest

def execute(off,move,current):
    """Execute only the Thumb subset of the installed actual reviewed veneer."""
    r=[0]*16;r[0]=0x1234;r[1]=212;r[2]=0x2000000;r[3]=0x2000000;r[14]=0x08001001
    memory=struct.pack('<HH',current,move) if off==56 else struct.pack('<H',move)
    pc=off;equal=False;carry=False
    for _ in range(30):
        ins=struct.unpack_from('<H',TEXT,pc)[0];nextpc=pc+2
        if ins&0xf800==0x8800:
            addr=r[(ins>>3)&7]+2*((ins>>6)&31);r[ins&7]=struct.unpack_from('<H',memory,addr-0x2000000)[0]
        elif ins&0xfe00==0x1c00 or ins&0xfe00==0x1e00:
            raise AssertionError('unexpected add/sub')
        elif ins&0xf800==0x0000:
            r[ins&7]=(r[(ins>>3)&7]<<((ins>>6)&31))&0xffffffff
        elif ins&0xf800==0x2000:r[(ins>>8)&7]=ins&255
        elif ins&0xffc0==0x4280:
            a,b=r[ins&7],r[(ins>>3)&7];equal=a==b;carry=a>=b
        elif ins&0xf800==0x4800:
            r[(ins>>8)&7]=struct.unpack_from('<I',TEXT,((pc+4)&~3)+(ins&255)*4)[0]
        elif ins&0xff00 in (0xd000,0xd300):
            if equal if ins&0xff00==0xd000 else not carry:nextpc=pc+4+2*struct.unpack('b',bytes((ins&255,)))[0]
        elif ins&0xff87==0x4700:return r[(ins>>3)&15],r
        else:raise AssertionError(hex(ins))
        pc=nextpc
    raise AssertionError('no branch exit')

class StartleDisplay(unittest.TestCase):
    def test_whole_id_range(self):
        for off,yes,no,reg in [(0,0x0808d98f,0x0808d969,4),(28,0x0808d041,0x0808d019,1),(56,0x0808cb33,0x0808cb09,3)]:
            for move in range(65536):
                target,r=execute(off,move,935)
                self.assertEqual(target,yes if move<848 or move==935 else no)
                self.assertEqual(r[reg],move)
                self.assertEqual(r[14],0x08001001)
    def test_blob(self):
        self.assertEqual(digest(TEXT),'cda74cb97d8c96fc6268848e1553eb475a296979854b3e0269542f3e0a0905d4')
