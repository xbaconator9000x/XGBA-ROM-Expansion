"""Silent exact native Ghost Rowlet/Monomyth Caroot battle acceptance."""
import sys,struct,json
from pathlib import Path
from hashlib import sha256
from xgba_rr_held_xp_battle import NativeSession,KEYS,BOOT,LAB_ROUTE,BATTLE_START
from xgba_rr_rowlet_framing import FRAMED
from xgba_foreign_rr_battle_diagnostic import project_flash
from PIL import Image
CORE='1ebfd9fe60ead75a5f949b617775a38febffd0cc13ac4f0eef14ab9cc1b6602f'
RESIDENT='c424f7b668faad5d52cc9461055d16bf31f8e7326599da1f2d92600e60b0d5cf'
PREBATTLE='73297839fe83e8c11fd1b431726db2bdf68a9eec02ad34c788db453bf7b3953f'
VICTORY='4cc05150d4a1f894e988642fbe51da80cfdcfb925b1c2c3c434e66fe3394ee3d'
def digest(x):return sha256(x).hexdigest()
class Recorded(NativeSession):
    stream=None;frames=0;tick=0
    def drive(self,spec):
        for tok in spec.split():
            k,n=tok[0],tok[1:]
            self.key_id=KEYS[k]+1 if k in KEYS else 0
            for _ in range(int(n or 1)):
                self.lib.retro_run();self.tick+=1
                if self.stream and self.tick%4==0:
                    self.stream.write(self.image().tobytes());self.frames+=1
        self.key_id=0
    def state(self):
        def battle(index):
            r=self.ram(0x02023be4+88*index,88)
            return dict(species=int.from_bytes(r[:2],'little'),moves=list(struct.unpack_from('<4H',r,12)),ability=r[32],types=list(r[33:35]),pp=list(r[36:40]),hp=int.from_bytes(r[40:42],'little'),level=r[42],max_hp=int.from_bytes(r[44:46],'little'),held=int.from_bytes(r[46:48],'little'))
        return dict(party=self.party(),enemy=self.enemy(),battle=[battle(0),battle(1)],party_count=self.ram(0x02024029,1)[0],frames=self.frames,flash=digest(self.flash()))
def encode_gif(raw,output):
    data=Path(raw).read_bytes();size=240*160*3
    assert len(data)%size==0 and 4<=len(data)//size<=5000
    unique=[];dur=[]
    for i in range(len(data)//size):
        frame=data[i*size:(i+1)*size]
        delta=(round((i+1)*400/59.7275)-round(i*400/59.7275))*10
        if unique and unique[-1]==frame:dur[-1]+=delta
        else:unique.append(frame);dur.append(delta)
    images=[]
    for frame in unique:
        im=Image.frombytes('RGB',(240,160),frame).resize((480,320),Image.Resampling.NEAREST)
        assert len(im.getcolors(257) or range(257))<=256
        q=im.quantize(colors=256,dither=Image.Dither.NONE)
        assert q.convert('RGB').tobytes()==im.tobytes()
        images.append(q)
    images[0].save(output,save_all=True,append_images=images[1:],duration=dur,optimize=False,disposal=1,loop=0)
    with Image.open(output) as gif:
        assert gif.n_frames==len(unique)
        for i in range(gif.n_frames):
            gif.seek(i)
            assert gif.convert('RGB').tobytes()==Image.frombytes('RGB',(240,160),unique[i]).resize((480,320),Image.Resampling.NEAREST).tobytes()
            assert gif.info['duration']==dur[i]
    print(json.dumps(dict(samples=len(data)//size,encoded=len(unique),milliseconds=sum(dur),sha=digest(Path(output).read_bytes()))))
def main():
    if sys.argv[1]=='gif':return encode_gif(*sys.argv[2:])
    _,_,core,rom,seed,*origin=sys.argv
    assert digest(Path(core).read_bytes())==CORE
    rom=Path(rom).read_bytes();seed=Path(seed).read_bytes()
    if digest(rom)==FRAMED:
        assert (digest(seed)==VICTORY and not origin) or (len(origin)==2 and seed==project_flash(*(Path(p).read_bytes() for p in origin)))
    else:
        assert digest(rom)==RESIDENT and digest(seed)==PREBATTLE and not origin
    s=Recorded(core,rom,seed)
    try:
        s.drive(BOOT);print(json.dumps(s.state()),flush=True)
        for line in sys.stdin:
            cmd,*args=line.strip().split()
            if cmd=='drive':s.drive(' '.join(args));print(json.dumps(s.state()),flush=True)
            elif cmd=='state':print(json.dumps(s.state()),flush=True)
            elif cmd=='shot':s.shot(args[0])
            elif cmd=='flash':Path(args[0]).write_bytes(s.flash())
            elif cmd=='record':
                assert not s.stream;s.stream=open(args[0],'xb')
            elif cmd=='stop':s.stream.close();s.stream=None;print(s.frames,flush=True)
            elif cmd=='quit':break
    finally:
        if s.stream:s.stream.close()
        s.close()
if __name__=='__main__':main()
