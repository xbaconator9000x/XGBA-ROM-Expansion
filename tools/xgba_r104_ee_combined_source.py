"""Build a private EE TARDIS and Ghost Rowlet source variant from exact approved inputs."""
import argparse,struct,subprocess
from pathlib import Path
from PIL import Image
from xgba_ee_foreign_rowlet import patch as rowlet,PIN,BASE_ROM
from xgba_tardis_emerald_source import apply as tardis
from xgba_tardis_direct_source import apply as direct
from xgba_tardis_ee_johto_avatar import HNS,ROWS
from xgba_tardis_orange_palette import MUTED_RAMP
from xgba_tardis_shared_potion import digest
OLD_TALL='aeb8682cfadacfdd9db9395a4140f6b75141e1bf8573b337a97e2cf39ce37dc1'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def rgb(x):return tuple((x>>(i*5)&31)*255//31 for i in range(3))
def rgb15(c):return sum((x>>3)<<(5*i) for i,x in enumerate(c))
def palette_file(path,p):
    path.write_text('JASC-PAL\n0100\n16\n'+''.join(' '.join(map(str,rgb(v)))+'\n' for v in p))
def art(raw,pal,w,h,frames=1):
    assert len(raw)==w*h*frames//2
    im=Image.new('P',(w*frames,h))
    im.putpalette([v for x in pal for v in rgb(x)]+[0]*720)
    for i in range(w*h*frames):
        f,k=divmod(i,w*h);t,j=divmod(k,64)
        x=f*w+t%(w//8)*8+j%8;y=t//(w//8)*8+j//8
        im.putpixel((x,y),(raw[i//2]>>(4*(i%2)))&15)
    return im
def apply(root,ghost,stock,tall,hns,base_sprite):
    root=Path(root);cmd=lambda *a:subprocess.check_output(['git','-C',str(root),*a])
    require(cmd('rev-parse','HEAD').decode().strip()==PIN and not cmd('status','--porcelain'),'exact pristine source required')
    require(digest(stock)==BASE_ROM and digest(tall)==OLD_TALL and digest(hns)==HNS,'exact source and approved art pins required')
    rowlet(root,ghost,stock)
    delta=cmd('diff','--binary')
    require(delta and not cmd('ls-files','--others','--exclude-standard'),'unexpected untracked Rowlet artifacts')
    subprocess.run(['git','-C',str(root),'apply','--reverse','-'],input=delta,check=True)
    require(not cmd('status','--porcelain'),'source restoration drift')
    tardis(root,base_sprite);direct(root,2)
    subprocess.run(['git','-C',str(root),'apply','-'],input=delta,check=True)
    # Directly retain the previously checked 64x64 native tile frame; apply
    # the approved muted orange palette mapping at native BGR555 precision.
    pal=struct.unpack_from('<16H',tall,0x49515c)
    ramp={rgb15(a):rgb15(b) for a,b in MUTED_RAMP.items()}
    new=tuple(ramp.get(c,c) for c in pal)
    im=art(tall[0x49517c:0x49597c],new,64,64)
    require(im.getbbox()==(23,28,41,64),'reviewed tall frame geometry drift')
    im.save(root/'graphics/object_events/pics/misc/xgba_tardis.png',transparency=0,bits=4)
    palette_file(root/'graphics/object_events/palettes/xgba_tardis.pal',new)
    f=root/'src/data/object_events/object_event_graphics_info.h';s=f.read_text()
    start=s.index('const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_XgbaTardis = {');end=s.index('\n};',start)
    t=s[start:end].replace('.size = 512','.size = 2048').replace('.width = 32','.width = 64').replace('.height = 32','.height = 64').replace('gObjectEventBaseOam_32x32','gObjectEventBaseOam_64x64').replace('sOamTables_32x32','sOamTables_64x64').replace('.shadowSize = SHADOW_SIZE_S','.shadowSize = SHADOW_SIZE_NONE')
    require('SHADOW_SIZE_NONE' in t and '64x64' in t,'native geometry replacement failed')
    f.write_text(s[:start]+t+s[end:])
    f=root/'src/data/object_events/object_event_pic_tables.h';s=f.read_text();require(s.count('overworld_frame(gObjectEventPic_XgbaTardis, 4, 4, 0)')==1,'native frame anchor');f.write_text(s.replace('overworld_frame(gObjectEventPic_XgbaTardis, 4, 4, 0)','overworld_frame(gObjectEventPic_XgbaTardis, 8, 8, 0)'))
    # Preserve only the normal walking/running art and unique palette tag;
    # existing bikes, fishing, reflections and other costumes untouched.
    constants=root/'include/constants/event_objects.h';c=constants.read_text()
    gfx=root/'src/data/object_events/object_event_graphics.h';g=gfx.read_text()
    info=root/'src/data/object_events/object_event_graphics_info.h';s=info.read_text()
    move=root/'src/event_object_movement.c';m=move.read_text()
    for i,(walk,run,p,desc,frame,oldart,old,newtag) in enumerate(ROWS):
        native=('Brendan','May')[i];who=('Gold','Kris')[i];tag='OBJ_EVENT_PAL_TAG_XGBA_'+who.upper()
        require(f'0x{newtag:04X}' not in c and f'0x{newtag:04x}' not in c,'avatar tag collision')
        c+=f'\n#define {tag} 0x{newtag:04X}\n'
        pal=struct.unpack_from('<16H',hns,p)
        for off,n in ((walk,'walking'),(run,'running')):
            im=art(hns[off:off+9*256],pal,16,32,9)
            im.save(root/f'graphics/object_events/pics/people/{native.lower()}/{n}.png',transparency=0,bits=4)
        pf=f'xgba_{who.lower()}'
        palette_file(root/f'graphics/object_events/palettes/{pf}.pal',pal)
        g+=f'\nconst u16 gObjectEventPal_Xgba{who}[] = INCGFX_U16("graphics/object_events/palettes/{pf}.pal", ".gbapal");\n'
        a=s.index(f'const struct ObjectEventGraphicsInfo gObjectEventGraphicsInfo_{native}Normal = {{');b=s.index('\n};',a)
        prev=f'.paletteTag = OBJ_EVENT_PAL_TAG_{native.upper()},'
        require(s[a:b].count(prev)==1,'native avatar info anchor')
        s=s[:a]+s[a:b].replace(prev,f'.paletteTag = {tag},')+s[b:]
        anchor=f'    {{gObjectEventPal_{native},'
        require(m.count(anchor)==1,'native avatar palette anchor')
        m=m.replace(anchor,f'    {{gObjectEventPal_Xgba{who}, {tag}}},\n'+anchor)
    constants.write_text(c);gfx.write_text(g);info.write_text(s);move.write_text(m)
    f=root/'data/maps/LittlerootTown/scripts.inc';f.write_text(f.read_text().replace('Home: Johto','Present: Johto'))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','ghost','stock','tall','hns','base_sprite'):p.add_argument(n,type=Path)
    a=p.parse_args();apply(a.source,a.ghost.read_bytes(),a.stock.read_bytes(),a.tall.read_bytes(),a.hns.read_bytes(),a.base_sprite)
