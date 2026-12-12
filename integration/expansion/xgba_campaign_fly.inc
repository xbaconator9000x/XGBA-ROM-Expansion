/* Included only by the opt-in Emerald fixture's region_map.c. */
enum { XGBA_ROCKET, XGBA_HOENN, XGBA_JOHTO, XGBA_FIRERED,
#ifdef XGBA_CAMPAIGN_MONOMYTH
    XGBA_MONOMYTH,
#endif
#ifdef XGBA_CAMPAIGN_UNBOUND
    XGBA_UNBOUND,
#endif
    XGBA_CAMPAIGNS };
enum { XGBA_FLY_VISITED = FLAG_UNUSED_0x271 };
#ifdef XGBA_WHOLE_ROCKET_HOP
#include "item.h"
#include "constants/items.h"
/* Host may arm only a pinned, validated full target. No donor data/PC injected. */
EWRAM_DATA volatile u32 gXgbaWholeRocketHop[5] = {0};
enum { XGBA_HOP_ARMED = 0x58474231, XGBA_HOP_VERSION = 1, XGBA_HOP_ROCKET = 2 };
static bool8 sXgbaWholeRocketUnavailable;
static u8 sXgbaWholeRocketWindow;
#endif

struct XgbaCampaignTown
{
    u16 map;
    u8 x, y, providerWorld, visitBit;
    const u8 *name;
};
#ifdef XGBA_CAMPAIGN_MAP_ART
static const u8 sXgbaCampaignNames[][24] = {
#ifdef XGBA_WHOLE_ROCKET_HOP
    _("Team Rocket · Full"),
#else
    _("Team Rocket · Johto"),
#endif
    _("Emerald · Hoenn"), _("Heart & Soul · Johto"), _("FireRed · Kanto"),
#ifdef XGBA_CAMPAIGN_MONOMYTH
#ifdef XGBA_CAMPAIGN_ATHANTO_CHART
    _("Monomyth · Athanto"),
#else
    _("Monomyth · Preview"),
#endif
#endif
#ifdef XGBA_CAMPAIGN_UNBOUND
    _("Unbound · Base"),
#endif
};
/* Native keypad glyphs, the same graphics used by the PokéNav help bar.
 * BG0 tiles 0x140..0x147 are beyond the stock Fly text and frame tiles. */
static const struct WindowTemplate sXgbaCampaignShoulderWindows[] = {
    {.bg = 0, .tilemapLeft = 1,  .tilemapTop = 1, .width = 2, .height = 2, .paletteNum = 15, .baseBlock = 0x140},
    {.bg = 0, .tilemapLeft = 27, .tilemapTop = 1, .width = 2, .height = 2, .paletteNum = 15, .baseBlock = 0x144},
};
static const u8 sXgbaCampaignKeypadTiles[] = INCGFX_U8("graphics/fonts/keypad_icons.png", ".4bpp");

static void XgbaCampaignDrawShoulderIcons(void)
{
    for (u8 i = 0; i < ARRAY_COUNT(sXgbaCampaignShoulderWindows); ++i)
    {
        u32 window = AddWindow(&sXgbaCampaignShoulderWindows[i]);
        if (window == WINDOW_NONE)
            continue;
        FillWindowPixelBuffer(window, PIXEL_FILL(0));
        /* Read L/R from the same full stock atlas, not a narrowed glyph pointer. */
        BlitBitmapRectToWindow(window, sXgbaCampaignKeypadTiles, 16 + 16 * i, 0,
                               128, 32, 0, 2, 16, 12);
        PutWindowTilemap(window);
        CopyWindowToVram(window, COPYWIN_GFX);
    }
    /* The stock Fly screen frees all windows on exit. */
    ScheduleBgCopyTilemapToVram(0);
}
#else
static const u8 sXgbaCampaignNames[][19] = {
    _("Rocket Edition"), _("Hoenn"), _("Heart and Soul"), _("FireRed Kanto"),
};
#endif
static const struct XgbaCampaignTown sXgbaCampaignTowns[][2] = {
#ifdef XGBA_WHOLE_ROCKET_HOP
    {{MAP_XGBA_ROCKET_CAMP, 14, 5, 1, 0, COMPOUND_STRING("Full Rocket 3.06")}},
#else
    {{MAP_XGBA_ROCKET_CAMP, 14, 5, 1, 0, COMPOUND_STRING("Burned Tower")}},
#endif
    {{MAP_LITTLEROOT_TOWN, 10, 4, 0, 1, COMPOUND_STRING("Littleroot")},
     {MAP_OLDALE_TOWN, 9, 9, 0, 2, COMPOUND_STRING("Oldale Town")}},
#ifdef XGBA_CAMPAIGN_JOHTO_STARTER
    {{MAP_XGBA_NEW_BARK, 10, 11, 4, 3, COMPOUND_STRING("New Bark Town")}},
#else
    {{MAP_XGBA_GOLDENROD, 39, 24, 2, 3, COMPOUND_STRING("Goldenrod City")}},
#endif
    {{MAP_XGBA_PALLET, 11, 13, 3, 4, COMPOUND_STRING("Pallet Town")}},
#ifdef XGBA_CAMPAIGN_MONOMYTH
    {{MAP_XGBA_MONOMYTH_OUTSIDE, 40, 22, 9, 8, COMPOUND_STRING("Chamomile Town")}},
#endif
#ifdef XGBA_CAMPAIGN_UNBOUND
    {{MAP_XGBA_UNBOUND_SHADOW_BASE, 1, 2, 8, 9, COMPOUND_STRING("Shadow Base")}},
#endif
};
EWRAM_DATA volatile u32 gXgbaCampaignFlyWitness[5] = {0};
static u8 sXgbaCampaignPage, sXgbaCampaignTown;
static bool8 sXgbaCampaignPicking;
#ifdef XGBA_CAMPAIGN_MAP_ART
static bool8 sXgbaCampaignArtPending;
#endif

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

#ifdef XGBA_CAMPAIGN_MAP_ART
enum { CAMPAIGN_HIDE_REQUEST, CAMPAIGN_HIDDEN, CAMPAIGN_WAIT_DMA, CAMPAIGN_SHOW_REQUEST };
static volatile u8 sXgbaCampaignVblanks;
static volatile u8 sXgbaCampaignPhase;
static volatile bool8 sXgbaCampaignGate;
static bool8 sXgbaCampaignInitialFade;

static void XgbaCampaignHideScene(void)
{
    sXgbaCampaignPhase = CAMPAIGN_HIDE_REQUEST;
    sXgbaCampaignVblanks = 0;
    sXgbaCampaignGate = TRUE;
}

static void XgbaCampaignFlyAfterVBlank(void)
{
    if (!sXgbaCampaignGate)
        return;
    if (sXgbaCampaignPhase == CAMPAIGN_SHOW_REQUEST)
    {
        /* Palette, OAM and sprite requests were transferred before this call.
         * Change visibility here, not partway through an active LCD frame. */
        ShowBg(0);
        ShowBg(1);
        if (gXgbaCampaignFlyWitness[4]
#ifdef XGBA_WHOLE_ROCKET_HOP
            && sXgbaCampaignPage!=XGBA_ROCKET
#endif
        )
            ShowBg(2);
        SetGpuRegBits(REG_OFFSET_DISPCNT, DISPCNT_OBJ_1D_MAP | DISPCNT_OBJ_ON);
        sXgbaCampaignGate = FALSE;
        return;
    }
    ((volatile u16 *)BG_PLTT)[0] = RGB_BLACK;
    if (sXgbaCampaignPhase == CAMPAIGN_HIDE_REQUEST)
    {
        HideBg(0);
        HideBg(1);
        HideBg(2);
        ClearGpuRegBits(REG_OFFSET_DISPCNT, DISPCNT_OBJ_ON);
        sXgbaCampaignPhase = CAMPAIGN_HIDDEN;
    }
    else if (sXgbaCampaignVblanks < 2)
        sXgbaCampaignVblanks++;
}
#endif

static void XgbaCampaignBegin(void)
{
    u8 group = gSaveBlock1Ptr->location.mapGroup, number = gSaveBlock1Ptr->location.mapNum;
    sXgbaCampaignPage = XGBA_HOENN;
    for (u8 page = 0; page < XGBA_CAMPAIGNS; ++page)
        for (u8 slot = 0; slot < 2; ++slot)
            if (XgbaCampaignIsTown(&sXgbaCampaignTowns[page][slot], group, number))
                sXgbaCampaignPage = page;
#ifdef XGBA_CAMPAIGN_MONOMYTH
    if ((group==MAP_GROUP(MAP_XGBA_MONOMYTH_LOWER) && number==MAP_NUM(MAP_XGBA_MONOMYTH_LOWER))
        || (group==MAP_GROUP(MAP_XGBA_MONOMYTH_ROOM) && number==MAP_NUM(MAP_XGBA_MONOMYTH_ROOM)))
        sXgbaCampaignPage=XGBA_MONOMYTH;
#endif
    sXgbaCampaignTown = 0;
#ifdef XGBA_WHOLE_ROCKET_HOP
    sXgbaWholeRocketUnavailable=FALSE;
    static const struct WindowTemplate wholeWindow={.bg=0,.tilemapLeft=6,.tilemapTop=7,
        .width=18,.height=4,.paletteNum=15,.baseBlock=0x150};
    sXgbaWholeRocketWindow=AddWindow(&wholeWindow);

#endif

#ifdef XGBA_CAMPAIGN_MAP_ART
    XgbaCampaignDrawShoulderIcons();
    sXgbaCampaignPicking = TRUE;
    sXgbaCampaignArtPending = TRUE;
    sXgbaCampaignInitialFade = TRUE;
    XgbaCampaignHideScene();
#else
    sXgbaCampaignPicking = FALSE;
#endif
    gXgbaCampaignFlyWitness[0] = sXgbaCampaignPage;
    gXgbaCampaignFlyWitness[1] = 0;
}

static void XgbaCampaignDrawPage(void)
{
    const struct XgbaCampaignTown *town = &sXgbaCampaignTowns[sXgbaCampaignPage][sXgbaCampaignTown];
    const bool8 eligible = sXgbaCampaignTown == 0 || FlagGet(XGBA_FLY_VISITED + town->visitBit);
#ifdef XGBA_CAMPAIGN_MAP_ART
    const u8 *label = sXgbaCampaignNames[sXgbaCampaignPage];
    const u32 labelWidth = GetStringWidth(FONT_SMALL, label, 0);
    DrawStdFrameWithCustomTileAndPalette(WIN_FLY_TO_WHERE, FALSE, 101, 13);
    FillWindowPixelBuffer(WIN_FLY_TO_WHERE, PIXEL_FILL(1));
    AddTextPrinterParameterized(WIN_FLY_TO_WHERE, FONT_SMALL, label,
                                labelWidth <= 104 ? (112 - labelWidth) / 2 : 4, 2, 0, NULL);
#else
    FillWindowPixelBuffer(WIN_FLY_TO_WHERE, PIXEL_FILL(0));
    AddTextPrinterParameterized(WIN_FLY_TO_WHERE, FONT_NORMAL,
                                sXgbaCampaignNames[sXgbaCampaignPage], 0, 1, 0, NULL);
#endif
    CopyWindowToVram(WIN_FLY_TO_WHERE, COPYWIN_GFX);
    ClearStdWindowAndFrameToTransparent(WIN_MAPSEC_NAME_TALL, FALSE);
    DrawStdFrameWithCustomTileAndPalette(WIN_MAPSEC_NAME, FALSE, 101, 13);
    FillWindowPixelBuffer(WIN_MAPSEC_NAME, PIXEL_FILL(1));
#ifdef XGBA_WHOLE_ROCKET_HOP
    if (sXgbaCampaignPage==XGBA_ROCKET && sXgbaWholeRocketUnavailable)
        AddTextPrinterParameterized(WIN_MAPSEC_NAME, FONT_SMALL,
                                    COMPOUND_STRING("Target unavailable"), 0, 2, 0, NULL);
    else
#endif
    AddTextPrinterParameterized(WIN_MAPSEC_NAME, FONT_NORMAL,
                                eligible ? town->name : COMPOUND_STRING("Not visited"), 0, 1, 0, NULL);
    CopyWindowToVram(WIN_MAPSEC_NAME, COPYWIN_GFX);
#ifdef XGBA_WHOLE_ROCKET_HOP
    if (sXgbaWholeRocketWindow != WINDOW_NONE)
    {
        if (sXgbaCampaignPage==XGBA_ROCKET)
        {
            FillWindowPixelBuffer(sXgbaWholeRocketWindow,PIXEL_FILL(1));
            DrawStdFrameWithCustomTileAndPalette(sXgbaWholeRocketWindow, FALSE, 101, 13);
            AddTextPrinterParameterized(sXgbaWholeRocketWindow,FONT_SMALL,
                COMPOUND_STRING("Original Rocket Edition"),10,3,0,NULL);
            AddTextPrinterParameterized(sXgbaWholeRocketWindow,FONT_SMALL,
                COMPOUND_STRING("Open the full game"),16,16,0,NULL);
            CopyWindowToVram(sXgbaWholeRocketWindow,COPYWIN_GFX);
        }
        else
            ClearStdWindowAndFrameToTransparent(sXgbaWholeRocketWindow,FALSE);
    }
#endif
    ScheduleBgCopyTilemapToVram(0);
    gXgbaCampaignFlyWitness[0] = sXgbaCampaignPage;
    gXgbaCampaignFlyWitness[1] = sXgbaCampaignTown;
}

#ifdef XGBA_CAMPAIGN_MAP_ART
static bool8 XgbaCampaignCopyArt(const char *resource, void *dest, u32 len, bool8 decompress)
{
    bool8 ok = FALSE;
    if (XgbaExpansionPageAcquire(resource, len) == len)
    {
        const u8 *data = XgbaExpansionPageData();
        if (data != NULL && ((u32)data & 3u) == 0 && XgbaExpansionPageResidentBytes() == len)
        {
            if (decompress)
                DecompressDataWithHeaderVram((const u32 *)data, dest);
            else
                CpuCopy16(data, dest, len);
            ok = TRUE;
        }
    }
    XgbaExpansionPageRelease();
    return ok;
}

static void XgbaCampaignPositionMarker(void)
{
    u16 x, y, width, height;
    struct Sprite *cursor = sFlyMap->regionMap.cursorSprite;
    if (cursor == NULL)
        return;
    switch (sXgbaCampaignPage)
    {
#ifdef XGBA_CAMPAIGN_MONOMYTH
    case XGBA_MONOMYTH:
#ifdef XGBA_CAMPAIGN_ATHANTO_CHART
        x=1; y=8; /* Verified Athanto PokéNav section: Chamomile Town */
        break;
#endif
#endif
#ifdef XGBA_CAMPAIGN_UNBOUND
    case XGBA_UNBOUND:
#endif
#if defined(XGBA_CAMPAIGN_MONOMYTH) || defined(XGBA_CAMPAIGN_UNBOUND)
        cursor->invisible=TRUE; /* landing raster, not a regional chart */
        return;
#endif
    case XGBA_ROCKET:
#ifdef XGBA_WHOLE_ROCKET_HOP
        cursor->invisible=TRUE;
        return;
#endif
        x=6; y=3; /* H&S solo Johto chart: Ecruteak */
        break;
    case XGBA_JOHTO:
#ifdef XGBA_CAMPAIGN_JOHTO_STARTER
        x=13; y=11; /* H&S solo Johto chart: New Bark */
#else
        x=4; y=7; /* H&S solo Johto chart: Goldenrod */
#endif
        break;
    case XGBA_FIRERED:
        GetMapSecDimensions(MAPSEC_PALLET_TOWN,&x,&y,&width,&height);
        break;
    default:
        GetMapSecDimensions(sXgbaCampaignTown ? MAPSEC_OLDALE_TOWN : MAPSEC_LITTLEROOT_TOWN,
                            &x,&y,&width,&height);
        break;
    }
    sFlyMap->regionMap.cursorMovementFrameCounter = 0;
    cursor->x = (x+MAPCURSOR_X_MIN)*8+4;
    cursor->y = (y+MAPCURSOR_Y_MIN)*8+4;
    cursor->invisible = gXgbaCampaignFlyWitness[4] == 0;
}

static void XgbaCampaignSwapArt(void)
{
    u16 palette[48] = {0};
    u16 frame[16];
    bool8 valid = TRUE;
    gXgbaCampaignFlyWitness[4] = 0;
    /* All display layers are hidden until the gated VBlank. */
#ifdef XGBA_CAMPAIGN_ATHANTO_CHART
    const bool8 athanto = sXgbaCampaignPage==XGBA_MONOMYTH;
    SetBgMode(athanto ? 0 : 1);
    SetBgAttribute(2, BG_ATTR_CHARBASEINDEX, athanto ? 1 : 2);
    SetBgAttribute(2, BG_ATTR_SCREENSIZE, athanto ? 0 : 2);
    if (athanto)
    {
        SetGpuReg(REG_OFFSET_BG2HOFS,0);
        SetGpuReg(REG_OFFSET_BG2VOFS,0);
    }
#endif
    if (sXgbaCampaignPage == XGBA_HOENN || sXgbaCampaignPage == XGBA_FIRERED)
    {
        const struct RegionMapInfo *map = &gRegionMapInfos[
            sXgbaCampaignPage == XGBA_HOENN ? REGION_MAP_HOENN : REGION_MAP_KANTO];
        u32 paletteBytes = sXgbaCampaignPage == XGBA_HOENN ? sizeof(sRegionMapBg_Pal) : sizeof(sRegionMapKanto_Pal);
        DecompressDataWithHeaderVram(map->regionMapGfx, (u16 *)BG_CHAR_ADDR(2));
        DecompressDataWithHeaderVram(map->regionMapTilemap, (u16 *)BG_SCREEN_ADDR(28));
        CpuCopy16(map->regionMapPalette,palette,paletteBytes);
    }
#ifdef XGBA_CAMPAIGN_MONOMYTH
    else if (sXgbaCampaignPage==XGBA_MONOMYTH)
    {
#ifdef XGBA_CAMPAIGN_ATHANTO_CHART
        valid = XgbaCampaignCopyArt("new.athanto.gfx0.00", (void *)BG_CHAR_ADDR(1), 16384u, FALSE)
            && XgbaCampaignCopyArt("new.athanto.gfx1.00", (void *)BG_CHAR_ADDR(2), 16384u, FALSE)
            && XgbaCampaignCopyArt("new.athanto.grid.00", (void *)BG_SCREEN_ADDR(28), 2048u, FALSE)
            && XgbaCampaignCopyArt("new.athanto.palette.00", palette, sizeof(palette), FALSE);
#else
        valid = XgbaCampaignCopyArt("new.monooutside.preview_gfx.00", (void *)BG_CHAR_ADDR(2), 16384u, FALSE)
            && XgbaCampaignCopyArt("new.monooutside.preview_grid.00", (void *)BG_SCREEN_ADDR(28), 4096u, FALSE)
            && XgbaCampaignCopyArt("new.monooutside.preview_palette.00", palette, sizeof(palette), FALSE);
#endif
    }
#endif
#ifdef XGBA_CAMPAIGN_UNBOUND
    else if (sXgbaCampaignPage==XGBA_UNBOUND)
    {
        valid = XgbaCampaignCopyArt("new.shadowbase.preview_gfx.00", (void *)BG_CHAR_ADDR(2), 16384u, FALSE)
            && XgbaCampaignCopyArt("new.shadowbase.preview_grid.00", (void *)BG_SCREEN_ADDR(28), 4096u, FALSE)
            && XgbaCampaignCopyArt("new.shadowbase.preview_palette.00", palette, sizeof(palette), FALSE);
    }
#endif
    else
    {
        valid = XgbaCampaignCopyArt("hns.fly.johto.gfx.00", (u16 *)BG_CHAR_ADDR(2), 2656u, TRUE)
            && XgbaCampaignCopyArt("hns.fly.johto.grid.00", (u16 *)BG_SCREEN_ADDR(28), 568u, TRUE)
            && XgbaCampaignCopyArt("hns.fly.johto.palette.00", palette, 64u, FALSE);
    }
#ifdef XGBA_WHOLE_ROCKET_HOP
    if (sXgbaCampaignPage==XGBA_ROCKET)
    {
        const u16 bg=RGB(5,8,13);
        LoadPalette(&bg,0,2);
    }
#endif
    /* Only a real matching chart gets a cursor or becomes visible. */
    if (valid)
    {
        LoadPalette(palette, BG_PLTT_ID(7), sizeof(palette));
        gXgbaCampaignFlyWitness[4] = sXgbaCampaignPage+1u;
    }
    CpuCopy16(sRegionMapFramePal,frame,sizeof(frame));
    if (sXgbaCampaignPage == XGBA_ROCKET)
    {
        frame[3] = RGB(11,2,3);
        frame[4] = RGB(23,8,7);
        frame[15] = RGB(31,26,21);
    }
    LoadPalette(frame,BG_PLTT_ID(1),sizeof(frame));
    for (u32 i=0;i<MAX_SPRITES;++i)
        if (gSprites[i].inUse && gSprites[i].template==&sFlyDestIconSpriteTemplate)
            DestroySprite(&gSprites[i]);
    if (sFlyMap->regionMap.playerIconSprite != NULL)
    {
        sFlyMap->regionMap.playerIconSprite->callback=SpriteCallbackDummy;
        sFlyMap->regionMap.playerIconSprite->invisible=TRUE;
    }
    XgbaCampaignPositionMarker();
    XgbaCampaignDrawPage();
}
#endif

#ifdef XGBA_CAMPAIGN_MAP_ART
/* Called from the initial fade callback as well as later input.
 * While hidden the regular callback still runs sprites, OAM and BG copies. */
static bool8 XgbaCampaignTickScene(void)
{
    if (!sXgbaCampaignGate)
        return FALSE;
    if (sXgbaCampaignPhase == CAMPAIGN_HIDDEN && sXgbaCampaignArtPending)
    {
        sXgbaCampaignArtPending = FALSE;
        XgbaCampaignSwapArt();
        sXgbaCampaignVblanks = 0;
        sXgbaCampaignPhase = CAMPAIGN_WAIT_DMA;
    }
    else if (sXgbaCampaignPhase == CAMPAIGN_WAIT_DMA && sXgbaCampaignVblanks >= 2 &&
             !IsDma3ManagerBusyWithBgCopy())
    {
        if (sXgbaCampaignInitialFade)
        {
            BeginNormalPaletteFade(PALETTES_ALL, 0, 16, 0, RGB_BLACK);
            sFlyMap->state = 1;
            sXgbaCampaignInitialFade = FALSE;
        }
        sXgbaCampaignPhase = CAMPAIGN_SHOW_REQUEST;
    }
    return TRUE;
}
#endif

static bool8 XgbaCampaignHandleInput(void)
{
#ifdef XGBA_CAMPAIGN_MAP_ART
    if (XgbaCampaignTickScene())
        return TRUE;
#endif
    if ((gMain.newKeys & (L_BUTTON | R_BUTTON)) == L_BUTTON || (gMain.newKeys & (L_BUTTON | R_BUTTON)) == R_BUTTON)
    {
        sXgbaCampaignPage = (sXgbaCampaignPage + (JOY_NEW(L_BUTTON) ? XGBA_CAMPAIGNS - 1 : 1)) % XGBA_CAMPAIGNS;
        sXgbaCampaignTown = 0;
        sXgbaCampaignPicking = TRUE;
#ifdef XGBA_CAMPAIGN_MAP_ART
        XgbaCampaignHideScene();
        sXgbaCampaignArtPending = TRUE;
#else
        XgbaCampaignDrawPage();
#endif
        return TRUE;
    }
#ifdef XGBA_WHOLE_ROCKET_HOP
    if (gXgbaWholeRocketHop[1]==XGBA_HOP_VERSION)
        return TRUE; /* Host must commit then load exact native target, or leave source intact. */
#endif
    if (!sXgbaCampaignPicking)
        return FALSE;
    if (JOY_NEW(DPAD_UP | DPAD_DOWN) && sXgbaCampaignTowns[sXgbaCampaignPage][1].name != NULL)
    {
        sXgbaCampaignTown ^= 1;
#ifdef XGBA_CAMPAIGN_MAP_ART
        XgbaCampaignPositionMarker();
#endif
        XgbaCampaignDrawPage();
    }
    else if (JOY_NEW(A_BUTTON))
    {
        const struct XgbaCampaignTown *town = &sXgbaCampaignTowns[sXgbaCampaignPage][sXgbaCampaignTown];
#ifdef XGBA_WHOLE_ROCKET_HOP
        if (sXgbaCampaignPage==XGBA_ROCKET)
        {
            if (gXgbaWholeRocketHop[0]!=XGBA_HOP_ARMED || !CheckBagHasItem(ITEM_POTION,1))
            {
                sXgbaWholeRocketUnavailable=TRUE;
                ++gXgbaWholeRocketHop[4];
                XgbaCampaignDrawPage();
            }
            else
            {
                gXgbaWholeRocketHop[2]=XGBA_HOP_ROCKET;
                gXgbaWholeRocketHop[3]=ITEM_POTION;
                gXgbaWholeRocketHop[1]=XGBA_HOP_VERSION;
            }
            return TRUE;
        }
#endif
        if ((town->providerWorld >= 6u && gXgbaCampaignFlyWitness[4] != sXgbaCampaignPage+1u)
            || (sXgbaCampaignTown && !FlagGet(XGBA_FLY_VISITED + town->visitBit))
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
