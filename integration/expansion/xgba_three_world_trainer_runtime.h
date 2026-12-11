/* Native wrappers for normalized, authenticated trainer rows. Include after
 * TreRead and the current room identity. Stage field OBJ art by slot; load text only for the trainer being spoken to. */
struct XgbaImportedTrainer {
    u8 world, object, slot;
    u16 nativeId, nativePic;
    u8 indoor;
    u16 sourceId;
    const char *field, *text, *portrait;
};
static const struct XgbaImportedTrainer sImportedTrainers[] = {
    /* XGBA_TRAINER_ROWS */
};
extern u16 gObjectEventPic_XgbaImportedTrainer[];
#ifdef XGBA_IMPORTED_TRAINER_SLOT2
extern u16 gObjectEventPic_XgbaImportedTrainer2[];
#endif
EWRAM_DATA ALIGNED(4) u8 gXgbaImportedTrainerText[256] = {0};
/* One portrait counter and one native defeat flag witness per row. */
#ifdef XGBA_MIXED_KIM
#define XGBA_MIXED_WITNESS_WORDS 1u
#else
#define XGBA_MIXED_WITNESS_WORDS 0u
#endif
EWRAM_DATA volatile u32 gXgbaImportedTrainerWitness[2u*ARRAY_COUNT(sImportedTrainers)+XGBA_MIXED_WITNESS_WORDS] = {0};
#ifdef XGBA_MIXED_KIM
extern struct TrainerMon gXgbaMixedKimParty;
#define MIXED_WITNESS gXgbaImportedTrainerWitness[2u*ARRAY_COUNT(sImportedTrainers)]
static const char sMixedPartyPage[]="hns.route35.kim.party.00";
#endif

static bool8 XgbaImportedTrainerInCurrentRoom(void)
{
    return gSaveBlock1Ptr->location.mapGroup==sWorldGroup
        && gSaveBlock1Ptr->location.mapNum==sWorldMap;
}

static const struct XgbaImportedTrainer *XgbaImportedTrainerForObject(u8 local)
{
    if (XgbaImportedTrainerInCurrentRoom())
        for (u32 i=0;i<ARRAY_COUNT(sImportedTrainers);++i)
            if (sImportedTrainers[i].world==sWorld && sImportedTrainers[i].object==local)
                return sImportedTrainers+i;
    return NULL;
}

static const struct XgbaImportedTrainer *XgbaImportedTrainerForBattle(void)
{
    if (XgbaImportedTrainerInCurrentRoom())
        for (u32 i=0;i<ARRAY_COUNT(sImportedTrainers);++i)
            if (sImportedTrainers[i].world==sWorld && sImportedTrainers[i].nativeId==TRAINER_BATTLE_PARAM.opponentA)
                return sImportedTrainers+i;
    return NULL;
}

static void *XgbaImportedTrainerFieldSlot(u8 slot)
{
    if (slot==0)
        return gObjectEventPic_XgbaImportedTrainer;
#ifdef XGBA_IMPORTED_TRAINER_SLOT2
    if (slot==1)
        return gObjectEventPic_XgbaImportedTrainer2;
#endif
    return NULL;
}

static bool8 XgbaImportedTrainerLoad(u8 world,bool8 preflight)
{
    for (u32 i=0;i<ARRAY_COUNT(sImportedTrainers);++i)
    {
        const struct XgbaImportedTrainer *t=sImportedTrainers+i;
        if (t->world!=world)
            continue;
        if (t->field)
        {
            void *field=XgbaImportedTrainerFieldSlot(t->slot);
            if (!field || !TreRead(t->field,preflight ? NULL : field,2336u))
                return FALSE;
        }
#ifdef XGBA_MIXED_KIM
        if (preflight && t->nativeId==TRAINER_XGBA_KIM && !TreRead(sMixedPartyPage,NULL,36u))
            return FALSE;
#endif
        if (preflight && (!TreRead(t->text,NULL,256u) || !TreRead(t->portrait,NULL,2080u)))
            return FALSE;
    }
    return TRUE;
}

bool8 XgbaImportedTrainerPortrait(enum TrainerPicID pic,void *dest,u16 *palette)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForBattle();
    const u8 *page=NULL;
    if (!t || t->nativePic!=pic)
        return FALSE;
    if (XgbaExpansionPageAcquire(t->portrait,2080u)==2080u)
    {
        page=XgbaExpansionPageData();
        if (page)
        {
            CpuCopy16(page,dest,2048u);
            CpuCopy16(page+2048u,palette,32u);
            ++gXgbaImportedTrainerWitness[2u*(t-sImportedTrainers)];
        }
    }
    XgbaExpansionPageRelease();
    return page!=NULL;
}

bool8 XgbaImportedTrainerUsesIndoorArena(void)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForBattle();
    return t && t->indoor;
}

void XgbaImportedTrainerCheck(struct ScriptContext *ctx)
{
    (void)ctx;
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForObject(gSpecialVar_LastTalked);
    gSpecialVar_Result=t && !FlagGet(TRAINER_FLAGS_START+t->nativeId);
}

void XgbaImportedTrainerPrepare(struct ScriptContext *ctx)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForObject(gSpecialVar_LastTalked);
    XgbaImportedTrainerCheck(ctx);
    if (gSpecialVar_Result)
        gSpecialVar_Result=TreRead(t->text,gXgbaImportedTrainerText,256u)
            && gXgbaImportedTrainerText[0]!=0xffu && gXgbaImportedTrainerText[127]==0xffu
            && gXgbaImportedTrainerText[128]!=0xffu && gXgbaImportedTrainerText[255]==0xffu;
}

#ifdef XGBA_MIXED_KIM
static bool8 XgbaMixedLoadKimParty(u8 local)
{
    ALIGNED(2) u8 raw[36];
    const u8 object=GetObjectEventIdByLocalIdAndMap(local,sWorldMap,sWorldGroup);
    if (object>=OBJECT_EVENTS_COUNT || !gObjectEvents[object].active ||
        gObjectEvents[object].graphicsId!=OBJ_EVENT_GFX_PICNICKER ||
        gObjectEvents[object].spriteId>=MAX_SPRITES || !gSprites[gObjectEvents[object].spriteId].inUse)
        return FALSE;
    if (!TreRead(sMixedPartyPage,raw,sizeof(raw)) || (raw[20] | (raw[21]<<8))!=219u || raw[26]!=73u)
        return FALSE;
    /* Decode only the pinned donor's Magcargo record, not arbitrary struct layouts.
     * Species/level from TRE; engine and move deliberately from Emerald. */
    gXgbaMixedKimParty=(struct TrainerMon){
        .species=SPECIES_MAGCARGO, .lvl=raw[26], .iv=0x3fffffff,
        .gender=TRAINER_MON_RANDOM_GENDER, .moves={MOVE_PROTECT},
    };
    MIXED_WITNESS|=3u;
    return TRUE;
}

void XgbaMixedObserveMove(void)
{
    if (TRAINER_BATTLE_PARAM.opponentA==TRAINER_XGBA_KIM &&
        GetBattlerSide(gBattlerAttacker)==B_SIDE_OPPONENT &&
        gBattleMons[gBattlerAttacker].species==SPECIES_MAGCARGO &&
        gBattleMons[gBattlerAttacker].level==73u && gCurrentMove==MOVE_PROTECT)
        MIXED_WITNESS|=4u;
}
#endif

void XgbaImportedTrainerStart(struct ScriptContext *ctx)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForObject(gSpecialVar_LastTalked);
    XgbaImportedTrainerCheck(ctx);
    if (!gSpecialVar_Result || !t || !TreRead(t->portrait,NULL,2080u))
    {
        gSpecialVar_Result=FALSE;
        return;
    }
#ifdef XGBA_MIXED_KIM
    if (t->nativeId==TRAINER_XGBA_KIM && !XgbaMixedLoadKimParty(t->object))
    {
        gSpecialVar_Result=FALSE;
        return;
    }
#endif
    InitTrainerBattleParameter();
    TRAINER_BATTLE_PARAM.opponentA=t->nativeId;
    TRAINER_BATTLE_PARAM.objEventLocalIdA=t->object;
    TRAINER_BATTLE_PARAM.defeatTextA=gXgbaImportedTrainerText+128u;
    BattleSetup_StartTrainerBattle();
}

void XgbaImportedTrainerObserveDefeat(void)
{
    for (u32 i=0;i<ARRAY_COUNT(sImportedTrainers);++i)
        gXgbaImportedTrainerWitness[2u*i+1u]=FlagGet(TRAINER_FLAGS_START+sImportedTrainers[i].nativeId);
}
