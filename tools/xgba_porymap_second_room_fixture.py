"""Add Wattle's distinct map/layout and reciprocal door to the regular project."""
import argparse,json,shutil,struct
from pathlib import Path
from xgba_porymap_fixture import LAB,MAP as CEDAR
from xgba_porymap_overflow_fixture import generate

MAP='XgbaWattleRoom'
ID='MAP_XGBA_WATTLE_ROOM'
LAYOUT='LAYOUT_XGBA_WATTLE_ROOM'
W,H=15,11

def author(src):
    def read(path):return json.loads((src/path).read_text())
    def write(path,obj):(src/path).write_text(json.dumps(obj,indent=2)+'\n')
    gp='data/maps/map_groups.json'; lp='data/layouts/layouts.json'
    groups=read(gp); layouts=read(lp)
    group=next(k for k in groups['group_order'] if CEDAR in groups[k])
    row=dict(next(x for x in layouts['layouts'] if x['name']==LAB+'_Layout'))
    tile=Path('data/layouts')/MAP; room=Path('data/maps')/MAP
    (src/tile).mkdir();(src/room).mkdir()
    shutil.copyfile(src/row['border_filepath'],src/tile/'border.bin')
    cells=[[0x3202]*W for y in range(H)]
    cells[0]=[0x0608]*W;cells[1]=[0x060a]*W
    for y in range(2,H-1):cells[y][0]=cells[y][-1]=0x0632
    for x,y in [(2,2),(4,2),(6,2),(8,2),(10,2),(12,2),(3,6),(10,7)]:
        for dy,values in enumerate(((0x062c,0x062d),(0x0634,0x0635),(0x323d,0x323e))):
            cells[y+dy][x:x+2]=values
    cells[-1]=[0x0632]*W;cells[-1][7]=0x0206
    (src/tile/'map.bin').write_bytes(struct.pack(f'<{W*H}H',*(v for row in cells for v in row)))
    row.update(id=LAYOUT,name=MAP+'_Layout',width=W,height=H,border_filepath=str(tile/'border.bin'),blockdata_filepath=str(tile/'map.bin'))
    layouts['layouts'].append(row);groups[group].append(MAP)
    template=read(Path('data/maps')/LAB/'map.json')
    template.update(id=ID,name=MAP,layout=LAYOUT,object_events=[],coord_events=[],bg_events=[],
        warp_events=[dict(x=7,y=H-1,elevation=0,dest_map='MAP_LITTLEROOT_TOWN',dest_warp_id='0')])
    write(room/'map.json',template)
    (src/room/'scripts.inc').write_text(f'{MAP}_MapScripts::\n\t.byte 0\n')
    ep=src/'data/event_scripts.s'
    old=f'\t.include "data/maps/{CEDAR}/scripts.inc"'
    text=ep.read_text()
    if text.count(old)!=1:raise ValueError('first room does not exist')
    ep.write_text(text.replace(old,old+f'\n\t.include "data/maps/{MAP}/scripts.inc"'))
    town='data/maps/LittlerootTown/map.json'; data=read(town)
    door=data['warp_events'][0]
    assert (door['x'],door['y'],door['dest_map'])==(14,8,'MAP_LITTLEROOT_TOWN_MAYS_HOUSE_1F')
    door.update(dest_map=ID,dest_warp_id='0')
    write(town,data);write(lp,layouts);write(gp,groups)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path);a=p.parse_args()
    generate(a.project,510);author(a.project)
