/* One adapted Hoenn starter event; stock party, PC, and Pokédex. */
#include "pokemon_storage_system.h"
#include "pokedex.h"

EWRAM_DATA volatile u32 gXgbaCampaignStarterWitness[13] = {0};

void XgbaCampaignObserveStarterDuplicate(struct ScriptContext *ctx)
{
    (void)ctx;
    ++gXgbaCampaignStarterWitness[4];
}

#ifdef XGBA_CAMPAIGN_FIRERED_STARTER
void XgbaCampaignObserveOakDuplicate(struct ScriptContext *ctx)
{
    (void)ctx;
    ++gXgbaCampaignStarterWitness[8];
}
#endif

#ifdef XGBA_CAMPAIGN_JOHTO_STARTER
void XgbaCampaignObserveElmDuplicate(struct ScriptContext *ctx)
{
    (void)ctx;
    ++gXgbaCampaignStarterWitness[12];
}
#endif

#ifdef XGBA_CAMPAIGN_WILD_CATCH
extern volatile u32 gXgbaCampaignWildWitness[8];
#endif

static void XgbaCampaignObserveStarter(void)
{
#ifdef XGBA_CAMPAIGN_WILD_CATCH
    u16 caught=GetBoxMonDataAt(0, 3, MON_DATA_SPECIES);
    gXgbaCampaignWildWitness[3]=caught;
    gXgbaCampaignWildWitness[4]=GetBoxMonDataAt(0, 3, MON_DATA_PERSONALITY);
    gXgbaCampaignWildWitness[5]=caught ? GetSetPokedexFlag(SpeciesToNationalPokedexNum(caught), FLAG_GET_CAUGHT) : 0u;
    gXgbaCampaignWildWitness[6]=CountTotalItemQuantityInBag(ITEM_MASTER_BALL);
    gXgbaCampaignWildWitness[7]=gSaveBlock1Ptr->location.mapNum | ((u32)gSaveBlock1Ptr->location.mapGroup<<8);
#endif
    gXgbaCampaignStarterWitness[0] = FlagGet(FLAG_UNUSED_0x276);
    gXgbaCampaignStarterWitness[1] = gPartiesCount[B_TRAINER_PLAYER];
    gXgbaCampaignStarterWitness[2] = GetBoxMonDataAt(0, 0, MON_DATA_SPECIES) == SPECIES_TREECKO;
    gXgbaCampaignStarterWitness[3] = GetSetPokedexFlag(SpeciesToNationalPokedexNum(SPECIES_TREECKO), FLAG_GET_CAUGHT);
#ifdef XGBA_CAMPAIGN_FIRERED_STARTER
    gXgbaCampaignStarterWitness[5] = FlagGet(FLAG_UNUSED_0x277);
#ifdef XGBA_CAMPAIGN_JOHTO_STARTER
    gXgbaCampaignStarterWitness[6] = GetBoxMonDataAt(0, 2, MON_DATA_SPECIES) == SPECIES_SQUIRTLE;
#else
    gXgbaCampaignStarterWitness[6] = GetBoxMonDataAt(0, 1, MON_DATA_SPECIES) == SPECIES_SQUIRTLE;
#endif
    gXgbaCampaignStarterWitness[7] = GetSetPokedexFlag(SpeciesToNationalPokedexNum(SPECIES_SQUIRTLE), FLAG_GET_CAUGHT);
#endif
#ifdef XGBA_CAMPAIGN_JOHTO_STARTER
    gXgbaCampaignStarterWitness[9] = FlagGet(FLAG_UNUSED_0x278);
    gXgbaCampaignStarterWitness[10] = GetBoxMonDataAt(0, 1, MON_DATA_SPECIES) == SPECIES_CYNDAQUIL;
    gXgbaCampaignStarterWitness[11] = GetSetPokedexFlag(SpeciesToNationalPokedexNum(SPECIES_CYNDAQUIL), FLAG_GET_CAUGHT);
#endif
}
