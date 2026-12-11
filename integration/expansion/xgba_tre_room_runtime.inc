/*
 * Bounded room importer for the separate Emerald Burned Tower fixture.
 * Include only in an opted-in source adapter, after the existing page API.
 * This module copies authenticated data, not original script addresses.
 * Call from the field main loop, never inside an IRQ.
 */
#define TRE_WIDTH 18u
#define TRE_HEIGHT 19u
#define TRE_METATILES 64u
#define TRE_WORDS_PER_METATILE 12u
#define TRE_BG_PALETTE_WORDS (13u * 16u)
#define TRE_OBJ_BYTES (9u * 256u + 32u)

static EWRAM_DATA u16 sTreGrid[TRE_WIDTH * TRE_HEIGHT] = {0};
static EWRAM_DATA u16 sTreBorder[4] = {0};
static EWRAM_DATA u16 sTreLayers[TRE_METATILES * TRE_WORDS_PER_METATILE] = {0};
static EWRAM_DATA u16 sTreColours[TRE_BG_PALETTE_WORDS] = {0};
static EWRAM_DATA ALIGNED(4) u16 sTreNpcArt[TRE_OBJ_BYTES / 2u] = {0};
static EWRAM_DATA bool8 sTreLoaded = FALSE;
static EWRAM_DATA u8 sTreMapGroup = 0;
static EWRAM_DATA u8 sTreMapNum = 0;

static bool8 TreRead(const char *id, void *dest, u32 size)
{
    const u8 *data;
    if (XgbaExpansionPageAcquire(id, size) != size)
    {
        XgbaExpansionPageRelease();
        return FALSE;
    }
    data = XgbaExpansionPageData();
    if (data != NULL && dest != NULL)
        CpuCopy16(data, dest, size);
    XgbaExpansionPageRelease();
    return data != NULL;
}

void XgbaTreRoomReset(void)
{
    sTreLoaded = FALSE;
}

bool8 XgbaTreRoomStage(u8 group, u8 number)
{
    u32 i;
    XgbaTreRoomReset();
    if (!TreRead("tre.burned.map.00", sTreGrid, sizeof(sTreGrid))
     || !TreRead("tre.burned.border.00", sTreBorder, sizeof(sTreBorder))
     || !TreRead("tre.burned.layers.00", sTreLayers, sizeof(sTreLayers))
     || !TreRead("tre.burned.palette.00", sTreColours, sizeof(sTreColours))
     || !TreRead("tre.burned.npc.00", sTreNpcArt, sizeof(sTreNpcArt))
     || !TreRead("tre.burned.primary.00", NULL, XGBA_EXPANSION_PAGE_CAPACITY)
     || !TreRead("tre.burned.secondary.00", NULL, XGBA_EXPANSION_PAGE_CAPACITY))
        return FALSE;
    for (i = 0; i < TRE_WIDTH * TRE_HEIGHT; i++)
        if ((sTreGrid[i] & 0x3ffu) >= TRE_METATILES)
            return FALSE;
    for (i = 0; i < 4u; i++)
        if ((sTreBorder[i] & 0x3ffu) >= TRE_METATILES)
            return FALSE;
    for (i = 0; i < TRE_METATILES * TRE_WORDS_PER_METATILE; i++)
        if ((sTreLayers[i] >> 12) >= 13u)
            return FALSE;
    sTreMapGroup = group;
    sTreMapNum = number;
    sTreLoaded = TRUE;
    return TRUE;
}

const u16 *XgbaTreRoomBgWords(u8 group, u8 number, u16 metatile)
{
    if (!sTreLoaded || group != sTreMapGroup || number != sTreMapNum || metatile >= TRE_METATILES)
        return NULL;
    return sTreLayers + metatile * TRE_WORDS_PER_METATILE;
}

const u16 *XgbaTreRoomGrid(void) { return sTreLoaded ? sTreGrid : NULL; }
const u16 *XgbaTreRoomBorder(void) { return sTreLoaded ? sTreBorder : NULL; }
const u16 *XgbaTreRoomPalette(void) { return sTreLoaded ? sTreColours : NULL; }
const u16 *XgbaTreRoomNpcArt(void) { return sTreLoaded ? sTreNpcArt : NULL; }
