/* Native wrappers for normalized, authenticated trainer rows. Include after
 * TreRead and the current room identity. Reuse one OBJ slot and text buffer. */
struct XgbaImportedTrainer {
    u8 world, object;
    u16 nativeId, nativePic;
    u8 indoor;
    u16 sourceId;
    const char *field, *text, *portrait;
};
static const struct XgbaImportedTrainer sImportedTrainers[] = {
    /* XGBA_TRAINER_ROWS */
};
extern u16 gObjectEventPic_XgbaImportedTrainer[];
EWRAM_DATA ALIGNED(4) u8 gXgbaImportedTrainerText[256] = {0};
/* Read-only test witnesses for the first registered row. */
EWRAM_DATA volatile u32 gXgbaImportedTrainerWitness[2u*ARRAY_COUNT(sImportedTrainers)] = {0};

static const struct XgbaImportedTrainer *XgbaImportedTrainerForRoom(u8 world)
{
    for (u32 i=0;i<ARRAY_COUNT(sImportedTrainers);++i)
        if (sImportedTrainers[i].world==world)
            return sImportedTrainers+i;
    return NULL;
}

static const struct XgbaImportedTrainer *XgbaCurrentImportedTrainer(void)
{
    if (gSaveBlock1Ptr->location.mapGroup!=sWorldGroup ||
        gSaveBlock1Ptr->location.mapNum!=sWorldMap)
        return NULL;
    return XgbaImportedTrainerForRoom(sWorld);
}

static bool8 XgbaImportedTrainerLoad(u8 world,bool8 preflight)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForRoom(world);
    if (!t)
        return TRUE;
    if (preflight)
        return TreRead(t->field,NULL,2336u) && TreRead(t->text,NULL,256u)
            && TreRead(t->portrait,NULL,2080u);
    return TreRead(t->field,gObjectEventPic_XgbaImportedTrainer,2336u)
        && TreRead(t->text,gXgbaImportedTrainerText,256u)
        && gXgbaImportedTrainerText[0]!=0xffu && gXgbaImportedTrainerText[127]==0xffu
        && gXgbaImportedTrainerText[128]!=0xffu && gXgbaImportedTrainerText[255]==0xffu;
}

bool8 XgbaImportedTrainerPortrait(enum TrainerPicID pic,void *dest,u16 *palette)
{
    const struct XgbaImportedTrainer *t=XgbaCurrentImportedTrainer();
    const u8 *page=NULL;
    if (!t || t->nativePic!=pic || TRAINER_BATTLE_PARAM.opponentA!=t->nativeId)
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
    const struct XgbaImportedTrainer *t=XgbaCurrentImportedTrainer();
    return t && t->indoor && TRAINER_BATTLE_PARAM.opponentA==t->nativeId;
}

void XgbaImportedTrainerCheck(struct ScriptContext *ctx)
{
    (void)ctx;
    const struct XgbaImportedTrainer *t=XgbaCurrentImportedTrainer();
    gSpecialVar_Result=t && t->object==gSpecialVar_LastTalked
        && !FlagGet(TRAINER_FLAGS_START+t->nativeId);
}

void XgbaImportedTrainerStart(struct ScriptContext *ctx)
{
    const struct XgbaImportedTrainer *t=XgbaCurrentImportedTrainer();
    XgbaImportedTrainerCheck(ctx);
    if (!gSpecialVar_Result || !t || !TreRead(t->portrait,NULL,2080u))
    {
        gSpecialVar_Result=FALSE;
        return;
    }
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
