/*
 * Three-world opt-in runtime: one reused foreign room buffer; neither
 * source's original numeric map IDs are used as global destination IDs.
 * Use after the authenticated page API, only in the disposable adapter.
 */
#include "script.h"
#include "event_data.h"
#ifdef XGBA_IMPORTED_TRAINERS
#include "constants/flags.h"
#include "constants/opponents.h"
#include "battle_setup.h"
#ifdef XGBA_MIXED_KIM
#include "battle.h"
#include "data.h"
#include "event_object_movement.h"
#include "constants/event_objects.h"
#endif
#endif
#include "XGBA_HNS_NPC_HEADER"

static void InitBackupMapLayoutData(const u16 *map, u16 width, u16 height);
extern u16 gObjectEventPic_RocketM[];
static EWRAM_DATA u16 sWorldBorder[4]={0};
static EWRAM_DATA u16 sWorldLayers[512u*12u]={0};
static EWRAM_DATA u16 sWorldColours[208]={0};
static EWRAM_DATA ALIGNED(4) u8 sWorldHnsEvent[256]={0};
static EWRAM_DATA ALIGNED(4) u8 sWorldTreDialogue[384]={0};
static EWRAM_DATA ALIGNED(4) u8 sWorldTreTextCall[3][9]={{0}};
static EWRAM_DATA u8 sWorld=0;
static EWRAM_DATA u8 sWorldGroup=0;
static EWRAM_DATA u8 sWorldMap=0;
static EWRAM_DATA u8 sPendingWorld=0;
static EWRAM_DATA u8 sPendingGroup=0;
static EWRAM_DATA u8 sPendingMap=0;
enum { XGBA_LOAD_NONE, XGBA_LOAD_DESTINATION, XGBA_LOAD_SOURCE, XGBA_LOAD_COLD, XGBA_LOAD_COLD_FALLBACK };
static EWRAM_DATA struct {
    struct WarpData source;
    u8 mode, failed, world, recoveryReadOnly;
} sWorldLoad={0};

bool8 XgbaThreeWorldLoadPending(void) { return sWorldLoad.mode!=XGBA_LOAD_NONE; }
bool8 XgbaThreeWorldColdLoadPending(void) { return sWorldLoad.mode==XGBA_LOAD_COLD; }
bool8 XgbaThreeWorldColdReadOnly(void) { return sWorldLoad.recoveryReadOnly; }
bool8 XgbaThreeWorldColdFallbackPending(void) { return sWorldLoad.mode==XGBA_LOAD_COLD_FALLBACK; }
bool8 XgbaThreeWorldLoadFailed(void) { return sWorldLoad.failed; }
bool8 XgbaThreeWorldNeedsForeignTiles(void)
{
    return XgbaThreeWorldLoadPending() && !XgbaThreeWorldColdFallbackPending();
}

void XgbaThreeWorldNoteLoadFailure(void)
{
    if (XgbaThreeWorldNeedsForeignTiles())
        sWorldLoad.failed=TRUE;
}
bool8 XgbaThreeWorldCommitInitialLoad(void)
{
    if (!XgbaThreeWorldLoadPending() || sWorldLoad.failed)
        return FALSE;
    sWorldLoad.mode=XGBA_LOAD_NONE;
    return TRUE;
}

EWRAM_DATA volatile u32 gXgbaGoldenrodNpcWitness[2]={0,0};

void XgbaThreeWorldObserveParty(void)
{
    const u8 count=gPlayerPartyCount;
    const u8 *party=(const u8 *)gPlayerParty;
    u32 hash=2166136261u;
    if (!count || count > PARTY_SIZE || party==NULL) return;
    for (u32 i=0;i<(u32)count*sizeof(struct Pokemon);i++)
        hash=(hash^party[i])*16777619u;
    gXgbaGoldenrodNpcWitness[1]=hash;
}

static bool8 TreRead(const char *id, void *dst, u32 size)
{
    const u8 *page;
    if (XgbaExpansionPageAcquire(id,size)!=size)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    page=XgbaExpansionPageData();
    if (page && dst) CpuCopy16(page,dst,size);
    XgbaExpansionPageRelease();
    return page!=NULL;
}

#ifdef XGBA_IMPORTED_TRAINERS
#include "XGBA_IMPORTED_TRAINER_HEADER"
#endif

struct XgbaRoomPages {
    const char *grid,*border,*layers,*palette,*primary,*secondary;
    u16 cells,metatiles;
};

static const struct XgbaRoomPages sRoomPages[] = {
    {0},
    {"tre.burned.map.00","tre.burned.border.00","tre.burned.layers.00","tre.burned.palette.00",
     "tre.burned.primary.00","tre.burned.secondary.00",342u,64u},
#ifdef XGBA_ROUTE35_FIXTURE
    {"hns.goldenrod.grid.00","hns.goldenrod.border.00","hns.johto_outdoor.layers.00","hns.johto_outdoor.palette.00",
     "hns.johto_outdoor.primary.00","hns.johto_outdoor.secondary.00",2668u,476u},
    {"hns.route35gate.grid.00","hns.route35gate.border.00","hns.route35gate.layers.00","hns.route35gate.palette.00",
     "hns.route35gate.primary.00","hns.route35gate.secondary.00",180u,42u},
    {"hns.route35.grid.00","hns.route35.border.00","hns.johto_outdoor.layers.00","hns.johto_outdoor.palette.00",
     "hns.johto_outdoor.primary.00","hns.johto_outdoor.secondary.00",1960u,476u},
#else
    {"hns.goldenrod.grid.00","hns.goldenrod.border.00","hns.goldenrod.layers.00","hns.goldenrod.palette.00",
     "hns.goldenrod.primary.00","hns.goldenrod.secondary.00",2668u,512u},
#endif
};

static bool8 XgbaThreeWorldGrid(u8 world, u16 width, u16 height)
{
    const struct XgbaRoomPages *p;
    bool8 ok = FALSE;
    if (!world || world>=ARRAY_COUNT(sRoomPages)) return FALSE;
    p=sRoomPages+world;
    if (XgbaExpansionPageAcquire(p->grid,p->cells*2u)==p->cells*2u)
    {
        const u16 *grid = (const u16 *)XgbaExpansionPageData();
        if (grid)
        {
            u32 i;
            for (i=0;i<p->cells;i++)
                if ((grid[i]&0x3ffu)>=p->metatiles) break;
            ok=i==p->cells;
            if (ok && width && height)
            {
                ok=(u32)width*height==p->cells;
                if (ok) InitBackupMapLayoutData(grid,width,height);
            }
        }
    }
    XgbaExpansionPageRelease();
    return ok;
}

static void XgbaThreeWorldLoadGrid(u16 width, u16 height)
{
    if (sWorld && !XgbaThreeWorldGrid(sWorld,width,height))
    {
        XgbaThreeWorldNoteLoadFailure();
        sWorld=0;
    }
}

static bool8 XgbaThreeWorldRoomResources(u8 world,bool8 preflight)
{
    const struct XgbaRoomPages *p;
    if (!world || world>=ARRAY_COUNT(sRoomPages)) return FALSE;
    p=sRoomPages+world;
    return XgbaThreeWorldGrid(world,0,0)
        && TreRead(p->border,preflight?NULL:sWorldBorder,sizeof(sWorldBorder))
        && TreRead(p->layers,preflight?NULL:sWorldLayers,world==1u?64u*24u:512u*24u)
        && TreRead(p->palette,preflight?NULL:sWorldColours,sizeof(sWorldColours))
        && TreRead(p->primary,NULL,16384u)
        && TreRead(p->secondary,NULL,16384u);
}

static bool8 XgbaThreeWorldActivate(u8 world,u8 group,u8 number)
{
    const bool8 gold=world==2u;
    u32 i,limit;
    sWorld=0;
    if (!XgbaThreeWorldRoomResources(world,FALSE))
        return FALSE;
    limit=sRoomPages[world].metatiles;
    for (i=0;i<4u;i++)
        if ((sWorldBorder[i]&0x3ffu)>=limit) return FALSE;
    for (i=0;i<limit*12u;i++)
        if ((sWorldLayers[i]>>12)>=13u) return FALSE;
    if (gold && (!TreRead("hns.goldenrod.event.00",sWorldHnsEvent,256) ||
           !XgbaHnsRelocateNpc(sWorldHnsEvent,256,(u32)(sWorldHnsEvent+41))))
        return FALSE;
    if (world==1u)
    {
        if (!TreRead("tre.burned.dialogue.00",sWorldTreDialogue,384u)) return FALSE;
        for (i=0;i<3u;i++)
        {
            u32 off=128u*i, pos=off;
            u32 text=(u32)(sWorldTreDialogue+off);
            while (pos<off+128u && sWorldTreDialogue[pos]!=0xffu) ++pos;
            if (pos==off || pos==off+128u) return FALSE;
            sWorldTreTextCall[i][0]=0x0fu; /* loadword 0, <authenticated EWRAM> */
            sWorldTreTextCall[i][1]=0u;
            for (u32 b=0;b<4u;b++) sWorldTreTextCall[i][2u+b]=(u8)(text>>(8u*b));
            sWorldTreTextCall[i][6]=9u; /* callstd */
            sWorldTreTextCall[i][7]=i==1u?4u:2u; /* original command types */
            sWorldTreTextCall[i][8]=3u; /* return to the bounded native gift wrapper */
        }
    }
#ifdef XGBA_IMPORTED_TRAINERS
    if (!XgbaImportedTrainerLoad(world,FALSE))
        return FALSE;
#endif
    if (world<=2u && !TreRead(gold?"hns.goldenrod.npc.00":"tre.burned.npc.00",gObjectEventPic_RocketM,2336u))
        return FALSE;
    sWorldGroup=group;
    sWorldMap=number;
    sWorld=world;
    return TRUE;
}

bool8 XgbaThreeWorldQueue(u8 world,u8 group,u8 number)
{
    sPendingWorld=0u;
    if (!XgbaThreeWorldRoomResources(world,TRUE) ||
        (world==1u && (!TreRead("tre.burned.npc.00",NULL,2336u) ||
                      !TreRead("tre.burned.dialogue.00",NULL,384u))) ||
        (world==2u && (!TreRead("hns.goldenrod.npc.00",NULL,2336u) ||
                      !TreRead("hns.goldenrod.event.00",NULL,256u))))
        return FALSE;
#ifdef XGBA_IMPORTED_TRAINERS
    if (!XgbaImportedTrainerLoad(world,TRUE))
        return FALSE;
#endif
    sPendingWorld=world;
    sPendingGroup=group;
    sPendingMap=number;
    return TRUE;
}

#ifdef XGBA_ROUTE35_FIXTURE
void XgbaThreeWorldQueueCrossing(struct ScriptContext *ctx)
{
    const u16 world=gSpecialVar_0x8000;
    u16 map;
    (void)ctx;
    gSpecialVar_Result=FALSE;
    if (sWorld==3u && world==2u)
        map=MAP_XGBA_GOLDENROD;
    else if ((sWorld==2u || sWorld==4u) && world==3u)
        map=MAP_XGBA_ROUTE35_GATE;
    else if (sWorld==3u && world==4u)
        map=MAP_XGBA_ROUTE35;
    else
        return;
    if (gSaveBlock1Ptr->location.mapGroup==sWorldGroup &&
        gSaveBlock1Ptr->location.mapNum==sWorldMap)
        gSpecialVar_Result=XgbaThreeWorldQueue(world,MAP_GROUP(map),MAP_NUM(map));
}
#endif

/* Consume the authenticated queue before changing the native destination.
 * BindDestination still handles direct initialization/Continue, but normal
 * field warps cannot publish a donor shell after a failed activation. */
bool8 XgbaThreeWorldPrepareWarp(s8 group,s8 number,bool8 *sourceReady)
{
    const u8 world=sPendingWorld;
    *sourceReady=TRUE;
    if (!world || group<0 || number<0 || group!=sPendingGroup || number!=sPendingMap)
        return TRUE;
    sPendingWorld=0u;
    sWorldLoad.source=gSaveBlock1Ptr->location;
    sWorldLoad.source.warpId=WARP_ID_NONE;
    sWorldLoad.source.x=gSaveBlock1Ptr->pos.x;
    sWorldLoad.source.y=gSaveBlock1Ptr->pos.y;
    *sourceReady=sWorldLoad.source.mapGroup>=0 && sWorldLoad.source.mapNum>=0
        && sWorldLoad.source.x>=0 && sWorldLoad.source.y>=0;
    const u8 origin=(*sourceReady && sWorldGroup==sWorldLoad.source.mapGroup
        && sWorldMap==sWorldLoad.source.mapNum)?sWorld:0u;
    sWorldLoad.world=origin;
    sWorldLoad.failed=FALSE;
    sWorldLoad.mode=XGBA_LOAD_NONE;
    if (XgbaThreeWorldActivate(world,group,number))
    {
        sWorldLoad.mode=XGBA_LOAD_DESTINATION;
        return TRUE;
    }
    if (origin)
    {
        *sourceReady=XgbaThreeWorldActivate(origin,sWorldLoad.source.mapGroup,sWorldLoad.source.mapNum);
        if (*sourceReady)
            sWorldLoad.mode=XGBA_LOAD_SOURCE;
    }
    return FALSE;
}

bool8 XgbaThreeWorldRecoverInitialLoad(struct WarpData *warp)
{
    if (!sWorldLoad.failed || !XgbaThreeWorldLoadPending())
        return FALSE;

    const bool8 fromDestination=sWorldLoad.mode==XGBA_LOAD_DESTINATION;
    const bool8 cold=XgbaThreeWorldColdLoadPending();
    sWorldLoad.mode=cold?XGBA_LOAD_COLD_FALLBACK:XGBA_LOAD_NONE;
    if (cold)
        sWorldLoad.recoveryReadOnly=TRUE;
    sWorldLoad.failed=FALSE;
    sWorld=0;
    if (fromDestination && sWorldLoad.source.mapGroup>=0 && sWorldLoad.source.mapNum>=0
        && sWorldLoad.source.x>=0 && sWorldLoad.source.y>=0 && (!sWorldLoad.world ||
        XgbaThreeWorldActivate(sWorldLoad.world,sWorldLoad.source.mapGroup,sWorldLoad.source.mapNum)))
    {
        if (sWorldLoad.world)
            sWorldLoad.mode=XGBA_LOAD_SOURCE;
        *warp=sWorldLoad.source;
    }
    else
        *warp=(struct WarpData){ .mapGroup=MAP_GROUP(MAP_LITTLEROOT_TOWN),
            .mapNum=MAP_NUM(MAP_LITTLEROOT_TOWN), .warpId=WARP_ID_NONE, .x=11, .y=8 };
    return TRUE;
}

void XgbaThreeWorldBindDestination(u8 group,u8 number)
{
    u8 world=sPendingWorld;
    if (world && group==sPendingGroup && number==sPendingMap)
    {
        sPendingWorld=0u;
        XgbaThreeWorldActivate(world,group,number);
    }
    else if (sWorldGroup!=group || sWorldMap!=number)
        sWorld=0u;
}

const u16 *XgbaTreRoomBgWords(u8 group,u8 number,u16 metatile)
{
    if (!sWorld || group!=sWorldGroup || number!=sWorldMap ||
            metatile>=sRoomPages[sWorld].metatiles) return NULL;
    return sWorldLayers+metatile*12u;
}
static bool8 XgbaThreeWorldLoaded(void) { return sWorld != 0; }
/* Native shell callbacks must not overwrite the active donor's tile pages. */
bool8 XgbaThreeWorldOwnsTileBanks(void)
{
    return sWorld && gSaveBlock1Ptr->location.mapGroup==sWorldGroup &&
        gSaveBlock1Ptr->location.mapNum==sWorldMap;
}

const u16 *XgbaTreRoomBorder(void) { return sWorld?sWorldBorder:NULL; }
const u16 *XgbaTreRoomPalette(void) { return sWorld?sWorldColours:NULL; }

void XgbaGoldenrodOriginalEvent(struct ScriptContext *ctx)
{
    if (sWorld!=2 || gSaveBlock1Ptr->location.mapGroup!=sWorldGroup ||
        gSaveBlock1Ptr->location.mapNum!=sWorldMap || gSpecialVar_LastTalked!=1u)
        return;
    gXgbaGoldenrodNpcWitness[0]++;
    ScriptJump(ctx,sWorldHnsEvent+XGBA_HNS_HEADER);
}

static void XgbaTreOriginalText(struct ScriptContext *ctx,u32 part)
{
    if (sWorld==1 && gSaveBlock1Ptr->location.mapGroup==sWorldGroup &&
        gSaveBlock1Ptr->location.mapNum==sWorldMap && gSpecialVar_LastTalked==1u)
        ScriptCall(ctx,sWorldTreTextCall[part]);
}
void XgbaTreOriginalIntro(struct ScriptContext *ctx) { XgbaTreOriginalText(ctx,0u); }
void XgbaTreOriginalGift(struct ScriptContext *ctx) { XgbaTreOriginalText(ctx,1u); }
void XgbaTreOriginalRepeat(struct ScriptContext *ctx) { XgbaTreOriginalText(ctx,2u); }
