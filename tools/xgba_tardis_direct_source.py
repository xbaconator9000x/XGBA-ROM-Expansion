"""Upgrade installed reviewed EE/FireRed return objects to all-destination menus.

Apply after the corresponding pinned object installer (and before build).
Existing old pinned binary witnesses remain reproducible without this opt-in
upgrade. This source generator is equivalent to the separately verified binary
native menu proof, not itself a claim of a newly compiled source ROM.
"""
import argparse,subprocess
from pathlib import Path
from xgba_tardis_direct_routes import choices
from xgba_tardis_firered_source import PIN as FR_PIN,C_SOURCE,SCRIPT
from xgba_tardis_emerald_source import PIN as EE_PIN

def native_request(current):
    return f'''#include "global.h"
#include "event_data.h"
#define XGBA_REG(n) (*(volatile u32 *)(0x04ff8040u + (n)))
void XgbaTardisReturnRequest(void)
{{
    u32 target = gSpecialVar_0x8000;
    gSpecialVar_Result = 0;
    if (target < 1 || target > 7 || target == {current})
        return;
    if (XGBA_REG(0) != 0x54415244u || XGBA_REG(4) != 1 || !(XGBA_REG(8) & (1u << target)))
        return;
    XGBA_REG(12) = target;
    XGBA_REG(16) = 1;
    gSpecialVar_Result = XGBA_REG(20) == 1;
}}
'''
def script(current,town):
    route=choices(current);s=f'\n@ Direct all-destination TARDIS menu.\n{town}_EventScript_XgbaTardis::\n\tlock\n\tmsgbox XgbaTardisDirectIntro, MSGBOX_DEFAULT\n\tclosemessage\n'
    if current==2:
        opts=', '.join(f'XgbaTardisDirectRoute{i}' for i,_ in route)
        s+=f'\tdynmultichoice 0, 0, FALSE, 6, 0, DYN_MULTICHOICE_CB_NONE, {opts}, XgbaTardisDirectCancel\n'
    else:s+='\tmultichoice 0, 0, MULTICHOICE_XGBA_TARDIS, FALSE\n'
    for idx,(i,_) in enumerate(route):s+=f'\tgoto_if_eq VAR_RESULT, {idx}, XgbaTardisDirectChoose{i}\n'
    s+='\tgoto XgbaTardisDirectExit\n'
    for i,_ in route:s+=f'XgbaTardisDirectChoose{i}::\n\tsetvar VAR_0x8000, {i}\n\tgoto XgbaTardisDirectConfirm\n'
    s+='''XgbaTardisDirectConfirm::
\tmsgbox XgbaTardisDirectConfirmText, MSGBOX_YESNO
\tgoto_if_eq VAR_RESULT, YES, XgbaTardisDirectRequest
\tgoto XgbaTardisDirectExit
XgbaTardisDirectRequest::
\tclosemessage
\tcallnative XgbaTardisReturnRequest
\tgoto_if_eq VAR_RESULT, 0, XgbaTardisDirectUnavailable
\tmsgbox XgbaTardisDirectReady, MSGBOX_DEFAULT
\tgoto XgbaTardisDirectExit
XgbaTardisDirectUnavailable::
\tmsgbox XgbaTardisDirectUnavailableText, MSGBOX_DEFAULT
XgbaTardisDirectExit::
\tclosemessage
\trelease
\tend
XgbaTardisDirectIntro:
\t.string "The phonebox hums...\\p"
\t.string "Where would you like to go?$"
XgbaTardisDirectConfirmText:
\t.string "Travel to this world?$"
XgbaTardisDirectReady:
\t.string "The phonebox hums...$"
XgbaTardisDirectUnavailableText:
\t.string "This destination is not ready.\\n"
\t.string "Your adventure is safe.$"
'''
    if current==2:
        for i,label in route:s+=f'XgbaTardisDirectRoute{i}:\n\t.string "{label}$"\n'
        s+='XgbaTardisDirectCancel:\n\t.string "Cancel$"\n'
    return s
def apply(root,current):
    if current not in (1,2):raise ValueError('Only reviewed source installers')
    root=Path(root);pin=FR_PIN if current==1 else EE_PIN;town='PalletTown' if current==1 else 'LittlerootTown'
    if subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()!=pin:raise ValueError('Wrong source pin')
    changes={}
    def replace(path,old,new):
        d=changes.get(path,(root/path).read_text())
        if d.count(old)!=1:raise ValueError('Source anchor drift in '+path)
        changes[path]=d.replace(old,new)
    # All anchors checked before any edit is written.
    replace(f'data/maps/{town}/scripts.inc',SCRIPT.replace('PalletTown',town),script(current,town))
    replace('src/xgba_tardis_return.c',C_SOURCE,native_request(current))
    if current==1:
        replace('include/constants/menu.h','#define MULTICHOICE_TRAINER_TOWER_MODE                         64','#define MULTICHOICE_TRAINER_TOWER_MODE                         64\n#define MULTICHOICE_XGBA_TARDIS                                65')
        declarations=''.join(f'static const u8 sXgbaDirect{i}[] = _("{label}");\n' for i,label in choices(1))+'static const u8 sXgbaDirectCancel[] = _("Cancel");\n'
        declarations+='static const struct MenuAction sMultichoiceList_XgbaTardis[] = {\n'+''.join(f'    {{sXgbaDirect{i}}},\n' for i,_ in choices(1))+'    {sXgbaDirectCancel}\n};\n'
        anchor='static const struct MultichoiceListStruct sMultichoiceLists[] = {'
        replace('src/script_menu.c',anchor,declarations+'\n'+anchor)
        anchor='    [MULTICHOICE_TRAINER_TOWER_MODE]                         = MULTICHOICE(sMultichoiceList_TrainerTowerMode),'
        replace('src/script_menu.c',anchor,anchor+'\n    [MULTICHOICE_XGBA_TARDIS]                               = MULTICHOICE(sMultichoiceList_XgbaTardis),')
    for path,data in changes.items():(root/path).write_text(data)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('current',type=int,choices=(1,2));a=p.parse_args();apply(a.root,a.current)
