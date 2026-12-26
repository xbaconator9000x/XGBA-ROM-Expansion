"""Full source coordinator + native FR use/teach/heal + H&S cold return.

Diagnostic seeded items, actual native party and gameplay. Separate exact
original cartridges, NOT a resident TARDIS warp. Only source/log is shareable.
"""
import argparse,json,subprocess,sys,struct
from pathlib import Path
from xgba_tardis_common_native_witness import (
    HNS_ROM,FR_ROM,CORE,HNS_BASE,SCRIPTS,worker,check,HNS_START,
)
from xgba_tardis_shared_transition import (
    native,read_roster,partition,rewrite_bag,load_profiles,RegionalLedger,
    read_pocket,FR_KEY,FR_GOT_BERRY_POUCH,FR_FLAGS,stage,global_ids,
    unpack_record,u16,digest,
)

from xgba_tardis_fr_roster import project_fr_mon

def hand(n):return ' '.join(['a=1 idle=24']*n)
FR_TITLE='idle=200 start=1 idle=100 idle=200 start=1 idle=100 start=1 idle=100'
FR_CONTINUE=FR_TITLE+' a=1 idle=160 start=1 idle=60'
SCRIPTS.update({
 'fr-new':[
    (FR_TITLE+' a=1 idle=100 a=1 idle=50 a=1 idle=50 a=1 idle=120 a=1 idle=100 a=1 idle=250 a=1 idle=300 '+hand(15)+' '+hand(50)+' idle=150 idle=150 a=1 idle=100 idle=100 a=1 idle=100 a=1 idle=150','fr-new-name'),
    ('a=1 idle=20 start=1 idle=20 a=1 idle=150 idle=150 a=1 idle=150 '+hand(14)+' idle=150 a=1 idle=100 a=1 idle=20 start=1 idle=20 a=1 idle=150 idle=150 a=1 idle=150 '+hand(25)+' a=1 idle=500','fr-new-bedroom'),
    ('right=48 idle=20 up=64 idle=40 right=17 idle=20 up=32 idle=70 up=17 idle=100 idle=120 start=1 idle=40 down=1 idle=15 down=1 idle=15 a=1 idle=180 a=1 idle=1500','fr-new-saved')],
 'fr-use':[
    (FR_CONTINUE+' a=1 idle=120','fr-import-party'),
    ('b=1 idle=100 down=1 idle=20 a=1 idle=100','fr-items-before'),
    ('down=1 idle=15 a=1 idle=30 a=1 idle=250 a=1 idle=70','fr-repel-after'),
    ('right=1 idle=80','fr-native-containers'),
    ('a=1 idle=30 a=1 idle=120','fr-native-tm-case'),
    ('a=1 idle=40 a=1 idle=150 a=1 idle=250 a=1 idle=220 idle=250 idle=150','fr-native-tm-consumed'),
    ('a=1 idle=90 down=1 idle=15 a=1 idle=40 a=1 idle=120','fr-native-berry-pouch'),
    ('a=1 idle=40 a=1 idle=150 a=1 idle=250 idle=250 a=1 idle=100','fr-native-heal'),
    ('idle=150 a=1 idle=100 b=1 idle=100 a=1 idle=30 a=1 idle=120','fr-native-berry-after'),
    ('b=1 idle=120 b=1 idle=120 down=1 idle=20 down=1 idle=20 a=1 idle=250 a=1 idle=300 a=1 idle=1500','fr-native-saved')],
 'fr-cold':[(FR_CONTINUE+' a=1 idle=120','fr-cold-party')],
 'hns-fr-return':[
    ('idle=180 start=1 idle=60 a=1 idle=120 a=1 idle=180 start=1 idle=30 a=1 idle=100','hns-return-party'),
    ('a=1 idle=40 a=1 idle=130 right=1 idle=100 right=1 idle=100','hns-return-moves')],
 'hns-fr-bag':[(HNS_START,'hns-return-items'),('right=1 idle=25 right=1 idle=25 right=1 idle=25','hns-return-tm'),('right=1 idle=30','hns-return-berry')],
})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('hns_rom','fr_rom','core','hns_fixture','output'):p.add_argument(name,type=Path)
    p.add_argument('--worker',choices=tuple(SCRIPTS));p.add_argument('--input',type=Path)
    a=p.parse_args()
    if a.worker:
        worker(a.worker,a.fr_rom if a.worker.startswith('fr') else a.hns_rom,a.core,a.input,a.output);return
    inputs=(a.hns_rom,a.fr_rom,a.core,a.hns_fixture);pins=(HNS_ROM,FR_ROM,CORE,HNS_BASE)
    check(tuple(digest(p.read_bytes()) for p in inputs)==pins,'Wrong authorised input')
    a.output.mkdir(exist_ok=False,parents=True);r=a.output
    def run(mode,source=None):
        args=[sys.executable,__file__,*map(str,inputs),str(r),'--worker',mode]
        if source:args+=['--input',str(source)]
        subprocess.run(args,check=True);return (r/(mode+'.sav')).read_bytes()
    h0=a.hns_fixture.read_bytes();f0=run('fr-new')
    fg,fs,items=native(f0,'fr')
    check(fg==1 and not items and not read_roster(f0,'fr').party and not read_pocket(f0,fs,FR_KEY,'fr'),'Wrong fresh native FR checkpoint')
    profiles=load_profiles();hs,hl=partition(profiles['johto'],native(h0,'hns')[2])
    check(hs==(('item:POTION','single-use',1),),'Unexpected route29 test bag')
    l=RegionalLedger(tuple(sorted((*hs,('item:REPEL','single-use',2),('item:LEAF_STONE','single-use',1),('item:ORAN_BERRY','single-use',2),('tm:FLAMETHROWER','single-use',1)))),(('johto',hl),),'johto',1)
    h=rewrite_bag(h0,'hns',l,profiles);old=read_roster(h,'hns').party[0]
    f,d=stage(None,'heart-soul','firered',1,h,f0);_,s,rows=native(f,'fr')
    check(set(rows)=={('items',13,1),('items',86,2),('items',98,1),('machines',323,1),('berries',139,2)},'Outbound item mismatch')
    check(read_pocket(f,s,FR_KEY,'fr')==((364,1),(365,1)),'Both native containers required')
    flag=FR_FLAGS+FR_GOT_BERRY_POUCH//8;sid=1+flag//3968;at=s[sid]+flag%3968
    check(f[at]&(1<<(FR_GOT_BERRY_POUCH%8)),'Native Berry Pouch flag missing')
    (r/'fr-projected.sav').write_bytes(f);ff=run('fr-use',r/'fr-projected.sav')
    gen,_,rows=native(ff,'fr');m=read_roster(ff,'fr').party[0]
    check(gen==2 and set(rows)=={('items',13,1),('items',86,1),('items',98,1),('berries',139,1)},'Native use, teach, heal or save failed')
    check(struct.unpack_from('<4H4B',unpack_record(m)[2]['A'])==(33,43,53,0,32,30,15,0),'Native Flamethrower witness')
    check(u16(old,86)==14 and u16(m,86)==u16(m,88)==20,'Native heal mismatch')
    check(run('fr-cold',r/'fr-use.sav')==ff,'FR cold Flash changed')
    back,d2=stage(d,'firered','heart-soul',2,ff,h)
    restored=read_roster(back,'hns').party[0]
    check(project_fr_mon(restored)==m and global_ids(d)==global_ids(d2),'Returned move/HP/identity not exact')
    check(set(native(back,'hns')[2])=={('items',28,1),('ordinary',114,1),('ordinary',214,1),('berries',520,1)},'Returned bag mismatch')
    (r/'hns-returned.sav').write_bytes(back)
    check(run('hns-fr-return',r/'hns-returned.sav')==back and run('hns-fr-bag',r/'hns-returned.sav')==back,'H&S cold Flash changed')
    revisited,d3=stage(d2,'heart-soul','firered',3,back,ff)
    check(revisited==ff and global_ids(d3)==global_ids(d),'Exact native FR revisit mismatch')
    check(tuple(digest(p.read_bytes()) for p in inputs)==pins,'Original changed')
    print(json.dumps(dict(scope='Seeded ordinary items, actual native FR use/teach/heal/save and H&S return, separate cold cartridges; full coordinator, not resident warp',
        inputs=pins,flash={k:digest(v) for k,v in [('fr_fresh',f0),('fr_projected',f),('fr_native_saved',ff),('hns_return',back),('fr_revisit',revisited)]},
        moves=[33,43,53,0],pp=[32,30,15,0],hp=[14,20],global_ids_count=len(global_ids(d3)),all_cold_exact=True),indent=2))
    print('PASS_NATIVE_FR_COMMON_BAG_PARTY_ROUNDTRIP repel_used oran_healed tm35_taught containers_both hp_and_moves_exact cold_revisit')
if __name__=='__main__':main()
