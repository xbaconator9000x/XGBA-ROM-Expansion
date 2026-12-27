"""Exact native held-XP routine proof and origin-aware effect selection.

Source-only reference; does not patch live games, hand out aliases, mount a
cartridge, or write saves. The diagnostic boots a private volatile copy of an
authorized donor at an explicitly reviewed Thumb routine entry and exits at
its continuation. Original arithmetic and item getter instructions execute
on the real mGBA ARM7 core, not a Python imitation.
"""
from dataclasses import dataclass,asdict
from hashlib import sha256
from pathlib import Path
import argparse,ctypes as C,json,struct
from xgba_item_compatibility import GG_ID,RR_ID,PROFILES,ORIGIN_RECEIPTS
from xgba_foreign_ghost_rowlet_pages import lz_page
from xgba_foreign_ghost_fr_diagnostic import literal_lz

BASE=0x08000000
ENTRY=0x1fd0000
OUT=0x0203ff00
MARK=0x58504742
GET_EFFECT=0x9a924
GET_PARAM=0x9a948
XP_BRANCH=0x21dba
XP_EXIT=0x21dce
ITEM_SLOT=197
DIAG_ALIAS=375
ALIAS_TAIL=ENTRY+0x2000
DIVIDE=0x1e4018
DIVIDE_SHA='c45a54a8220840e15be2ce679dcfbc4e0622099cd8e7e8c26e5db4d5bb77a91a'
PLACEHOLDER_SHA='f2c879fdb435e4978ed657c39b612eff95c7e875354a6457a406e2f330001a7d'

def digest(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)

@dataclass(frozen=True)
class XpEffect:
    origin:str
    slot:int
    donor_sha256:str
    identity:str
    record_sha256:str
    description_sha256:str
    native_effect:int
    native_parameter:int
    percent:int
    getter_sha256:str
    param_getter_sha256:str
    branch_sha256:str

# R93 records the dormant stock branch, not necessarily the active gameplay
# reward routine. R94 traced the expanded RR engine and measured native
# local Lucky Egg at 250 percent. Preserve both evidence scopes.
ACTIVE_NATIVE_PERCENT={GG_ID:200,RR_ID:250}
EFFECTS={
 GG_ID:XpEffect(GG_ID,197,PROFILES[GG_ID][0],GG_ID+'.item.00c5',
   'b5eaa17611cff4e3fcc99258be62e8ee85f4b75cd84ce08c36c32273b25fac51',
   '0bb9253067ff69df631070dbf357204d1d7d4287c5e9729db58fa517f41014a5',40,0,200,
   '027ae32af5e277c70f7d544c47a04ef8d6a4000b10591ad051b52e9564abc953',
   'af133c70ca691a50c77bcad8bab1ee86653c93e0d095177ae5e08d6cee05b8ed',
   'ccaf57cc647ed384bc436286e6d46d9f8dfe7d36973f176d77afa104795454aa'),
 RR_ID:XpEffect(RR_ID,197,PROFILES[RR_ID][0],RR_ID+'.item.00c5',
   '8d4ccf789ef4870bb1de17ed1f819539504a9192eab493d1f42e60bf612423c3',
   '66de62ef6c52d55f58fec08c7fb00a7063159f7d4db59b67392989a0107334c2',40,0,150,
   '1af23925fb59c927c1a601320659214295c6894aad8e17f073d869eeded677d2',
   '342438f3270b61671b713c173224211223ff410cd8c9407b339c5d5bbffeda46',
   '226592272c4d9900cd4f43a43f1592346234ba61b0d8c9c1d258e3abcc194587'),
}
CALL_SHA='26b98522c294b8bf4a24d10b93208c1ea335033d672ed29151bf3cf34a76dcba'
EXIT_SHA='c00b8fc4ea88986002951ba533505ec1cf62d8542aafb59dc158daef286f74aa'

def validate_rom(rom,origin):
    require(origin in EFFECTS,'unreviewed XP origin')
    p=EFFECTS[origin]
    require(len(rom)==0x2000000 and digest(rom)==p.donor_sha256,'exact XP donor required')
    base=PROFILES[origin][1];row=rom[base+p.slot*44:base+(p.slot+1)*44]
    require(digest(row)==p.record_sha256 and tuple(row[18:20])==(p.native_effect,p.native_parameter),'held item row differs')
    for at,n,h in ((GET_EFFECT,36,p.getter_sha256),(GET_PARAM,36,p.param_getter_sha256),
                  (XP_BRANCH,20,p.branch_sha256),(0x21cb8,8,CALL_SHA),(XP_EXIT,2,EXIT_SHA),(DIVIDE,128,DIVIDE_SHA)):
        require(digest(rom[at:at+n])==h,'native held-XP routine drift')
    require(struct.unpack_from('<H',rom,XP_BRANCH+8)[0]==0x2000|p.percent,'native XP percentage differs')
    start=struct.unpack_from('<I',row,20)[0]-BASE
    require(0<=start<len(rom),'held item description pointer outside source')
    end=rom.find(b'\xff',start,min(start+512,len(rom)))
    require(end>=start and digest(rom[start:end+1])==p.description_sha256,'held origin description drift')
    return p

def select_effect(receipt,destination):
    """A portable held-effect plan is bound to *origin identity*, never raw ID.
    Current shared host must escrow cross-world delivery. Only the separately
    reviewed private GG->RR alias diagnostic can test the foreign arithmetic.
    """
    require(isinstance(receipt,dict),'missing acquired origin receipt')
    origin=receipt.get('source_origin');require(origin in EFFECTS,'unsupported acquired held item')
    require(destination in PROFILES,'unknown destination profile')
    p=EFFECTS[origin]
    exact=next(r for r in json.loads(ORIGIN_RECEIPTS.read_bytes())['rows'] if r['source_origin']==origin and r['source_native_slot']==p.slot)
    keys=('identity','acquired_policy','source_origin','source_donor_sha256','source_native_slot',
          'native_record_sha256','native_description_sha256','hold_effect_native','hold_parameter_native')
    require(all(receipt.get(k)==exact[k] for k in keys),'acquired held origin identity drift')
    identity=p.identity
    if destination==origin:
        return {'identity':identity,'percent':ACTIVE_NATIVE_PERCENT[origin],'status':'native-origin','native_slot':p.slot,'diagnostic_alias_slot':None}
    # RR native Lucky Egg at slot197 is never an alias for the Ghost item.
    if (origin,destination)==(GG_ID,RR_ID):
        return {'identity':identity,'percent':p.percent,'status':'foreign-handler-required','native_slot':None,'diagnostic_alias_slot':DIAG_ALIAS}
    return {'identity':identity,'percent':ACTIVE_NATIVE_PERCENT[origin],'status':'escrow','native_slot':None,'diagnostic_alias_slot':None}

def source_receipt(origin):
    require(origin in EFFECTS,'unsupported origin receipt')
    return next(r for r in json.loads(ORIGIN_RECEIPTS.read_bytes())['rows'] if r['source_origin']==origin and r['source_native_slot']==ITEM_SLOT)

def foreign_alias(rr,ghost):
    """Exact volatile RR alias candidate, never a live patch/save or public ROM.

    Preserve origin native name, description, price and private item icon
    pages; use the already identical reviewed no-field-use callback. Only
    the diagnostic harness can select its source-specific XP handler. Slot
    375 is exact unused-row evidence, not a universal allocation guarantee.
    """
    validate_rom(rr,RR_ID);validate_rom(ghost,GG_ID)
    plan=select_effect(source_receipt(GG_ID),RR_ID)
    require(plan['diagnostic_alias_slot']==DIAG_ALIAS,'foreign origin binding refused')
    srcbase=PROFILES[GG_ID][1];dstbase=PROFILES[RR_ID][1]
    src=ghost[srcbase+ITEM_SLOT*44:srcbase+(ITEM_SLOT+1)*44]
    dst=rr[dstbase+ITEM_SLOT*44:dstbase+(ITEM_SLOT+1)*44]
    blank=dstbase+DIAG_ALIAS*44
    require(digest(rr[blank:blank+44])==PLACEHOLDER_SHA,'RR diagnostic alias row no longer vacant')
    require(src[24:]==dst[24:],'source/destination field or battle callback drift')
    require(rr[ALIAS_TAIL:ALIAS_TAIL+4096]==b'\xff'*4096,'RR private alias tail occupied')
    out=bytearray(rr);cursor=ALIAS_TAIL
    def append(data):
        nonlocal cursor
        at=cursor;end=at+len(data);require(end<=ALIAS_TAIL+4096,'private alias extent exceeded')
        out[at:end]=data;cursor=(end+3)&~3;return BASE+at
    ptr=struct.unpack_from('<I',src,20)[0]-BASE
    end=ghost.find(b'\xff',ptr,min(ptr+512,len(ghost)))
    require(end>=ptr,'source held description unterminated')
    desc=ghost[ptr:end+1];rec=bytearray(src)
    struct.pack_into('<H',rec,14,DIAG_ALIAS);struct.pack_into('<I',rec,20,append(desc))
    out[blank:blank+44]=rec
    # Use exact original private icon content. No pixels are emitted by this tool.
    srcicon=PROFILES[GG_ID][3]+8*ITEM_SLOT
    dsticon=PROFILES[RR_ID][3]+8*DIAG_ALIAS
    image_ptr,palette_ptr=struct.unpack_from('<II',ghost,srcicon)
    image=lz_page(ghost,image_ptr,288);palette=lz_page(ghost,palette_ptr,32)
    struct.pack_into('<II',out,dsticon,append(literal_lz(image)),append(literal_lz(palette)))
    result=bytes(out)
    require(result[dstbase+ITEM_SLOT*44:dstbase+(ITEM_SLOT+1)*44]==dst,'native Lucky Egg row changed')
    require(result[XP_BRANCH:XP_EXIT]==rr[XP_BRANCH:XP_EXIT],'native Lucky Egg arithmetic changed')
    require(result[blank:blank+14]==src[:14] and tuple(result[blank+18:blank+20])==(40,0),'foreign alias identity or effect byte differs')
    desc_at=struct.unpack_from('<I',result,blank+20)[0]-BASE
    require(result[desc_at:desc_at+len(desc)]==desc,'foreign origin description drift')
    a,b=struct.unpack_from('<II',result,dsticon)
    require(lz_page(result,a,288)==image and lz_page(result,b,32)==palette,'foreign origin icon readback drift')
    # No writes to any other native slot or area.
    allowed=((blank,blank+44),(dsticon,dsticon+8),(ALIAS_TAIL,cursor))
    last=0
    for start,end in sorted(allowed):
        require(last<=start<=end<=len(rr) and result[last:start]==rr[last:start],'foreign alias write outside reviewed extent')
        last=end
    require(result[last:]==rr[last:],'foreign alias write outside reviewed extent')
    return result,plan

class Thumb:
    """Minimal local probe assembler: only instruction/literal/near thunk."""
    def __init__(self,base):
        self.base=base;self.code=bytearray();self.literals=[];self.bl=[];self.branches=[];self.labels={}
    def emit(self,x):self.code.extend(struct.pack('<H',x))
    def label(self,name):self.labels[name]=self.base+len(self.code)
    def literal(self,reg,value):
        self.literals.append((len(self.code),reg,value));self.emit(0)
    def call(self,name):
        self.bl.append((len(self.code),name));self.emit(0);self.emit(0)
    def branch(self,condition,name):
        self.branches.append((len(self.code),condition,name));self.emit(0)
    def finish(self):
        for off,condition,name in self.branches:
            delta=self.labels[name]-(self.base+off+4)
            require(delta%2==0 and -256<=delta<=254 and 0<=condition<14,'probe conditional branch out of range')
            struct.pack_into('<H',self.code,off,0xd000|(condition<<8)|((delta//2)&0xff))
        for off,name in self.bl:
            delta=self.labels[name]-(self.base+off+4)
            require(not delta%2 and -(1<<22)<=delta<(1<<22),'probe BL out of range')
            struct.pack_into('<HH',self.code,off,0xf000|((delta>>12)&0x7ff),0xf800|((delta>>1)&0x7ff))
        if (self.base+len(self.code))%4:self.emit(0x46c0)
        for off,reg,value in self.literals:
            addr=self.base+len(self.code);pc=(self.base+off+4)&~3;delta=addr-pc
            require(delta>=0 and delta%4==0 and delta<=1020,'probe literal out of range')
            struct.pack_into('<H',self.code,off,0x4800|(reg<<8)|(delta//4))
            self.code.extend(struct.pack('<I',self.labels[value]|1 if isinstance(value,str) else value))
        return bytes(self.code)

def probe_rom(rom,origin,item,base_xp,*,foreign_source=None):
    """Private diagnostic cartridge, not a playable mod or spreadable patch."""
    validate_rom(rom,origin)
    require(type(item) is int and item in ((0,ITEM_SLOT,DIAG_ALIAS) if foreign_source is not None else (0,ITEM_SLOT)),'only reviewed item and no-item control')
    if foreign_source is not None:
        require(origin==RR_ID,'foreign diagnostic requires exact RR destination')
        rom,plan=foreign_alias(rom,foreign_source)
    candidate_sha=digest(rom)
    require(type(base_xp) is int and 0<=base_xp<=0x7fffff,'safe native arithmetic range')
    require(rom[ENTRY:ENTRY+4096]==b'\xff'*4096,'diagnostic tail occupied')
    # ARM boot branch to private blank tail, stack setup, enter Thumb.
    t=Thumb(BASE+ENTRY+20)
    t.literal(0,item);t.literal(3,BASE+GET_EFFECT+1);t.call('thunk')
    t.literal(1,OUT);t.emit(0x6008)  # result effect
    t.literal(0,item);t.literal(3,BASE+GET_PARAM+1);t.call('thunk')
    t.literal(1,OUT);t.emit(0x6048) # result parameter
    t.emit(0x680c) # ldr r4,[r1] (native XP branch's hold-effect register)
    t.literal(2,base_xp);t.emit(0x608a) # str r2,[r1,#8]
    t.emit(0x3108);t.emit(0x4689) # add r1,#8; mov r9,r1
    t.literal(2,'return');t.emit(0x4692) # mov r10,r2 (controlled exit)
    if foreign_source is not None:
        # Only this authenticated, distinct alias routes to origin-specific
        # arithmetic. Native local item197 and no-held use the unchanged RR block.
        t.literal(0,item);t.literal(2,DIAG_ALIAS);t.emit(0x4290);t.branch(0,'foreign_xp')
    t.literal(3,BASE+XP_BRANCH+1);t.emit(0x4718) # bx r3
    if foreign_source is not None:
        t.label('foreign_xp');t.emit(0x2c28);t.branch(1,'return')
        t.emit(0x464c);t.emit(0x6821);t.emit(0x2000|plan['percent'])
        t.emit(0x4348);t.emit(0x2164)
        t.literal(3,BASE+DIVIDE+1);t.call('thunk')
        t.emit(0x6020);t.emit(0x4750)
    t.label('return');t.literal(1,OUT);t.literal(0,MARK);t.emit(0x60c8);t.emit(0xe7fe)
    t.label('thunk');t.emit(0x4718)
    thumb=t.finish()
    arm=struct.pack('<IIIII',0xe59fd004,0xe59f0004,0xe12fff10,0x03007f00,BASE+ENTRY+21)
    out=bytearray(rom)
    struct.pack_into('<I',out,0,0xea000000|((ENTRY-8)//4))
    out[ENTRY:ENTRY+len(arm+thumb)]=arm+thumb
    # Native BNE and executed original multiplication/division/store converge here.
    # Return continuation only: arithmetic and original item getter remain untouched.
    struct.pack_into('<H',out,XP_EXIT,0x4750) # bx r10
    require(out[XP_BRANCH:XP_EXIT]==rom[XP_BRANCH:XP_EXIT] and out[GET_EFFECT:GET_PARAM+36]==rom[GET_EFFECT:GET_PARAM+36],'diagnostic modified native proof span')
    return bytes(out),candidate_sha

def run_probe(core,rom,origin,item,base_xp,*,foreign_source=None):
    native,candidate_sha=probe_rom(rom,origin,item,base_xp,foreign_source=foreign_source);lib=C.CDLL(str(Path(core).resolve()))
    U,V,S=C.c_uint,C.c_void_p,C.c_size_t
    class Descriptor(C.Structure):
        _fields_=[('flags',C.c_uint64),('ptr',V),('offset',S),('start',S),('select',S),('disconnect',S),('length',S),('addrspace',C.c_char_p)]
    class MemoryMap(C.Structure):
        _fields_=[('descriptors',C.POINTER(Descriptor)),('count',U)]
    memory={}
    @C.CFUNCTYPE(C.c_bool,U,V)
    def env(op,p):
        if op==(36|0x10000):
            m=C.cast(p,C.POINTER(MemoryMap)).contents
            for i in range(m.count):
                d=m.descriptors[i]
                if d.ptr:memory[d.start]=(d.ptr+d.offset,d.length)
            return True
        if op==10:return C.cast(p,C.POINTER(C.c_int))[0] in (0,1,2)
        if op==3:C.cast(p,C.POINTER(C.c_bool))[0]=False;return True
        return False
    @C.CFUNCTYPE(None,V,U,U,S)
    def video(*_):pass
    @C.CFUNCTYPE(None)
    def poll():pass
    @C.CFUNCTYPE(C.c_int16,U,U,U,U)
    def key(*_):return 0
    @C.CFUNCTYPE(None,C.c_int16,C.c_int16)
    def audio(*_):pass
    @C.CFUNCTYPE(S,V,S)
    def batch(_,n):return n
    for n,cb in [('environment',env),('video_refresh',video),('input_poll',poll),
                 ('input_state',key),('audio_sample',audio),('audio_sample_batch',batch)]:
        getattr(lib,'retro_set_'+n)(cb)
    lib.retro_init();lib.retro_load_game.restype=C.c_bool
    lib.retro_get_memory_size.restype=S;lib.retro_get_memory_data.restype=V
    lib.retro_serialize_size.restype=S;lib.retro_serialize.restype=C.c_bool
    class Game(C.Structure):_fields_=[('path',C.c_char_p),('data',V),('size',S),('meta',V)]
    buf=C.create_string_buffer(native);mounted=False
    try:
        mounted=lib.retro_load_game(C.byref(Game(b'Private-held-XP-probe.gba',C.cast(buf,V),len(native),None)))
        require(mounted,'mGBA refused private diagnostic')
        for _ in range(5):lib.retro_run()
        pointer,size=memory.get(0x02000000,(lib.retro_get_memory_data(2),lib.retro_get_memory_size(2)))
        if pointer and size>=0x40000:
            result=C.string_at(pointer+(OUT-0x02000000),16);method='native-ewram-map'
        else:
            # Older libretro builds do not expose EWRAM through memory ID2.
            # A native in-memory serialization still contains the written
            # marker; require exactly one occurrence, not a purported value
            # calculated here. No state bytes leave this process.
            save=C.create_string_buffer(lib.retro_serialize_size())
            require(lib.retro_serialize(save,len(save)),'mGBA serialization refused')
            marker_bytes=struct.pack('<I',MARK)
            serialized=save.raw
            offsets=[i for i in range(0,len(serialized)-3,4) if serialized[i:i+4]==marker_bytes]
            require(len(offsets)==1 and offsets[0]>=12,'native EWRAM marker missing or ambiguous')
            result=serialized[offsets[0]-12:offsets[0]+4];method='native-in-memory-serialization'
        effect,param,xp,marker=struct.unpack('<IIII',result)
        require(marker==MARK,f'native held-XP diagnostic did not return: {effect},{param},{xp},{marker:#x}')
        p=EFFECTS[origin];percent=EFFECTS[GG_ID].percent if item==DIAG_ALIAS else p.percent
        expected=base_xp*percent//100 if item else base_xp
        require((effect,param,xp)==(p.native_effect if item else 0,p.native_parameter if item else 0,expected),'native held-XP result differs')
        return {'origin':origin,'slot':item,'hold_effect':effect,'hold_parameter':param,'base_xp':base_xp,'native_xp':xp,'arithmetic_original':item!=DIAG_ALIAS,'diagnostic_source_specific_adapter':item==DIAG_ALIAS,'foreign_candidate':foreign_source is not None,'candidate_sha256':candidate_sha,'read_method':method,'native_save_written':False}
    finally:
        if mounted:lib.retro_unload_game()
        lib.retro_deinit()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',type=Path);p.add_argument('ghost',type=Path);p.add_argument('rr',type=Path)
    args=p.parse_args()
    results=[]
    for origin,path in ((GG_ID,args.ghost),(RR_ID,args.rr)):
        rom=path.read_bytes()
        for item in (0,ITEM_SLOT):
            for xp in (101,257):
                results.append(run_probe(args.core,rom,origin,item,xp))
    ghost=args.ghost.read_bytes();rr=args.rr.read_bytes()
    for item in (0,ITEM_SLOT,DIAG_ALIAS):
        for xp in (101,257):results.append(run_probe(args.core,rr,RR_ID,item,xp,foreign_source=ghost))
    require(len({r['candidate_sha256'] for r in results if r['foreign_candidate']})==1,'different alias candidates used')
    print(json.dumps({'schema':'xgba-native-held-xp-proof-v1','effects':[asdict(p) for p in EFFECTS.values()],
          'native_divider_sha256':DIVIDE_SHA,'rows':results,'runtime_enabled':False,
          'scope':'isolated-stock-routine-diagnostic; RR stock branch is dormant in active gameplay',
          'active_rr_battle_evidence':'xgba_rr_active_held_xp_battle_proof.json'},indent=2))

if __name__=='__main__':main()
