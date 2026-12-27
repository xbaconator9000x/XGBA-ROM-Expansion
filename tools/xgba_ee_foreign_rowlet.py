"""Apply a distinct Ghost Rowlet/Startle binding to exact EE source.
Only original donor pages are emitted to the private working checkout."""
import argparse
import subprocess
import struct
import tempfile
from pathlib import Path
from xgba_hns_foreign_rowlet import pages
from xgba_foreign_ghost_rowlet_pages import PREFIX, digest, check
from xgba_foreign_rr_battle_diagnostic import literal_lz

PIN='79dd436920845ebc145577649de624f65298c209'
BASE_ROM='3ffb4c299ee30996c2e7fac47310e3c01cea3e18c532ce5e193504a0bf4c60fd'

def patch(root, ghost, ee):
    check(subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'], text=True).strip()==PIN,'source pin drift')
    check(digest(ee)==BASE_ROM,'exact EE palette source required')
    check(subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip()=='','pristine source required')
    p=pages(ghost)
    def raw(k):return p[PREFIX+k]
    stats=raw('base-stats.raw')
    check(stats[:8]==bytes((45,49,49,45,65,65,12,7)) and stats[22:24]==bytes((65,83)),'Ghost native stats drift')
    check(raw('move.0021.raw')[:5]==bytes((0,40,7,95,35)),'Ghost Startle drift')
    check(raw('move.002d.raw')[:5]==bytes((18,0,0,100,40)),'Ghost Growl drift')
    updates={}
    def replace(path,old,new):
        a=updates.get(path,(root/path).read_text())
        check(a.count(old)==1,'source anchor drift: '+path)
        updates[path]=a.replace(old,new)
    replace('include/constants/species.h','    SPECIES_CUSTOM_END,','    SPECIES_XGBA_GHOST_ROWLET,\n    SPECIES_CUSTOM_END,')
    replace('include/constants/moves.h','    MOVES_COUNT = MOVES_COUNT_GEN9,','    MOVE_XGBA_STARTLE = MOVES_COUNT_GEN9,\n    MOVES_COUNT,')
    # The normal move index is new; existing ordinary move IDs stay unchanged.
    move='''    [MOVE_XGBA_STARTLE] =
    {
        .name = COMPOUND_STRING("Startle"),
        .description = COMPOUND_STRING("A ghostly physical attack."),
        .power = 40,
        .effect = EFFECT_HIT,
        .type = TYPE_GHOST,
        .accuracy = 95,
        .pp = 35,
        .target = TARGET_SELECTED,
        .priority = 0,
        .category = DAMAGE_CATEGORY_PHYSICAL,
        .makesContact = TRUE,
        .contestEffect = CONTEST_EFFECT_HIGHLY_APPEALING,
        .contestCategory = CONTEST_CATEGORY_TOUGH,
        .battleAnimScript = gBattleAnimMove_Tackle,
    },

'''
    replace('src/data/moves_info.h','    [MOVE_TACKLE] =',move+'    [MOVE_TACKLE] =')
    pal=ee[0x5ade04+32:0x5ade04+64]
    def rgb(v):return v&31,(v>>5)&31,(v>>10)&31
    a=struct.unpack('<16H',raw('icon.palette'));b=struct.unpack('<16H',pal)
    mapping={0:0}
    for i in range(1,16):mapping[i]=min(range(1,16),key=lambda j:sum((x-y)**2 for x,y in zip(rgb(a[i]),rgb(b[j]))))
    icon=bytes(mapping[v&15]|mapping[v>>4]<<4 for v in raw('icon.tiles'))
    # Match the native EE picture geometry (front two 64x64 frames, back one).
    # Duplicate identical authentic frame where native animation expects two.
    def arr(name,data,width):
        data=data.ljust((len(data)+width-1)//width*width,b'\0')
        typ={1:'u8',2:'u16',4:'u32'}[width]
        return 'static const '+typ+' '+name+'[] __attribute__((aligned(4))) = { '+','.join(hex(int.from_bytes(data[i:i+width],'little')) for i in range(0,len(data),width))+' };\n'
    def smol(data):
        with tempfile.TemporaryDirectory() as d:
            i=Path(d)/'raw.4bpp';o=Path(d)/'raw.smol';i.write_bytes(data)
            exe=root/'tools/compresSmol/compresSmol'
            subprocess.run([str(exe),'-w',str(i),str(o)],check=True,stdout=subprocess.DEVNULL)
            encoded=o.read_bytes()
            subprocess.run([str(exe),'-d',str(o),str(i)],check=True,stdout=subprocess.DEVNULL)
            check(i.read_bytes()==data,'Smol round-trip mismatch')
            return encoded
    arrays=arr('sXgbaGhostFront',smol(raw('front.tiles')*2),4)+arr('sXgbaGhostBack',smol(raw('back.tiles')),4)
    arrays+=arr('sXgbaGhostNormal',raw('normal.palette'),2)+arr('sXgbaGhostShiny',raw('shiny.palette'),2)+arr('sXgbaGhostIcon',icon,1)
    arrays+='static const struct LevelUpMove sXgbaGhostLearnset[] = {{.move=MOVE_XGBA_STARTLE,.level=1},{.move=MOVE_GROWL,.level=1},{.move=LEVEL_UP_MOVE_END,.level=0}};\n'
    replace('src/data/pokemon/species_info.h','const struct SpeciesInfo gSpeciesInfo[] =',arrays+'const struct SpeciesInfo gSpeciesInfo[] =')
    species='''    [SPECIES_XGBA_GHOST_ROWLET] =
    {
        .baseHP=45, .baseAttack=49, .baseDefense=49, .baseSpeed=45,
        .baseSpAttack=65, .baseSpDefense=65,
        .types=MON_TYPES(TYPE_GRASS,TYPE_GHOST), .catchRate=%d,
        .genderRatio=%d, .eggCycles=%d, .friendship=%d,
        .growthRate=GROWTH_MEDIUM_SLOW,
        .eggGroups=MON_EGG_GROUPS(EGG_GROUP_FLYING),
        .abilities={ABILITY_OVERGROW,ABILITY_SCRAPPY,ABILITY_NONE},
        .speciesName=_("Rowlet"), .cryId=CRY_ROWLET,
        .natDexNum=NATIONAL_DEX_NONE, .categoryName=_("Ghost Quill"),
        .height=3, .weight=15, .description=gFallbackPokedexText,
        .pokemonScale=256, .trainerScale=256,
        .frontPic=sXgbaGhostFront,.frontPicSize=MON_COORDS_SIZE(56,56),.frontPicYOffset=7,
        .frontAnimFrames=sAnims_TwoFramePlaceHolder,.frontAnimId=ANIM_V_SQUISH_AND_BOUNCE,
        .backPic=sXgbaGhostBack,.backPicSize=MON_COORDS_SIZE(56,48),.backPicYOffset=0,
        .backAnimId=BACK_ANIM_NONE,.palette=sXgbaGhostNormal,.shinyPalette=sXgbaGhostShiny,
        .iconSprite=sXgbaGhostIcon,.iconPalIndex=1,
        .levelUpLearnset=sXgbaGhostLearnset,.teachableLearnset=sNoneTeachableLearnset,
        .eggMoveLearnset=sNoneEggMoveLearnset,
    },
'''%(stats[8],stats[16],stats[17],stats[18])
    replace('src/data/pokemon/species_info.h','const struct SpeciesInfo gSpeciesInfo[] =\n{\n    [SPECIES_NONE] =','const struct SpeciesInfo gSpeciesInfo[] =\n{\n'+species+'    [SPECIES_NONE] =')
    for name,contents in updates.items():(root/name).write_text(contents)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','ghost','ee'):ap.add_argument(arg,type=Path)
    a=ap.parse_args();patch(a.source,a.ghost.read_bytes(),a.ee.read_bytes())

