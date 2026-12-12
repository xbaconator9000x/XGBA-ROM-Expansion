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
#ifdef XGBA_COMPOUND_KIM
#ifdef XGBA_DOUBLE_KIM
extern struct TrainerMon gXgbaMixedKimParty[3];
static const char sCompoundDoublesParty[]="hns.route35.kim.party.02";
#else
extern struct TrainerMon gXgbaMixedKimParty[2];
#endif
EWRAM_DATA volatile u32 gXgbaCompoundKimWitness[4] = {0};
static const char sCompoundParty[]="hns.route35.kim.party.01";
static const char *const sCompoundFront[]={"hns.route35.kim.front.00","hns.route35.kim.front.01",
#ifdef XGBA_DOUBLE_KIM
    "hns.route35.kim.front.02",
#endif
};
static const char *const sCompoundArena[]={"hns.route35.kim.arena.00","hns.route35.kim.arena.01","hns.route35.kim.arena.02"};
static const u16 sCompoundArenaBytes[]={3136,4096,96};
#else
extern struct TrainerMon gXgbaMixedKimParty;
#endif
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

#ifdef XGBA_COMPOUND_KIM
static bool8 XgbaCompoundPreflight(void)
{
    if (!TreRead(sCompoundParty,NULL,36u))
        return FALSE;
#ifdef XGBA_DOUBLE_KIM
    if (!TreRead(sCompoundDoublesParty,NULL,36u)) return FALSE;
#endif
    for (u32 i=0;i<ARRAY_COUNT(sCompoundFront);++i)
        if (!TreRead(sCompoundFront[i],NULL,i==1 ? 4128u : 2080u))
            return FALSE;
    for (u32 i=0;i<ARRAY_COUNT(sCompoundArena);++i)
        if (!TreRead(sCompoundArena[i],NULL,sCompoundArenaBytes[i]))
            return FALSE;
    return TRUE;
}

bool8 XgbaCompoundKimArena(u8 part)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForBattle();
    if (!t || t->nativeId!=TRAINER_XGBA_KIM || part>=ARRAY_COUNT(sCompoundArena))
        return FALSE;
    ALIGNED(4) u16 colours[48];
    void *dest=part==0 ? (void *)BG_CHAR_ADDR(2) :
               part==1 ? (void *)BG_SCREEN_ADDR(26) : (void *)colours;
    if (!TreRead(sCompoundArena[part],dest,sCompoundArenaBytes[part]))
        return FALSE;
    if (part==2) LoadPalette(colours, BG_PLTT_ID(2), sizeof(colours));
    gXgbaCompoundKimWitness[2]|=1u<<part;
    return TRUE;
}

bool8 XgbaCompoundKimFront(u32 species, void *dest, u16 *palette)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForBattle();
    const u32 slotBytes=MON_PIC_SIZE*MAX_MON_PIC_FRAMES;
    const u32 totalBytes=slotBytes*MAX_BATTLERS_COUNT;
    if (!t || t->nativeId!=TRAINER_XGBA_KIM || !gMonSpritesGfxPtr
        || !gMonSpritesGfxPtr->firstDecompressed || !palette ||
        (species!=SPECIES_MAGCARGO && species!=SPECIES_TENTACRUEL
#ifdef XGBA_DOUBLE_KIM
         && species!=SPECIES_WEEZING
#endif
        ))
        return FALSE;
    const u32 base=(u32)gMonSpritesGfxPtr->firstDecompressed;
    const u32 a=(u32)dest;
    const u32 lease=(u32)gHeap+HEAP_SIZE-XGBA_EXPANSION_PAGE_CAPACITY;
    if ((a & 3u) || base<0x02000000u || base>lease-totalBytes ||
        a<base || a>=base+totalBytes || (a-base)%slotBytes ||
        gMonSpritesGfxPtr->spritesGfx[(a-base)/slotBytes]!=dest)
        return FALSE;
    u32 index=species==SPECIES_MAGCARGO ? 0u : species==SPECIES_TENTACRUEL ? 1u : 2u;
    const u8 *page=NULL;
    const u32 inputSize=index==1 ? 2u*MON_PIC_SIZE : MON_PIC_SIZE;
    if (XgbaExpansionPageAcquire(sCompoundFront[index],inputSize+32u)==inputSize+32u)
        page=XgbaExpansionPageData();
    if (page) {
        /* FireRed supplies one still; Emerald supplies both native frames. */
        for (u32 i=0;i<MAX_MON_PIC_FRAMES;++i)
            CpuCopy32(page+(i%(inputSize/MON_PIC_SIZE))*MON_PIC_SIZE,
                      (u8 *)dest+i*MON_PIC_SIZE,MON_PIC_SIZE);
        CpuCopy16(page+inputSize,palette,32u);
        gXgbaCompoundKimWitness[0]|=1u<<index;
    }
    XgbaExpansionPageRelease();
    return page!=NULL;
}

#ifdef XGBA_COMPOUND_PLAYER_BACK
static const char *const sCompoundBack[]={
    "hns.route35.kim.back.00", "hns.route35.kim.back.01", "hns.route35.kim.back.02"
};

bool8 XgbaCompoundKimBack(u32 species, void *dest, u16 *palette)
{
    const struct XgbaImportedTrainer *t=XgbaImportedTrainerForBattle();
    const u32 slotBytes=MON_PIC_SIZE*MAX_MON_PIC_FRAMES;
    const u32 totalBytes=slotBytes*MAX_BATTLERS_COUNT;
    const u32 idx=species==SPECIES_RAYQUAZA ? 0u : species==SPECIES_LATIOS ? 1u : species==SPECIES_GARDEVOIR ? 2u : 3u;
    if (!t || t->nativeId!=TRAINER_XGBA_KIM || !gMonSpritesGfxPtr
        || !gMonSpritesGfxPtr->firstDecompressed || !dest || !palette || idx>=ARRAY_COUNT(sCompoundBack))
        return FALSE;
    const u32 base=(u32)gMonSpritesGfxPtr->firstDecompressed;
    const u32 a=(u32)dest;
    const u32 lease=(u32)gHeap+HEAP_SIZE-XGBA_EXPANSION_PAGE_CAPACITY;
    if ((a & 3u) || base<0x02000000u || base>lease-totalBytes ||
        a<base || a>=base+totalBytes || (a-base)%slotBytes ||
        gMonSpritesGfxPtr->spritesGfx[(a-base)/slotBytes]!=dest)
        return FALSE;
    const u8 *page=NULL;
    if (XgbaExpansionPageAcquire(sCompoundBack[idx],MON_PIC_SIZE+32u)==MON_PIC_SIZE+32u)
        page=XgbaExpansionPageData();
    if (page) {
        for (u32 i=0;i<MAX_MON_PIC_FRAMES;++i)
            CpuCopy32(page, (u8 *)dest+i*MON_PIC_SIZE, MON_PIC_SIZE);
        CpuCopy16(page+MON_PIC_SIZE,palette,32u);
        gXgbaCompoundKimWitness[0]|=1u<<(idx+8u);
    }
    XgbaExpansionPageRelease();
    return page!=NULL;
}
#endif

#endif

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
#ifdef XGBA_COMPOUND_KIM
        if (preflight && t->nativeId==TRAINER_XGBA_KIM && !XgbaCompoundPreflight())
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
#ifdef XGBA_COMPOUND_KIM
    ALIGNED(2) u8 second[36];
    if (!XgbaCompoundPreflight() || !TreRead(sCompoundParty,second,sizeof(second))
        || (second[20] | (second[21]<<8))!=73u || second[26]!=57u)
        return FALSE;
#ifdef XGBA_DOUBLE_KIM
    ALIGNED(2) u8 third[36];
    if (!TreRead(sCompoundDoublesParty,third,sizeof(third))
        || (third[20] | (third[21]<<8))!=110u || third[26]!=73u)
        return FALSE;
    gXgbaMixedKimParty[1]=(struct TrainerMon){
        .species=SPECIES_WEEZING, .lvl=third[26], .iv=0x3fffffff,
        .gender=TRAINER_MON_RANDOM_GENDER, .moves={MOVE_SPLASH},
    };
    gXgbaMixedKimParty[2]=(struct TrainerMon){
#else
    gXgbaMixedKimParty[1]=(struct TrainerMon){
#endif
        .species=SPECIES_TENTACRUEL, .lvl=second[26], .iv=0x3fffffff,
        .gender=TRAINER_MON_RANDOM_GENDER, .moves={MOVE_DETECT},
    };
    gXgbaMixedKimParty[0]=(struct TrainerMon){
#else
    gXgbaMixedKimParty=(struct TrainerMon){
#endif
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
#ifdef XGBA_COMPOUND_KIM
    if (TRAINER_BATTLE_PARAM.opponentA==TRAINER_XGBA_KIM &&
        GetBattlerSide(gBattlerAttacker)==B_SIDE_OPPONENT) {
        if (gBattleMons[gBattlerAttacker].species==SPECIES_MAGCARGO && gCurrentMove==MOVE_PROTECT)
            gXgbaCompoundKimWitness[1]|=1u;
        if (gBattleMons[gBattlerAttacker].species==SPECIES_TENTACRUEL && gCurrentMove==MOVE_DETECT)
            gXgbaCompoundKimWitness[1]|=2u;
#ifdef XGBA_DOUBLE_KIM
        if (gBattleMons[gBattlerAttacker].species==SPECIES_WEEZING && gCurrentMove==MOVE_SPLASH)
            gXgbaCompoundKimWitness[1]|=4u;
#endif
        gXgbaCompoundKimWitness[3]=gBattleMons[gBattlerAttacker].species;
    }
#endif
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
