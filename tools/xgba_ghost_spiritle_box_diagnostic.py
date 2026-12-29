"""R154 isolated native Ghost box diagnostic: no authority to publish a primary owner."""
from xgba_hns_spiritle_boxed_departure import *

GEN64='c8c09b3c259bb4a8a13026ff56509e8125482b23f8455faf73293efddafeeab9'
GHOST_DORMANT='f2357d2f4cb3a9fda3c54744193a78ba2caa013687204f593727e9e2487bd8b6'

def prepare_diagnostic(owner):
    state,fl,sha,bag=owner.recover_joint()
    require((sha,state.generation,state.active)==(GEN64,64,HNS)
            and digest(fl[GG])==GHOST_DORMANT and digest(fl[HNS])==R153_FLASH,
            'exact immutable primary gen64 required')
    c=owner.carts[GG];p=owner.profiles[GG].native
    mon=next(e for e in state.entries if e.identity==SPIRITILE_UID)
    rev=owner.spiritile.revision(4);v=rev.view(GG)
    require(rev.canonical==mon.canonical==v.parties[0] and v.boxed is None
            and mon.position==Logical('box',0),'exact origin canonical boxed owner required')
    card=v.parties[0];pid,ot,parts=unpack_record(card)
    require(u16(parts['G'],0)==7 and u32(parts['G'],4)==168 and parts['G'][9]==72
            and parts['A'][:8]==struct.pack('<4H',33,39,0,0)
            and parts['A'][8:10]==bytes((31,30)) and u16(card,86)==14 and u16(card,88)==19,
            'exact native origin card semantics required')
    # Only this isolated registry gets a candidate view; the primary registry
    # and its durable owner remain unchanged. HP is retained in the canonical
    # 100-byte record and is not invented in the native 80-byte box prefix.
    candidate=card[:80]
    diagnostic=replace(owner.spiritile,revisions=tuple(replace(r,views=tuple(replace(x,boxed=candidate) if x.world==GG else x for x in r.views)) if r.number==4 else r for r in owner.spiritile.revisions))
    bindings=(*owner.bindings[:-1],diagnostic)
    before=read(p,c.original,fl[GG])
    provisional=make(GG,state.generation,state.boxes,state.entries,bindings,state.caches)
    staged=stage_native(provisional,p,0,bindings,c.original,before)
    after=read(p,c.original,staged.staged)
    require(not staged.window.escrow and after.boxed==((0,candidate),*before.boxed)
            and after.party==tuple(bindings[i].revision(next(e.revision for e in state.entries if e.identity==bindings[i].identity)).view(GG).parties[0] for i in (0,len(bindings)-2))
            and region(GG).capture(c.original,before.flash)==region(GG).capture(c.original,after.flash)
            and before.generation==after.generation and before.storage[:4]==after.storage[:4]
            and before.storage[84:]==after.storage[84:],'isolated candidate changed unrelated Ghost custody')
    # Primary still explicitly refuses this target; diagnostic cannot publish.
    require(owner.recover_joint()[2]==sha,'diagnostic mutated primary')
    return c.selector,after.flash,card

SEED='a83dd1b60b1357f515389ee7e3b3a683e3667aeb100299a50d85d10b7faf6653'
INITIAL='7ddf757c8ea2cddc6fecaf4bfff80b3e7b07523662c27608404d6744361c7e6f'
WITHDRAW_LIVE='ad013247afb310dbffad4ecaa885fa3cd86f0973945eefdd347177f3c5823207'
PARTIAL='470c9792e58b511faed3bf9be3164c0ef21aaeb3ae026096d2b6ea5b46af2109'
SAVED='a5836d51955c00b531b3d2d31ca2852de0a91d979891181769f14df933683687'
FIELD='202490b67860c4f6b80266f103b0a3893a1be5f7c76d30c8f45627157359b6d1'
COLD='d371e26dd452c05af19e3bbda04aa7775af3a919049200ea2a045492a1471fa2'
FLASH='c0f9d40cbefecd457a45b1755f76960cf7f3413ca338a198643eb624fe8ab00a'
BOX='e680b479d901f7491a3c5248df63c95ae386f453a1ec2f20d37370c97bcf5432'
HEALED='4a0feed4c4e4facea9b74e7a2125e9bb010ba99e673c6c6d7181bc8eb483ee6e'

def observed_ghost_withdrawal_hp(canonical,actual):
    """Only native withdrawal of this represented damaged card may heal it.

    Caller must separately authenticate ordinary native UI and Save/cold
    receipts. This function does not alter the canonical record on travel or
    boxed projection, and refuses all other byte/identity/PP mutations.
    """
    require(len(canonical)==len(actual)==100 and digest(canonical[:80])==BOX
            and u16(canonical,86)==14 and u16(canonical,88)==19
            and tuple((i,a,b) for i,(a,b) in enumerate(zip(canonical,actual)) if a!=b)==((86,14,19),)
            and digest(actual)==HEALED,'unreviewed Ghost native withdrawal mutation')
    return actual

def verify_diagnostic(owner,initial,withdraw_live,partial,saved,field,cold):
    rom,seed,canonical=prepare_diagnostic(owner)
    require(digest(seed)==SEED and digest(canonical[:80])==BOX
            and tuple(digest(x) for x in (initial,withdraw_live,partial,saved,field,cold))==(INITIAL,WITHDRAW_LIVE,PARTIAL,SAVED,FIELD,COLD)
            and flash(initial)==flash(withdraw_live)==seed
            and flash(saved)==flash(field)==flash(cold) and digest(flash(field))==FLASH,
            'exact private isolated native Ghost diagnostic receipts required')
    c=owner.carts[GG];p=owner.profiles[GG].native
    try:read(p,c.original,flash(partial))
    except ValueError as error:require('Newer corrupt or incomplete save bank' in str(error),'unexpected partial native save error')
    else:raise ValueError('partial native bank unexpectedly accepted')
    a,b=read(p,c.original,seed),read(p,c.original,flash(field))
    healed=observed_ghost_withdrawal_hp(canonical,b.party[2])
    require(a.generation==6 and b.generation==7 and b.party[:2]==(a.party[0],with_friendship_ghost(a.party[1],75))
            and unpack_record(a.party[1])[2]['G'][9]==74
            and a.boxed[0]==(0,canonical[:80]) and b.boxed==a.boxed[1:]
            and a.storage[:4]==b.storage[:4] and a.storage[84:]==b.storage[84:]
            and b.storage[4:84]==bytes(80)
            and struct.unpack_from('<hhBB',b.flash,b.sections[1])==(15,11,5,4)
            and region(GG).capture(c.original,a.flash)==region(GG).capture(c.original,b.flash),
            'unrelated diagnostic native custody drift')
    # Native PC UI owns an intermediate mutation before field callback/count
    # refresh. Observe exact party bytes and box slot removal, but do not
    # publish any owner from this unsettled UI or partial save.
    require(withdraw_live[0x24284:0x24284+300]==b''.join(b.party),'native PC withdrawal live card differs')
    pc=struct.unpack_from('<I',withdraw_live,RAM+0x5010)[0]-0x02000000
    require(withdraw_live[pc+4:pc+84]==bytes(80)
            and withdraw_live[pc+84:pc+164]==a.boxed[1][1],'native PC live box ownership differs')
    for snap,n in ((initial,a),(field,b),(cold,b)):
        sb,pc=struct.unpack_from('<I',snap,RAM+0x5008)[0],struct.unpack_from('<I',snap,RAM+0x5010)[0]
        verify_live(owner.trainer,GG,n.flash,snap[:RAM],struct.unpack_from('<I',snap,RAM+0x500c)[0])
        owner.verify_bag_snapshot(GG,snap)
        require(not plan(n,n,Aliases(sb,pc),snap[:RAM]).changes,'complete isolated native aliases differ')
    # Verified scoped boxed representation, suitable for a later explicit
    # primary registry migration. The returned binding itself retains HP14.
    # The healed native card belongs only to the diagnostic, not the primary.
    revision=owner.spiritile.revision(4)
    boxed=replace(revision,views=tuple(replace(v,boxed=canonical[:80]) if v.world==GG else v for v in revision.views))
    binding=replace(owner.spiritile,revisions=tuple(boxed if r.number==4 else r for r in owner.spiritile.revisions))
    require(binding.revision(4).canonical==canonical and binding.revision(4).view(GG).boxed==canonical[:80]
            and owner.recover_joint()[2]==GEN64 and owner.spiritile.revision(4).view(GG).boxed is None,
            'diagnostic may not publish or heal primary')
    return binding,healed
