"""Replay actual R79 native Odyssey story and PC cycle with the fixed-ROM probe."""
from pathlib import Path
import argparse,json,subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_odyssey import verify_cycle, checked_sections,digest,require
from xgba_tardis_mixed_od import RR_LAYOUT

def run(probe,rom,start,rr,out):
    out.mkdir()
    def stage(name,seed,keys):
        d=out/name;d.mkdir()
        save=d/'local.sav';save.write_bytes(seed)
        subprocess.run([str(probe.resolve()),str(rom.resolve()),str(save.resolve()),str(d.resolve())],
                       input='\n'.join([*keys.split(),'q','']),text=True,check=True)
        return sorted(d.glob('save*.sav'))
    # Natural Talrega doors and both mandatory native trainer double battles.
    walk='128,32 0,30 16,160 0,30 64,128 0,120 16,80 0,30 64,128 0,120 32,32 0,30 64,112 0,120'
    guild='64,32 0,20 16,48 0,20 64,192 0,20 16,32 0,20 64,64 0,30'
    fight='1,1 0,100 '*230
    approach='16,80 0,30 64,48 0,30 128,32 0,20 16,48 0,20 64,48 0,20 32,32 0,20 64,64 0,20 1,1 0,100 p'
    close='2,1 0,100 '*3
    save='8,1 0,100 128,1 0,20 128,1 0,20 1,1 0,120 1,1 0,120 1,1 0,1000 p s'
    deposit= ('1,1 0,100 '*7)+' p 2,1 0,120 1,1 0,120 p 128,1 0,20 1,1 0,150 128,1 0,20 128,1 0,20 p '+('1,1 0,130 '*3)+('2,1 0,100 '*4)
    a,b=stage('deposit',start,' '.join([walk,guild,fight,approach,close,save,deposit,save]))
    withdraw='p 64,1 0,20 '+('1,1 0,100 '*6)+'p 1,1 0,150 p '+('2,1 0,100 '*4)
    c,=stage('withdraw',b.read_bytes(),withdraw+save)
    d,=stage('cold',c.read_bytes(),close+'8,1 0,100 p 16,1 0,20 1,1 0,150 p s')
    _,sec=checked_sections(rr,RR_LAYOUT);card=rr[sec[1]+0x38:sec[1]+0x9c]
    result=verify_cycle(rom.read_bytes(),start,a.read_bytes(),b.read_bytes(),c.read_bytes(),d.read_bytes(),card)
    (out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();[p.add_argument(k,type=Path) for k in ('probe','rom','start','rr','out')];a=p.parse_args()
    run(a.probe,a.rom,a.start.read_bytes(),a.rr.read_bytes(),a.out)
