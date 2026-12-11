/*
 * Three-world opt-in runtime: one reused foreign room buffer; neither
 * source's original numeric map IDs are used as global destination IDs.
 * Use after the authenticated page API, only in the disposable adapter.
 */
#include "script.h"
#include "event_data.h"
#ifdef XGBA_SAJADI_FIXTURE
#include "constants/flags.h"
#include "constants/opponents.h"
#include "battle_setup.h"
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

#ifdef XGBA_SAJADI_FIXTURE
extern u16 gObjectEventPic_XgbaSajadi[];
EWRAM_DATA ALIGNED(4) u8 gXgbaSajadiText[256]={0};
EWRAM_DATA volatile u32 gXgbaSajadiWitness[2]={0,0};

bool8 XgbaSajadiPortrait(void *dest, u16 *palette)
{
    bool8 ok=FALSE;
    if (sWorld!=1u || gSaveBlock1Ptr->location.mapGroup!=sWorldGroup ||
        gSaveBlock1Ptr->location.mapNum!=sWorldMap) return FALSE;
    if (XgbaExpansionPageAcquire("tre.burned.sajadi.portrait.00",2080u)==2080u)
    {
        const u8 *page=XgbaExpansionPageData();
        if (page)
        {
            CpuCopy16(page,dest,2048u);
            CpuCopy16(page+2048u,palette,32u);
            ++gXgbaSajadiWitness[0];
            ok=TRUE;
        }
    }
    XgbaExpansionPageRelease();
    return ok;
}

bool8 XgbaSajadiUsesIndoorArena(void)
{
    return sWorld==1u && gSaveBlock1Ptr->location.mapGroup==sWorldGroup &&
        gSaveBlock1Ptr->location.mapNum==sWorldMap &&
        TRAINER_BATTLE_PARAM.opponentA==TRAINER_XGBA_SAJADI;
}

void XgbaSajadiStartBattle(struct ScriptContext *ctx)
{
    (void)ctx;
    gSpecialVar_Result=FALSE;
    if (sWorld!=1u || gSpecialVar_LastTalked!=2u ||
        gSaveBlock1Ptr->location.mapGroup!=sWorldGroup ||
        gSaveBlock1Ptr->location.mapNum!=sWorldMap ||
        FlagGet(TRAINER_FLAGS_START+TRAINER_XGBA_SAJADI))
        return;
    /* Refuse before waitstate or battle setup if the portrait cannot be
     * authenticated. Keep the single page lease available to the field. */
    if (!TreRead("tre.burned.sajadi.portrait.00",NULL,2080u))
        return;
    gSpecialVar_Result=TRUE;
    InitTrainerBattleParameter();
    TRAINER_BATTLE_PARAM.opponentA=TRAINER_XGBA_SAJADI;
    TRAINER_BATTLE_PARAM.objEventLocalIdA=2u;
    TRAINER_BATTLE_PARAM.defeatTextA=gXgbaSajadiText+128;
    BattleSetup_StartTrainerBattle();
}

void XgbaSajadiObserveDefeat(void)
{
    gXgbaSajadiWitness[1]=FlagGet(TRAINER_FLAGS_START+TRAINER_XGBA_SAJADI);
}
#endif

static bool8 XgbaThreeWorldGrid(bool8 gold, u16 width, u16 height)
{
    const char *id = gold ? "hns.goldenrod.grid.00" : "tre.burned.map.00";
    const u32 count = gold ? 2668u : 342u;
    const u32 limit = gold ? 512u : 64u;
    bool8 ok = FALSE;
    if (XgbaExpansionPageAcquire(id,count*2u)==count*2u)
    {
        const u16 *grid = (const u16 *)XgbaExpansionPageData();
        if (grid)
        {
            u32 i;
            for (i=0;i<count;i++)
                if ((grid[i]&0x3ffu)>=limit) break;
            ok=i==count;
            if (ok && width && height)
            {
                ok=(u32)width*height==count;
                if (ok) InitBackupMapLayoutData(grid,width,height);
            }
        }
    }
    XgbaExpansionPageRelease();
    return ok;
}

static void XgbaThreeWorldLoadGrid(u16 width, u16 height)
{
    if (sWorld && !XgbaThreeWorldGrid(sWorld==2u,width,height))
        sWorld=0;
}

static bool8 XgbaThreeWorldActivate(u8 world,u8 group,u8 number)
{
    const u32 gold=world==2u;
    const u32 limit=gold ? 512u : 64u;
    u32 i;
    sWorld=0;
    if (world!=1u && world!=2u) return FALSE;
    if (!XgbaThreeWorldGrid(gold,0,0)
     || !TreRead(gold?"hns.goldenrod.border.00":"tre.burned.border.00",sWorldBorder,sizeof(sWorldBorder))
     || !TreRead(gold?"hns.goldenrod.layers.00":"tre.burned.layers.00",sWorldLayers,limit*24u)
     || !TreRead(gold?"hns.goldenrod.palette.00":"tre.burned.palette.00",sWorldColours,sizeof(sWorldColours))
     || !TreRead(gold?"hns.goldenrod.primary.00":"tre.burned.primary.00",NULL,16384u)
     || !TreRead(gold?"hns.goldenrod.secondary.00":"tre.burned.secondary.00",NULL,16384u))
        return FALSE;
    for (i=0;i<4u;i++)
        if ((sWorldBorder[i]&0x3ffu)>=limit) return FALSE;
    for (i=0;i<limit*12u;i++)
        if ((sWorldLayers[i]>>12)>=13u) return FALSE;
    if (gold && (!TreRead("hns.goldenrod.event.00",sWorldHnsEvent,256) ||
           !XgbaHnsRelocateNpc(sWorldHnsEvent,256,(u32)(sWorldHnsEvent+41))))
        return FALSE;
    if (!gold)
    {
#ifdef XGBA_SAJADI_FIXTURE
        if (!TreRead("tre.burned.sajadi.field.00",gObjectEventPic_XgbaSajadi,2336u)
            || !TreRead("tre.burned.sajadi.text.00",gXgbaSajadiText,256u)
            || gXgbaSajadiText[127]!=0xffu || gXgbaSajadiText[255]!=0xffu)
            return FALSE;
#endif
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
    if (!TreRead(gold?"hns.goldenrod.npc.00":"tre.burned.npc.00",gObjectEventPic_RocketM,2336u))
        return FALSE;
    sWorldGroup=group;
    sWorldMap=number;
    sWorld=world;
    return TRUE;
}

bool8 XgbaThreeWorldQueue(u8 world,u8 group,u8 number)
{
    const bool8 gold=world==2u;
    sPendingWorld=0u;
    if (world!=1u && !gold) return FALSE;
    /* Check all assets; keep the currently visible room intact until warp. */
    if (!TreRead(gold?"hns.goldenrod.grid.00":"tre.burned.map.00",NULL,gold?5336u:684u)
     || !TreRead(gold?"hns.goldenrod.border.00":"tre.burned.border.00",NULL,8u)
     || !TreRead(gold?"hns.goldenrod.layers.00":"tre.burned.layers.00",NULL,gold?12288u:1536u)
     || !TreRead(gold?"hns.goldenrod.palette.00":"tre.burned.palette.00",NULL,416u)
     || !TreRead(gold?"hns.goldenrod.npc.00":"tre.burned.npc.00",NULL,2336u)
     || !TreRead(gold?"hns.goldenrod.primary.00":"tre.burned.primary.00",NULL,16384u)
     || !TreRead(gold?"hns.goldenrod.secondary.00":"tre.burned.secondary.00",NULL,16384u)
     || (gold && !TreRead("hns.goldenrod.event.00",NULL,256u))
     || (!gold && !TreRead("tre.burned.dialogue.00",NULL,384u))) return FALSE;
#ifdef XGBA_SAJADI_FIXTURE
    if (!gold && (!TreRead("tre.burned.sajadi.field.00",NULL,2336u)
               || !TreRead("tre.burned.sajadi.text.00",NULL,256u)
               || !TreRead("tre.burned.sajadi.portrait.00",NULL,2080u)))
        return FALSE;
#endif
    sPendingWorld=world;
    sPendingGroup=group;
    sPendingMap=number;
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
            metatile>=(sWorld==2 ? 512u : 64u)) return NULL;
    return sWorldLayers+metatile*12u;
}
static bool8 XgbaThreeWorldLoaded(void) { return sWorld != 0; }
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
