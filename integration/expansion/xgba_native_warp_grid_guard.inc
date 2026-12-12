/* Validated compiled map layout; gate before any destination/effects mutation. */
static bool8 XgbaNativeWarpGridFits(const struct MapLayout *layout)
{
    if (!layout || layout->width <= 0 || layout->height <= 0)
        return FALSE;
    if ((u32)layout->width > MAX_MAP_DATA_SIZE - MAP_OFFSET_W
     || (u32)layout->height > MAX_MAP_DATA_SIZE - MAP_OFFSET_H)
        return FALSE;
    return (u32)layout->width + MAP_OFFSET_W
        <= MAX_MAP_DATA_SIZE / ((u32)layout->height + MAP_OFFSET_H);
}
