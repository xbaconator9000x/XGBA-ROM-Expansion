"""Replay exact R77 Cyndaquil through native EE PC on a disposable save."""
import argparse
import json
import struct
import subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_pc_ee import profile, verify_cycle, read, require, checked_sections, digest
from xgba_tardis_hoenn_party import EE_LAYOUT,EE_PARTY,EE_PARTY_COUNT,check_crc,check_changes
from xgba_tardis_hoenn_roster import fictional_roster,Roster
from xgba_tardis_mixed_ee import RR_LAYOUT

OPEN=['1,1','0,100']*7
WALK=['32,32','0,20','64,32','0,20']
UP=['64,1','0,20']
DOWN=['128,1','0,25']
STORE=['1,1','0,120']
EXIT=['2,1','0,100']*5
SAVE=['8,1','0,100']+['128,1','0,20']*3+STORE*5+['0,940','1,1','0,240']

def diagnostic(rom,flash):
    require(digest(flash)=='c5403509e79201602a99bd9e8ddaf7de307a7dce750a5763dc8105917f926200',
            'exact R77 ordinary Hoenn save required')
    q=read(profile(),rom,flash); z=q.sections[1]
    f=fictional_roster(Roster(q.party,(bytes(80),)*420)).party[1]
    out=bytearray(flash); out[z+EE_PARTY_COUNT]=2
    out[z+EE_PARTY:z+EE_PARTY+200]=f+q.party[0]
    struct.pack_into('<bbbBhh',out,z+12,2,2,-1,0,12,4) # native Continue -> Oldale PC
    out[q.sections[0]+9]|=1
    sections=dict(enumerate(q.sections))
    check_crc(out,sections,EE_LAYOUT,[0,1])
    check_changes(flash,out,{*range(z+12,z+20),q.sections[0]+9,z+EE_PARTY_COUNT,
                  *range(z+EE_PARTY,z+EE_PARTY+200)},sections,[0,1])
    return bytes(out)

def rr_canonical(flash):
    _,sections=checked_sections(flash,RR_LAYOUT)
    return flash[sections[1]+0x38:sections[1]+0x9c]

def main(a):
    a.out=a.out.resolve()
    a.out.mkdir()
    rom=a.rom.read_bytes(); base=diagnostic(rom,a.ee_save.read_bytes())
    def replay(name,save,keys):
        dest=a.out/name;dest.mkdir()
        work=dest/'local.sav';work.write_bytes(save)
        subprocess.run([str(a.probe.resolve()),str(a.rom.resolve()),str(work),str(dest),digest(rom),*keys],check=True)
        raw=work.read_bytes()
        # The file-backed mGBA probe may append a 16-byte RTC timestamp;
        # those bytes are not cartridge Flash.
        require(len(raw) in (0x20000,0x20010),'unexpected emulator save container')
        work.write_bytes(raw[:0x20000])
        return raw[:0x20000]
    dep=replay('deposit',base,WALK+OPEN+DOWN+STORE+DOWN+STORE*4+EXIT+SAVE)
    wd=replay('withdraw',dep,UP+OPEN+DOWN*2+['1,1','0,150']+STORE*2+EXIT+SAVE)
    frozen=replay('cold',wd,['8,1','0,100','1,1','0,150'])
    require(wd==frozen,'independent fresh Continue mutated Flash')
    lcd=digest((a.out/'cold/step03.ppm').read_bytes())
    require(lcd=='58374df9aa904c398fc17376eff533711bce1cb968f7e18a60548ed9e10f9f4b',
            'independent cold native party LCD mismatch')
    receipt=verify_cycle(rom,base,dep,wd,rr_canonical(a.rr_save.read_bytes()))
    receipt['cold_party_lcd_sha256']=lcd
    (a.out/'diagnostic.sav').write_bytes(base)
    (a.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(receipt)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('probe','rom','ee_save','rr_save','out'):p.add_argument(k,type=Path)
    main(p.parse_args())
