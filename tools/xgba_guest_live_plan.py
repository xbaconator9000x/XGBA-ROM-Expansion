"""Version-specific paused native guest projection candidate.
Complete snapshots, no native writes here. The independent C host guard
must validate the same byte domains and perform exact stage/rollback.
"""
import struct
from xgba_seven_world_admission import PROFILES,RAM,IWRAM,FLASH,SNAP,BASE
from xgba_shared_pc_ledger import digest,require
from xgba_general_fr_codec import read_fr,POCKETS as FR_POCKETS
from xgba_tardis_fr_roster import FR_KEY_OFFSET,FR_LAYOUT
from xgba_general_ub_od_codec import read as read_other
import xgba_tardis_unbound_bag_witness as ub
import xgba_tardis_odyssey_machine as od

# Existing version boundary only. Runtime identity is supplied by exact owner
# registry; actual guest core must be paused and authenticate its own cart.
def _native(world,donor,raw):
    if world=='firered':
        n=read_fr(donor,raw);p=n.snapshot
        return n.generation,p.sections,p.party,p.storage,n.pockets,FR_LAYOUT,80
    if world=='emerald':
        from xgba_general_ee_inventory import read_ee,EE_LAYOUT
        n=read_ee(donor,raw);p=n.pc
        return n.generation,p.sections,p.party,p.storage,n.pockets,EE_LAYOUT,80
    n=read_other(world,donor,raw);sec=dict(n.banks);layout=ub.LAYOUT if world=='unbound' else od.LAYOUT
    storage=b''.join(raw[sec[i]:sec[i]+layout[i][1]] for i in range(5,14))
    return n.generation,tuple(sec[i] for i in range(14)),n.party,storage,n.pockets,layout,58 if world=='unbound' else 80

def _ee_live_party_alias(before_saved, after_saved, current, active_before, active_after):
    """Project only the reviewed Emerald cold-load empty hpLost normalization.

    LoadPlayerParty rebuilds boxed hpLost from maxHP - hp. An ordinary
    save may carry the stale 0x000a cache on a completely empty card with
    MAIL_NONE (0xff); the live field may legitimately hold 0. Never
    canonicalize a real Pokémon or write back to the preserved saved bytes.
    """
    require(len(before_saved)==len(after_saved)==len(current)==600
            and 1<=active_before<=6 and 1<=active_after<=6,'invalid EE party alias geometry')
    live_old=bytearray(before_saved);live_new=bytearray(after_saved)
    stale=bytes(30)+b"\x0a"+bytes(54)+b"\xff"+bytes(14)
    for slot in range(active_before,6):
        at=slot*100
        if (before_saved[at:at+100]==stale and current[at+30]==0):
            live_old[at+30]=0
            if slot>=active_after and after_saved[at:at+100]==stale:
                live_new[at+30]=0
    require(live_old==current,'guest live alias differs')
    return bytes(live_old),bytes(live_new)

def guest_plan(world,donor,runtime,before,after_flash,*,expected_before_sha,expected_after_sha):
    c=PROFILES[world];require(world in ('firered','unbound','odyssey','emerald') and digest(donor)==c.donor_sha and digest(runtime)==c.runtime_sha,'unreviewed guest ABI')
    require(len(before)==SNAP and len(after_flash)==FLASH and digest(before)==expected_before_sha and digest(after_flash)==expected_after_sha,'stale guest complete snapshot')
    old_flash=before[RAM+IWRAM:RAM+IWRAM+FLASH];a=_native(world,donor,old_flash);b=_native(world,donor,after_flash)
    ga,sa,pa,sta,ba,layout,width=a;gb,sb,pb,stb,bb,layout2,width2=b
    require(ga==gb and sa==sb and layout==layout2 and width==width2,'guest native bank changed')
    require(1<=len(pa)<=6 and 1<=len(pb)<=6,'first arrival requires reviewed separate bridge')
    require(sta[:4]==stb[:4] and sta[4+420*width:]==stb[4+420*width:],'native guest PC metadata changed')
    # Validate all domains, no guessed pointers; immutable IWRAM/LCD preserved.
    out=bytearray(before);spans=[]
    def mirror(addr,old,new):
        at=addr-BASE;require(len(old)==len(new) and 0<=at<=RAM-len(old) and before[at:at+len(old)]==old,'guest live alias differs')
        require(all(at+len(old)<=x or at>=y for x,y in spans),'overlapping live alias')
        spans.append((at,at+len(old)));out[at:at+len(old)]=new
    if world=='emerald':
        from xgba_general_ee_inventory import FIELDS,KEY,COUNT,PARTY
        sb2,sb1,pc=struct.unpack_from('<III',before,RAM+0x51d0)
        require(struct.unpack_from('<II',before,RAM+0x66d0)==(0x08191119,0x08193c89),'exact EE native field callbacks required')
        aa=old_flash[sa[1]+COUNT:sa[1]+PARTY+600];ab=after_flash[sb[1]+COUNT:sb[1]+PARTY+600]
        require(int.from_bytes(aa[:4],"little")==len(pa)
                and int.from_bytes(ab[:4],"little")==len(pb),'invalid EE saved party count')
        lo,ln=_ee_live_party_alias(aa[4:],ab[4:],before[c.party_ram:c.party_ram+600],len(pa),len(pb))
        mirror(sb1+COUNT,aa,ab);mirror(BASE+c.party_count_ram,aa[:1],ab[:1])
        mirror(BASE+c.party_ram,lo,ln);mirror(pc,sta,stb)
        ba,bb=dict(ba),dict(bb)
        key=struct.unpack_from('<H',before,sb2-BASE+KEY)[0]
        for p,off,count,pid in FIELDS:
            require(struct.unpack_from('<I',before,0x6b84+8*pid)[0]==sb1+off and before[0x6b88+8*pid]==count,'EE live pocket descriptor differs')
            enc=lambda rows:b''.join(struct.pack('<HH',i,q^key) for i,q in rows)
            mirror(sb1+off,enc(ba[p]),enc(bb[p]))
        out[RAM+IWRAM:RAM+IWRAM+FLASH]=after_flash
        return bytes(out)
    sb1,sb2,pc=struct.unpack_from('<III',before,RAM+0x5008)
    require(struct.unpack_from('<II',before,RAM+0x30f0)==(0x08056535,0x080565b5),'native guest safe field callbacks required')
    aa=old_flash[sa[1]+0x34:sa[1]+0x38+600];ab=after_flash[sb[1]+0x34:sb[1]+0x38+600]
    mirror(sb1+0x34,aa,ab);mirror(BASE+c.party_count_ram,aa[:1],ab[:1]);mirror(BASE+c.party_ram,aa[4:],ab[4:]);mirror(pc,sta,stb)
    ba,bb=dict(ba),dict(bb)
    if world=='firered':
        key=struct.unpack_from('<H',before,sb2-BASE+FR_KEY_OFFSET)[0]
        for p,(off,count) in FR_POCKETS.items():
            enc=lambda rows:b''.join(struct.pack('<HH',i,q^key) for i,q in rows)
            mirror(sb1+off,enc(ba[p]),enc(bb[p]))
    else:
        if world=='unbound':pointers=tuple((addr,n) for _,addr,n in ub.POCKETS)
        else:pointers=tuple(struct.iter_unpack('<II',before[0x3988c:0x3988c+40]))
        for (p,rows),(addr,n) in zip(ba.items(),pointers):
            require(len(rows)==len(bb[p])==n,'native guest expanded pocket geometry differs')
            enc=lambda r:b''.join(struct.pack('<HH',i,q) for i,q in r)
            mirror(addr,enc(rows),enc(bb[p]))
    out[RAM+IWRAM:RAM+IWRAM+FLASH]=after_flash
    return bytes(out)
