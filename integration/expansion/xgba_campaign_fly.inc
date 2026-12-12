/* Included only by the opt-in Emerald fixture's region_map.c. */
enum { XGBA_ROCKET, XGBA_HOENN, XGBA_JOHTO, XGBA_FIRERED, XGBA_CAMPAIGNS };
enum { XGBA_FLY_VISITED = FLAG_UNUSED_0x271 };
struct XgbaCampaignTown
{
    u16 map;
    u8 x, y, providerWorld, visitBit;
    const u8 *name;
};
static const u8 sXgbaCampaignNames[][19] = {
    _("Rocket Edition"), _("Hoenn"), _("Heart and Soul"), _("FireRed Kanto"),
};
static const struct XgbaCampaignTown sXgbaCampaignTowns[][2] = {
    {{MAP_XGBA_ROCKET_CAMP, 14, 5, 1, 0, COMPOUND_STRING("Burned Tower")}},
    {{MAP_LITTLEROOT_TOWN, 10, 4, 0, 1, COMPOUND_STRING("Littleroot")},
     {MAP_OLDALE_TOWN, 9, 9, 0, 2, COMPOUND_STRING("Oldale Town")}},
#ifdef XGBA_CAMPAIGN_JOHTO_STARTER
    {{MAP_XGBA_NEW_BARK, 10, 11, 4, 3, COMPOUND_STRING("New Bark Town")}},
#else
    {{MAP_XGBA_GOLDENROD, 39, 24, 2, 3, COMPOUND_STRING("Goldenrod City")}},
#endif
    {{MAP_XGBA_PALLET, 11, 13, 3, 4, COMPOUND_STRING("Pallet Town")}},
};
EWRAM_DATA volatile u32 gXgbaCampaignFlyWitness[4] = {0};
static u8 sXgbaCampaignPage, sXgbaCampaignTown;
static bool8 sXgbaCampaignPicking;

static bool8 XgbaCampaignIsTown(const struct XgbaCampaignTown *town, u8 group, u8 number)
{
    return town->name != NULL && group == MAP_GROUP(town->map) && number == MAP_NUM(town->map);
}

void XgbaCampaignRecordArrival(u8 group, u8 number)
{
    u32 mask = 0;
    for (u8 page = 0; page < XGBA_CAMPAIGNS; ++page)
        for (u8 slot = 0; slot < 2; ++slot)
        {
            const struct XgbaCampaignTown *town = &sXgbaCampaignTowns[page][slot];
            if (XgbaCampaignIsTown(town, group, number))
                FlagSet(XGBA_FLY_VISITED + town->visitBit);
            if (town->name != NULL && FlagGet(XGBA_FLY_VISITED + town->visitBit))
                mask |= 1u << town->visitBit;
        }
    gXgbaCampaignFlyWitness[2] = mask;
}

static void XgbaCampaignBegin(void)
{
    u8 group = gSaveBlock1Ptr->location.mapGroup, number = gSaveBlock1Ptr->location.mapNum;
    sXgbaCampaignPage = XGBA_HOENN;
    for (u8 page = 0; page < XGBA_CAMPAIGNS; ++page)
        for (u8 slot = 0; slot < 2; ++slot)
            if (XgbaCampaignIsTown(&sXgbaCampaignTowns[page][slot], group, number))
                sXgbaCampaignPage = page;
    sXgbaCampaignTown = 0;
    sXgbaCampaignPicking = FALSE;
    gXgbaCampaignFlyWitness[0] = sXgbaCampaignPage;
    gXgbaCampaignFlyWitness[1] = 0;
}

static void XgbaCampaignDrawPage(void)
{
    const struct XgbaCampaignTown *town = &sXgbaCampaignTowns[sXgbaCampaignPage][sXgbaCampaignTown];
    const bool8 eligible = sXgbaCampaignTown == 0 || FlagGet(XGBA_FLY_VISITED + town->visitBit);
    FillWindowPixelBuffer(WIN_FLY_TO_WHERE, PIXEL_FILL(0));
    AddTextPrinterParameterized(WIN_FLY_TO_WHERE, FONT_NORMAL,
                                sXgbaCampaignNames[sXgbaCampaignPage], 0, 1, 0, NULL);
    CopyWindowToVram(WIN_FLY_TO_WHERE, COPYWIN_GFX);
    ClearStdWindowAndFrameToTransparent(WIN_MAPSEC_NAME_TALL, FALSE);
    DrawStdFrameWithCustomTileAndPalette(WIN_MAPSEC_NAME, FALSE, 101, 13);
    FillWindowPixelBuffer(WIN_MAPSEC_NAME, PIXEL_FILL(1));
    AddTextPrinterParameterized(WIN_MAPSEC_NAME, FONT_NORMAL,
                                eligible ? town->name : COMPOUND_STRING("Not visited"), 0, 1, 0, NULL);
    CopyWindowToVram(WIN_MAPSEC_NAME, COPYWIN_GFX);
    ScheduleBgCopyTilemapToVram(0);
    gXgbaCampaignFlyWitness[0] = sXgbaCampaignPage;
    gXgbaCampaignFlyWitness[1] = sXgbaCampaignTown;
}

static bool8 XgbaCampaignHandleInput(void)
{
    if ((gMain.newKeys & (L_BUTTON | R_BUTTON)) == L_BUTTON || (gMain.newKeys & (L_BUTTON | R_BUTTON)) == R_BUTTON)
    {
        sXgbaCampaignPage = (sXgbaCampaignPage + (JOY_NEW(L_BUTTON) ? XGBA_CAMPAIGNS - 1 : 1)) % XGBA_CAMPAIGNS;
        sXgbaCampaignTown = 0;
        sXgbaCampaignPicking = TRUE;
        XgbaCampaignDrawPage();
        return TRUE;
    }
    if (!sXgbaCampaignPicking)
        return FALSE;
    if (JOY_NEW(DPAD_UP | DPAD_DOWN) && sXgbaCampaignTowns[sXgbaCampaignPage][1].name != NULL)
    {
        sXgbaCampaignTown ^= 1;
        XgbaCampaignDrawPage();
    }
    else if (JOY_NEW(A_BUTTON))
    {
        const struct XgbaCampaignTown *town = &sXgbaCampaignTowns[sXgbaCampaignPage][sXgbaCampaignTown];
        if ((sXgbaCampaignTown && !FlagGet(XGBA_FLY_VISITED + town->visitBit))
            || (town->providerWorld && !XgbaThreeWorldQueue(town->providerWorld, MAP_GROUP(town->map), MAP_NUM(town->map))))
            ++gXgbaCampaignFlyWitness[3];
        else
        {
            m4aSongNumStart(SE_SELECT);
            sFlyMap->choseFlyLocation = TRUE;
            SetFlyMapCallback(CB_ExitFlyMap);
        }
    }
    else if (JOY_NEW(B_BUTTON))
    {
        m4aSongNumStart(SE_SELECT);
        sFlyMap->choseFlyLocation = FALSE;
        SetFlyMapCallback(CB_ExitFlyMap);
    }
    return TRUE;
}

static void XgbaCampaignSetWarp(void)
{
    const struct XgbaCampaignTown *town = &sXgbaCampaignTowns[sXgbaCampaignPage][sXgbaCampaignTown];
    SetWarpDestination(MAP_GROUP(town->map), MAP_NUM(town->map), WARP_ID_NONE, town->x, town->y);
}
