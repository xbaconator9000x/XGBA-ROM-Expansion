"""Read-only recovery for Continue in an automatically spilled authored room."""
from xgba_expansion_source_adapter import _one

BODY=r'''
extern bool8 XgbaAutoGridAvailable(const struct MapHeader *header);
extern bool8 XgbaAutoSavedGridFailed(void);
static const u8 sXgbaAutoRecoveryNotice[] = _("Map pack unavailable.\nYour save is unchanged.\pRestore the pack and restart.");

static void Task_XgbaAutoColdRecovery(u8 taskId)
{
    LockPlayerFieldControls();
    if (!gPaletteFade.active && IsFieldMessageBoxHidden())
        ShowFieldMessage(sXgbaAutoRecoveryNotice);
}

static void FieldCB_XgbaAutoColdRecovery(void)
{
    LockPlayerFieldControls();
    FieldCB_WarpExitFadeFromBlack();
    CreateTask(Task_XgbaAutoColdRecovery, 0);
}

static void XgbaAutoColdRecovery(void)
{
    /* Change only RAM after auth failure: keep recoverable Flash intact. */
    gFlashMemoryPresent = FALSE;
    SetWarpDestination(MAP_GROUP(MAP_LITTLEROOT_TOWN), MAP_NUM(MAP_LITTLEROOT_TOWN), WARP_ID_NONE, 7, 17);
    WarpIntoMap();
    SetMainCallback1(NULL);
    gFieldCallback = FieldCB_XgbaAutoColdRecovery;
    SetMainCallback2(CB2_LoadMap);
}
'''

def patch_cold_continue(field, world):
    sig='static bool8 XgbaAutoIsSpill(const struct MapLayout *layout);'
    field=_one(field,sig,sig+'\nstatic bool8 sXgbaAutoSavedGridFailed;\nbool8 XgbaAutoSavedGridFailed(void) { return sXgbaAutoSavedGridFailed; }','load probe')
    line='        bool8 xgbaMapUsed = XgbaExpansionTryMapCopy(mapLayout);'
    field=_one(field,line,line+'\n        sXgbaAutoSavedGridFailed = XgbaAutoIsSpill(mapLayout) && !xgbaMapUsed;','load witness')
    line='    InitMapLayoutData(&gMapHeader);\n    InitSecretBaseAppearance(FALSE);'
    field=_one(field,line,line.replace('    InitSecretBaseAppearance','    if (sXgbaAutoSavedGridFailed)\n        return;\n    InitSecretBaseAppearance'),'saved grid')
    world=_one(world,'#include "global.h"','#include "global.h"\n#include "constants/maps.h"','recovery anchor')
    sig='void CB2_ContinueSavedGame(void)\n'
    world=_one(world,sig,BODY+sig,'continue hook')
    line='    LoadSaveblockMapHeader();'
    world=_one(world,line,'''    if (!XgbaAutoGridAvailable(Overworld_GetMapHeaderByGroupAndId(gSaveBlock1Ptr->location.mapGroup, gSaveBlock1Ptr->location.mapNum))
     || (UseContinueGameWarp() && !XgbaAutoGridAvailable(Overworld_GetMapHeaderByGroupAndId(gSaveBlock1Ptr->continueGameWarp.mapGroup, gSaveBlock1Ptr->continueGameWarp.mapNum))))
    {
        XgbaAutoColdRecovery();
        return;
    }
'''+line,'preflight')
    line='        InitMapFromSavedGame();'
    world=_one(world,line,'''    {
        InitMapFromSavedGame();
        if (XgbaAutoSavedGridFailed())
        {
            XgbaAutoColdRecovery();
            return;
        }
    }''','postflight')
    return field,world
