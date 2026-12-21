/*
 * RHH pokeemerald-expansion: genuine native mGBA source-built game probe.
 *
 * This verifies the REAL expanding game CPU issued an XGBA guest MMIO fetch
 * into native EWRAM, using the existing shared provider. NOT merely a ROM
 * compile or fixture-generated visual and NOT map/Flash acceptance.
 * Included only in xgba_mgba_headless.c after save_native_frame().
 */
#ifndef XGBA_EXPANSION_NATIVE_H
#define XGBA_EXPANSION_NATIVE_H


enum {
    RHH_TRAINER_COUNT = 140,
    RHH_TRAINER_BYTES = 144,
    RHH_TRAINER_LAST_ID = 148,
    RHH_TRAINER_HASH = 152,
    RHH_TRAINER_GENERATION = 156,
    RHH_TRAINER_RESIDENT = 160,
    RHH_TRAINER_ATTEMPTS = 164,
    RHH_TRAINER_ATTEMPT_ID = 168,
    RHH_GFX_GRANTED = 524,
    RHH_GFX_RELEASED = 528,
    RHH_GFX_PENDING = 532,
    RHH_GFX_REFUSED = 536,
    RHH_TRAINER_PROOF_END = 540,
    RHH_PAGE_ADDRESS = 20,
    RHH_PAGE_RESIDENT = 40,
    RHH_PAGE_GENERATION = 36,
    RHH_MON_FRONT = 212,
    RHH_MON_BACK = 284,
    RHH_BATTLE_STARTED = 356,
    RHH_BATTLE_EXITS = 360,
    RHH_BATTLE_OUTCOME = 364,
    RHH_BATTLE_ACTIONS = 368,
    RHH_BATTLE_DAMAGED = 372,
    RHH_BATTLE_EXIT_LAYOUT = 376,
    RHH_BATTLE_EXIT_X = 380,
    RHH_BATTLE_EXIT_Y = 384,
    RHH_BATTLE_EXIT_MOVEMENTS = 388,
    RHH_BATTLE_CONTROLS = 392,
    RHH_BATTLE_REENTRY_MOVEMENTS = 396,
    RHH_LEASE_OWNER = 400,
    RHH_LEASE_FIELD = 404,
    RHH_LEASE_BATTLE = 408,
    RHH_LEASE_CROSS = 412,
    RHH_BATTLE_TURN = 416,
    RHH_BATTLE_PLAYER_HP = 420,
    RHH_BATTLE_OPPONENT_HP = 424,
    RHH_BATTLE_PLAYER_PP = 428,
    RHH_BATTLE_PLAYER_MET_LEVEL = 432,
    RHH_BATTLE_PLAYER_LEVEL = 436,
    RHH_PRESSURE_STATE = 440,
    RHH_PRESSURE_BYTES = 444,
    RHH_PRESSURE_BLOCKS = 448,
    RHH_PRESSURE_EXHAUSTED = 452,
    RHH_PRESSURE_FREE_RESTORED = 456,
    RHH_PRESSURE_GENERATION = 460,
    RHH_CHURN_SERIAL = 464,
    RHH_CHURN_LAYOUT = 468,
    RHH_CHURN_BYTES = 472,
    RHH_CHURN_HASH = 476,
    RHH_CHURN_EXTERNAL = 480,
    RHH_CHURN_GENERATION = 484,
    RHH_PRESSURE_PASSES = 488,
    RHH_CHURN_READY = 492,
    RHH_CHURN_READY_MOVES = 496,
    RHH_RESUME_MAP_STATE = 500,
    RHH_RESUME_MAP_LAYOUT = 504,
    RHH_RESUME_MAP_BYTES = 508,
    RHH_RESUME_MAP_HASH = 512,
    RHH_RESUME_MAP_EXTERNAL = 516,
    RHH_RESUME_MAP_GENERATION = 520,
    RHH_BATTLE_FLOW = 172,
    RHH_BATTLE_OPPONENT = 176,
    RHH_BATTLE_MAIN_FRAMES = 180,
    RHH_BATTLE_SPRITE_PIC = 184,
    RHH_BATTLE_SPRITE_ARRIVED = 188,
    RHH_BATTLE_SPRITE_VISIBLE = 192,
    RHH_BATTLE_FALLBACK_COUNT = 196,
    RHH_BATTLE_FALLBACK_HASH = 200,
    RHH_BATTLE_FALLBACK_ID = 204,
    RHH_BATTLE_FALLBACK_BYTES = 208
};

static uint32_t xgba_expansion_source_hash(const struct ResourceFile *resource,
                                            const char *prefix,
                                            uint32_t expected_bytes)
{
    uint32_t hash=2166136261u, seen=0u;
    for (unsigned i=0;i<resource->extra_count;++i) {
        const struct ExtraResourceFile *item=&resource->extra[i];
        if (strncmp(item->id,prefix,strlen(prefix)))
            continue;
        if (item->length>16384u || item->length>expected_bytes-seen)
            fail("RHH original map/tileset page exceeds bounded source");
        FILE *file=fopen(resource->path,"rb");
        if (!file || item->offset>INT64_MAX ||
            fseeko(file,(off_t)item->offset,SEEK_SET))
            fail("RHH native source page unavailable");
        for (uint64_t j=0;j<item->length;++j) {
            int byte=fgetc(file);
            if (byte==EOF) fail("RHH source page unexpectedly truncated");
            hash=(hash^(uint8_t)byte)*16777619u;
        }
        fclose(file);
        seen+=(uint32_t)item->length;
    }
    if (seen!=expected_bytes)
        fail("RHH native proof must cover complete original source asset bytes");
    return hash;
}

static void xgba_expansion_native_field_load(struct mCore *core,
           uint32_t probe, const char *target, const char *directory,
           const struct XgbaGbaDevice *device,
           const struct ResourceFile *resource, int enabled)
{
    /* Appended native witness begins after original 44-byte boot proof. */
    const uint32_t state=core->busRead32(core,probe+44u);
    const uint32_t layout=core->busRead32(core,probe+48u);
    const uint32_t used_map=core->busRead32(core,probe+52u);
    const uint32_t used_tiles=core->busRead32(core,probe+56u);
    const uint32_t actual_map=core->busRead32(core,probe+60u);
    const uint32_t actual_tiles=core->busRead32(core,probe+64u);
    const uint32_t map_bytes=core->busRead32(core,probe+68u);
    const uint32_t tile_bytes=core->busRead32(core,probe+72u);
    const uint32_t expected_layout=!strcmp(target,"emerald")?10u:481u;
    const uint32_t expected_tiles=!strcmp(target,"emerald")?16384u:20480u;
    char prefix[24];
    if (state!=3u || layout!=expected_layout ||
        !map_bytes || map_bytes>20480u || tile_bytes!=expected_tiles ||
        used_map!=(enabled?1u:0u) || used_tiles!=(enabled?1u:0u))
    {
        fprintf(stderr, "RHH_MAP_OBSERVED target=%s enabled=%d state=%u "
                "layout=%u expected_layout=%u map_used=%u tiles_used=%u "
                "map_bytes=%u tile_bytes=%u expected_tile_bytes=%u "
                "provider_reads=%u extra_pages=%u\\n",
                target,enabled,state,layout,expected_layout,used_map,
                used_tiles,map_bytes,tile_bytes,expected_tiles,
                device->successful_reads,resource->extra_count);
        fail("RHH original fieldmap and tile loading did not complete expected external/fallback path");
    }
    if (snprintf(prefix,sizeof(prefix),"rhh.m.%04x.",layout)>=(int)sizeof(prefix))
        fail("RHH map source ID format exceeds host space");
    const uint32_t expect_map=xgba_expansion_source_hash(resource,prefix,map_bytes);
    if (snprintf(prefix,sizeof(prefix),"rhh.p.%04x.",layout)>=(int)sizeof(prefix))
        fail("RHH tileset source ID format exceeds host space");
    const uint32_t expect_tiles=xgba_expansion_source_hash(resource,prefix,tile_bytes);
    if (actual_map!=expect_map)
        fail("RHH real map loader produced a different copied map grid from verified source pages");
    if (enabled && actual_tiles!=expect_tiles)
        fail("RHH real primary tileset path loaded VRAM different from verified source tiles");
    /* The smoke entrypoint loads only the map and primary tileset.
     * The manifest also contains secondary pages for gameplay, which must
     * not be counted as reads by this isolated loader. Derive the exact
     * number from the independently verified complete asset lengths. */
    const uint32_t expected_reads=1u+(map_bytes+16383u)/16384u+
                                      (tile_bytes+16383u)/16384u;
    if ((enabled && (device->successful_reads!=expected_reads ||
                     resource->reads!=expected_reads ||
                     device->failed_reads)) ||
        (!enabled && (device->successful_reads || resource->reads ||
                      device->failed_reads)))
        fail("RHH native original map or multi-page tile source reads do not match");
    /* Preserve LCD as genuine native engine continuation, NOT proof that the
     * smoke-loaded tiles are rendered as a playable map on the title screen. */
    core->setKeys(core,0u);
    for (unsigned i=0;i<240u;++i)
        core->runFrame(core);
    char path[1024];
    if (snprintf(path,sizeof(path),"%s/expansion-%s-%s.png",
                 directory,target,enabled?"enabled":"disabled") >= (int)sizeof(path))
        fail("RHH map native screenshot path exceeds limit");
    const void *pixels=NULL;
    size_t stride=0u;
    core->getPixels(core,&pixels,&stride);
    if (!pixels || stride<240u)
        fail("RHH source map native LCD framebuffer unattached");
    save_native_frame(core,path);
    printf("PASS_XGBA_RHH_NATIVE_REAL_FIELD_LOADER "
           "target=%s enabled=%d layout=%u map_bytes=%u tiles_bytes=%u "
           "map_source_used=%u tile_source_used=%u provider_reads=%u "
           "map_source_hash=%08x tiles_source_hash=%08x real_lcd=%s\n",
           target,enabled,layout,map_bytes,tile_bytes,used_map,used_tiles,
           device->successful_reads,actual_map,actual_tiles,path);
}

static void xgba_expansion_native_run(struct mCore *core, uint32_t probe,
        const char *target, const char *directory,
        const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled)
{
    if (!target || !directory || !probe ||
        probe < 0x02000000u || probe > 0x02040000u-44u ||
        (probe & 3u))
        fail("RHH expansion proof must be aligned actual game EWRAM");

    uint32_t marker=0;
    const char *required_id=NULL;
    if (!strcmp(target,"emerald")) {
        marker=0x454D5244u;
        required_id="expansion.emerald.bridge";
    } else if (!strcmp(target,"firered")) {
        marker=0x46525244u;
        required_id="expansion.firered.bridge";
    } else if (!strcmp(target,"leafgreen")) {
        marker=0x4C464752u;
        required_id="expansion.leafgreen.bridge";
    } else {
        fail("RHH unsupported game target requested for native proof");
    }
    if (strcmp(resource->id,required_id) || resource->length != 16384u)
        fail("RHH native provider resource does not match actual game target");
    if (resource->extra_count) {
        xgba_expansion_native_field_load(core,probe,target,directory,
                                         device,resource,enabled);
        return;
    }

    const uint32_t magic=core->busRead32(core,probe);
    const uint32_t variant=core->busRead32(core,probe+4u);
    const uint32_t state=core->busRead32(core,probe+8u);
    const uint32_t used=core->busRead32(core,probe+12u);
    const uint32_t valid=core->busRead32(core,probe+16u);
    const uint32_t destination=core->busRead32(core,probe+20u);
    if (magic != XGBA_R7_MMIO_MAGIC || variant != marker || state != 3u)
        fail("RHH engine boot did not complete its actual guest MMIO request");
    if (destination < 0x02000000u || destination > 0x02040000u-16384u ||
        (destination & 3u))
        fail("RHH external resource destination outside physical 256KiB EWRAM");
    if ((enabled && (used!=16384u || valid!=1u ||
        device->successful_reads!=1u || device->failed_reads ||
        resource->reads!=1u || resource->lookups!=1u)) ||
        (!enabled && (used || valid || device->successful_reads ||
        device->failed_reads || resource->reads || resource->lookups)))
        fail("RHH guest MMIO result differs from provider's verified read count");

    if (core->busRead32(core,probe+28u)!=16384u ||
        core->busRead32(core,probe+32u)!=0x18500u ||
        core->busRead32(core,probe+36u)<1u ||
        core->busRead32(core,probe+40u)!=(enabled?16384u:0u))
        fail("RHH expansion page ownership/heap capacity/lifetime invalid");

    uint8_t expected[16384];
    memset(expected,0xA5,sizeof(expected));
    if (enabled) {
        FILE *file=fopen(resource->path,"rb");
        if (!file || resource->offset > INT64_MAX ||
            fseeko(file,(off_t)resource->offset,SEEK_SET) ||
            fread(expected,1,sizeof(expected),file)!=sizeof(expected))
            fail("RHH provider payload cannot be independently verified");
        fclose(file);
    }
    for (unsigned i=0;i<16384u;++i)
        if (core->busRead8(core,destination+i)!=expected[i])
            fail("Actual expanded game EWRAM does not match external source bytes");

    core->setKeys(core,0u);
    for(unsigned i=0;i<650u;++i)
        core->runFrame(core);
    const uint32_t ticks=core->busRead32(core,probe+24u);
    /* The expanded framework runs its ordinary loop after fetch. Verify
     * its allocator, decompression and graphics lifecycle did NOT overwrite
     * the resident 16KiB page during that real engine activity. */
    for (unsigned i=0;i<16384u;++i)
        if (core->busRead8(core,destination+i)!=expected[i])
            fail("RHH original engine overwrote protected XGBA page after gameplay frames");
    if(ticks<100u)
        fail("RHH expanded game main loop did not continue after guest fetch");

    char path[1024];
    if (snprintf(path,sizeof(path),"%s/expansion-%s-%s.png",
                 directory,target,enabled?"enabled":"disabled") >= (int)sizeof(path))
        fail("RHH native LCD screenshot path too long");
    /* A missing render buffer must fail safely instead of crashing the host.
     * This is a REAL native mGBA LCD capture, not a substituted image. */
    const void *pixels=NULL;
    size_t stride=0u;
    core->getPixels(core,&pixels,&stride);
    if (!pixels || stride < 240u)
        fail("RHH native mGBA framebuffer not attached");
    save_native_frame(core,path);
    printf("PASS_XGBA_RHH_EXPANSION_NATIVE_GUEST_MMIO "
           "target=%s enabled=%d requests=%u bytes=%u "
           "continued_game_ticks=%u page_intact_after_frames=1 "
           "zero_disabled_reads=%d lcd=%s\n",
           target,enabled,device->successful_reads,used,ticks,
           !enabled?resource->reads==0:1,path);
}

/* Hash [start,start+length) of one exact source-owned extra resource. */
static uint32_t xgba_expansion_resource_slice_hash(
        const struct ResourceFile *resource, const char *id,
        uint32_t expected_bytes, uint32_t start, uint32_t length)
{
    for (unsigned i=0;i<resource->extra_count;++i) {
        const struct ExtraResourceFile *item=&resource->extra[i];
        if (strcmp(item->id,id))
            continue;
        if (item->length!=expected_bytes || start>expected_bytes ||
            length>expected_bytes-start || item->offset>INT64_MAX-start)
            fail("RHH Pokemon source page has unexpected size");
        FILE *file=fopen(resource->path,"rb");
        if (!file || fseeko(file,(off_t)(item->offset+start),SEEK_SET))
            fail("RHH Pokemon source page unavailable");
        uint32_t hash=2166136261u;
        for (uint32_t j=0;j<length;++j) {
            int byte=fgetc(file);
            if (byte==EOF) fail("RHH Pokemon source page truncated");
            hash=(hash^(uint8_t)byte)*16777619u;
        }
        fclose(file);
        return hash;
    }
    fail("RHH Pokemon source page not declared by the private manifest");
    return 0u;
}

static uint32_t xgba_expansion_vram_hash(struct mCore *core, uint32_t tile)
{
    uint32_t hash=2166136261u;
    for (uint32_t i=0;i<2048u;++i)
        hash=(hash^core->busRead8(core,0x06010000u+tile*32u+i))*16777619u;
    return hash;
}

/* Native acceptance for original Pokemon battle sprites. Runs after the
 * trainer proof in the same battle: waits for the guest's own latches
 * (buffer == VRAM == original palette), then asserts the front and back
 * witnesses against provider-owned source hashes and the real LCD. */
static void xgba_expansion_native_pokemon_battle(struct mCore *core,
        uint32_t probe, const char *target, const char *directory,
        const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled)
{
    /* Word indices inside each 18-field side block of the guest proof. */
    enum { F=212, B=284, ATT=0, ATTS=1, TR=2, TRS=3, TRB=4, TRH=5, TRG=6,
           TRR=7, FBC=8, FBS=9, FBB=10, FBH=11, OK=12, SPS=13, TILE=14,
           PAL=15, FRAME=16, LIVE=17 };
    const uint32_t base[2]={F,B};
    uint32_t v[2][18];
    for (unsigned frames=0;frames<4000u;++frames) {
        if (core->busRead32(core,probe+F+4u*OK) &&
            core->busRead32(core,probe+B+4u*OK))
            break;
        /* Intro text auto-advances; tap A only if it unexpectedly stalls. */
        core->setKeys(core,(frames>1500u && (frames%60u)<2u)?1u:0u);
        core->runFrame(core);
    }
    core->setKeys(core,0u);
    if (!core->busRead32(core,probe+F+4u*OK) ||
        !core->busRead32(core,probe+B+4u*OK))
        fail("RHH guest never latched original Pokemon battle sprites in VRAM");
    for (unsigned i=0;i<8u;++i)
        core->runFrame(core);
    for (unsigned side=0;side<2u;++side)
        for (unsigned i=0;i<18u;++i)
            v[side][i]=core->busRead32(core,probe+base[side]+4u*i);
    if (core->busRead32(core,probe+RHH_BATTLE_FLOW)!=2u ||
        !v[0][LIVE] || !v[1][LIVE])
        fail("RHH Pokemon battle sprites not on screen at LCD capture");
    /* Original lead species are Bulbasaur (player) and Geodude (opponent). */
    if (v[0][ATTS]!=74u || v[1][ATTS]!=1u || v[0][SPS]!=74u ||
        v[1][SPS]!=1u || v[0][ATT]<1u || v[1][ATT]<1u)
        fail("RHH Pokemon battle did not load the original Geodude/Bulbasaur sprites");
    if (core->busRead32(core,probe+RHH_PAGE_RESIDENT)!=0u)
        fail("RHH Pokemon battle left the external page lease resident");
    if (device->failed_reads)
        fail("RHH Pokemon battle provider reported a failed read");
    if (!v[0][PAL] || !v[1][PAL] || !v[0][FRAME] || v[0][FRAME]>2u ||
        v[1][FRAME]!=1u)
        fail("RHH Pokemon battle palette or VRAM witness invalid");
    const char *ids[2]={"rhh.mon.f.004a","rhh.mon.b.0001"};
    const uint32_t sizes[2]={4096u,2048u};
    uint32_t source_hash[2];
    for (unsigned side=0;side<2u;++side)
        source_hash[side]=xgba_expansion_resource_slice_hash(
            resource,ids[side],sizes[side],0u,sizes[side]);
    /* Host-side live VRAM check: tiles on the LCD equal an original frame. */
    uint32_t vram=xgba_expansion_vram_hash(core,v[0][TILE]);
    if (vram!=xgba_expansion_resource_slice_hash(resource,ids[0],4096u,0u,2048u) &&
        vram!=xgba_expansion_resource_slice_hash(resource,ids[0],4096u,2048u,2048u))
        fail("RHH opponent Pokemon VRAM tiles differ from the original source");
    vram=xgba_expansion_vram_hash(core,v[1][TILE]);
    if (vram!=xgba_expansion_resource_slice_hash(resource,ids[1],2048u,0u,2048u))
        fail("RHH player Pokemon VRAM tiles differ from the original source");
    if (enabled) {
        for (unsigned side=0;side<2u;++side) {
            if (v[side][TR]<1u || v[side][TR]>v[side][ATT] ||
                v[side][TRB]!=v[side][TR]*sizes[side] ||
                v[side][TRS]!=v[side][ATTS] || v[side][TRR]!=0u ||
                v[side][TRG]<1u || v[side][FBC])
                fail("RHH Pokemon battle external transfer witness invalid");
            if (v[side][TRH]!=source_hash[side])
                fail("RHH Pokemon battle sprite differs from verified source page");
        }
        if (device->successful_reads<=v[0][TR]+v[1][TR] ||
            resource->reads<=v[0][TR]+v[1][TR])
            fail("RHH Pokemon battle provider reads do not cover transfers");
    } else {
        if (device->successful_reads || resource->reads || resource->lookups)
            fail("RHH disabled Pokemon battle used the external provider");
        for (unsigned side=0;side<2u;++side) {
            if (v[side][TR] || v[side][TRB] || v[side][TRH])
                fail("RHH disabled Pokemon battle recorded an external transfer");
            if (v[side][FBC]<1u || v[side][FBS]!=v[side][ATTS] ||
                v[side][FBB]!=sizes[side] || v[side][FBH]!=source_hash[side])
                fail("RHH original Pokemon decompressor differs from verified source sprite");
        }
    }
    char path[1024];
    if (snprintf(path,sizeof(path),"%s/rhh-%s-pokemon-battle-%s.png",directory,
                 target,enabled?"external":"fallback")>=(int)sizeof(path))
        fail("RHH Pokemon battle screenshot path exceeds limit");
    const void *pixels=NULL;
    size_t stride=0u;
    core->getPixels(core,&pixels,&stride);
    if (!pixels || stride<240u)
        fail("RHH Pokemon battle LCD framebuffer unattached");
    save_native_frame(core,path);
    printf("PASS_XGBA_RHH_NATIVE_POKEMON_BATTLE target=%s enabled=%d "
           "front_species=%u back_species=%u front_transfers=%u "
           "back_transfers=%u front_hash=%08x back_hash=%08x "
           "front_source_hash=%08x back_source_hash=%08x "
           "front_fallbacks=%u back_fallbacks=%u front_palette=%08x "
           "back_palette=%08x provider_reads=%u lease_released=1 real_lcd=%s\n",
           target,enabled,v[0][SPS],v[1][SPS],v[0][TR],v[1][TR],
           enabled?v[0][TRH]:v[0][FBH],enabled?v[1][TRH]:v[1][FBH],
           source_hash[0],source_hash[1],v[0][FBC],v[1][FBC],
           v[0][PAL],v[1][PAL],device->successful_reads,path);
}

/* A DMA footprint (EWRAM is mirrored every 256 KiB) against [start,start+bytes). */
static int rhh_dma_footprint_hits(uint32_t source, uint32_t count,
                                  uint16_t reg, uint32_t start, uint32_t bytes)
{
    const uint64_t width=(reg&0x0400u)?4u:2u;
    const uint32_t mode=((uint32_t)reg>>7u)&3u;
    uint64_t low=source, high=(uint64_t)source+width;
    if (!count)
        return 1;
    if (mode==0u || mode==3u) {
        high=(uint64_t)source+(uint64_t)count*width;
    } else if (mode==1u) {
        const uint64_t back=((uint64_t)count-1u)*width;
        low=back>source?0u:(uint64_t)source-back;
    }
    if (low<0x02000000u) low=0x02000000u;
    if (high>0x03000000u) high=0x03000000u;
    if (low>=high)
        return 0;
    if (high-low>=0x40000u)
        return 1;
    const uint32_t first=(uint32_t)((low-0x02000000u)%0x40000u);
    const uint32_t last=first+(uint32_t)(high-low);
    const uint32_t dest=(start-0x02000000u)%0x40000u;
    if (last<=0x40000u)
        return first<dest+bytes && dest<last;
    return first<dest+bytes || dest<last-0x40000u;
}

/* True when any armed or running DMA channel still sources the range. */
static int rhh_dma_hits_range(struct mCore *core, uint32_t start, uint32_t bytes)
{
    const struct GBA *gba=(const struct GBA *)core->board;
    if (!gba)
        fail("RHH battle lifecycle cannot inspect native DMA channels");
    for (unsigned channel=0;channel<4u;++channel) {
        const struct GBADMA *dma=&gba->memory.dma[channel];
        if (!(dma->reg&0x8000u) &&
            !(gba->memory.activeDMA==(int)channel && dma->nextCount>0))
            continue;
        const uint32_t count=dma->nextCount>0?(uint32_t)dma->nextCount:
            dma->count>0?(uint32_t)dma->count:channel==3u?65536u:16384u;
        if (rhh_dma_footprint_hits(dma->source,count,dma->reg,start,bytes) ||
            rhh_dma_footprint_hits(dma->nextSource,count,dma->reg,start,bytes))
            return 1;
    }
    return 0;
}

static void rhh_lifecycle_dump(struct mCore *core, uint32_t probe,
                               const char *what);

/* Runs one real frame with the given physical keys, then proves no DMA
 * channel dangles on the leased 16 KiB page. */
static void rhh_lifecycle_frame(struct mCore *core, uint32_t probe,
                                uint32_t keys, unsigned *dma_checks)
{
    const uint32_t page=core->busRead32(core,probe+RHH_PAGE_ADDRESS);
    if ((page&3u) || page<0x02000000u || page>0x02040000u-16384u)
        fail("RHH lifecycle external page is not inside actual game EWRAM");
    core->setKeys(core,keys);
    core->runFrame(core);
    /* Page generations only advance; a smaller value is a stale lease. */
    static uint32_t last_generation;
    const uint32_t generation=core->busRead32(core,probe+RHH_PAGE_GENERATION);
    if (generation<last_generation)
        fail("RHH page generation moved backwards (stale lease generation)");
    last_generation=generation;
    if (core->busRead32(core,probe+RHH_GFX_PENDING)!=
        core->busRead32(core,probe+RHH_GFX_GRANTED)-core->busRead32(core,probe+RHH_GFX_RELEASED))
        fail("RHH graphics lease accounting is inconsistent");
    /* A resident or owned lease legitimately feeds in-flight copies; only a
     * released lease may have no DMA source left on it. */
    if (!core->busRead32(core,probe+RHH_PAGE_RESIDENT) &&
        !core->busRead32(core,probe+RHH_LEASE_OWNER)) {
        if (rhh_dma_hits_range(core,page,16384u)) {
            rhh_lifecycle_dump(core,probe,"released lease DMA scan");
            fail("RHH battle lifecycle left a DMA source on the released page lease");
        }
        ++*dma_checks;
    }
}

/* Prints every lifecycle counter to stderr so a native failure is diagnosable. */
static void rhh_lifecycle_dump(struct mCore *core, uint32_t probe,
                               const char *what)
{
    const struct GBA *gba=(const struct GBA *)core->board;
    fprintf(stderr,"RHH lifecycle state at '%s': flow=%u started=%u exits=%u "
            "outcome=%u actions=%u damaged=%u controls=%u resident=%u owner=%u "
            "cross=%u field=%u battle=%u reentry_moves=%u exit_moves=%u "
            "sprite_arrived=%u sprite_visible=%u page=%08x\n",what,
            core->busRead32(core,probe+RHH_BATTLE_FLOW),
            core->busRead32(core,probe+RHH_BATTLE_STARTED),
            core->busRead32(core,probe+RHH_BATTLE_EXITS),
            core->busRead32(core,probe+RHH_BATTLE_OUTCOME),
            core->busRead32(core,probe+RHH_BATTLE_ACTIONS),
            core->busRead32(core,probe+RHH_BATTLE_DAMAGED),
            core->busRead32(core,probe+RHH_BATTLE_CONTROLS),
            core->busRead32(core,probe+RHH_PAGE_RESIDENT),
            core->busRead32(core,probe+RHH_LEASE_OWNER),
            core->busRead32(core,probe+RHH_LEASE_CROSS),
            core->busRead32(core,probe+RHH_LEASE_FIELD),
            core->busRead32(core,probe+RHH_LEASE_BATTLE),
            core->busRead32(core,probe+RHH_BATTLE_REENTRY_MOVEMENTS),
            core->busRead32(core,probe+RHH_BATTLE_EXIT_MOVEMENTS),
            core->busRead32(core,probe+RHH_BATTLE_SPRITE_ARRIVED),
            core->busRead32(core,probe+RHH_BATTLE_SPRITE_VISIBLE),
            core->busRead32(core,probe+RHH_PAGE_ADDRESS));
    fprintf(stderr,"RHH battle progress: turn=%u player_hp=%u opponent_hp=%u "
            "player_pp=%u met_level=%u player_level=%u\n",
            core->busRead32(core,probe+RHH_BATTLE_TURN),
            core->busRead32(core,probe+RHH_BATTLE_PLAYER_HP),
            core->busRead32(core,probe+RHH_BATTLE_OPPONENT_HP),
            core->busRead32(core,probe+RHH_BATTLE_PLAYER_PP),
            core->busRead32(core,probe+RHH_BATTLE_PLAYER_MET_LEVEL),
            core->busRead32(core,probe+RHH_BATTLE_PLAYER_LEVEL));
    if (gba)
        for (unsigned c=0;c<4u;++c)
            fprintf(stderr,"RHH dma%u reg=%04x src=%08x next=%08x count=%d\n",c,
                    gba->memory.dma[c].reg,gba->memory.dma[c].source,
                    gba->memory.dma[c].nextSource,(int)gba->memory.dma[c].count);
}

/* Lease and DMA must be idle between phases: nothing resident, no owner and
 * no acquire ever took over a lease still held by the other subsystem. */
static void rhh_lifecycle_idle(struct mCore *core, uint32_t probe,
                               unsigned *dma_checks, const char *what)
{
    for (unsigned i=0;i<30u &&
         (core->busRead32(core,probe+RHH_PAGE_RESIDENT) ||
          core->busRead32(core,probe+RHH_LEASE_OWNER) ||
          core->busRead32(core,probe+RHH_GFX_PENDING));++i)
        rhh_lifecycle_frame(core,probe,0u,dma_checks);
    if (core->busRead32(core,probe+RHH_PAGE_RESIDENT) ||
        core->busRead32(core,probe+RHH_LEASE_OWNER) ||
        core->busRead32(core,probe+RHH_LEASE_CROSS) ||
        core->busRead32(core,probe+RHH_GFX_PENDING)) {
        rhh_lifecycle_dump(core,probe,what);
        fail("RHH field/battle page lease ownership violated between lifecycle phases");
    }
}

/* The trainer and the two Pokemon occupy mutually exclusive intro phases.
 * Read the live witnesses separately, and reject a prior battle's counters. */
static int rhh_reentry_trainer_ready(struct mCore *core, uint32_t probe,
                                    uint32_t attempts_exit, uint32_t battle)
{
    return core->busRead32(core,probe+RHH_BATTLE_FLOW)==2u &&
           core->busRead32(core,probe+RHH_BATTLE_STARTED)==battle &&
           core->busRead32(core,probe+RHH_BATTLE_EXITS)==battle-1u &&
           core->busRead32(core,probe+RHH_TRAINER_ATTEMPTS)>attempts_exit &&
           core->busRead32(core,probe+RHH_BATTLE_SPRITE_ARRIVED) &&
           core->busRead32(core,probe+RHH_BATTLE_SPRITE_VISIBLE);
}

static int rhh_reentry_pokemon_ready(struct mCore *core, uint32_t probe,
                                    uint32_t front_exit, uint32_t back_exit, uint32_t battle)
{
    enum { ATT=0, OK=12, LIVE=17 };
    return core->busRead32(core,probe+RHH_BATTLE_FLOW)==2u &&
           core->busRead32(core,probe+RHH_BATTLE_STARTED)==battle &&
           core->busRead32(core,probe+RHH_BATTLE_EXITS)==battle-1u &&
           core->busRead32(core,probe+RHH_MON_FRONT+4u*ATT)>front_exit &&
           core->busRead32(core,probe+RHH_MON_BACK+4u*ATT)>back_exit &&
           core->busRead32(core,probe+RHH_MON_FRONT+4u*OK) &&
           core->busRead32(core,probe+RHH_MON_BACK+4u*OK) &&
           core->busRead32(core,probe+RHH_MON_FRONT+4u*LIVE) &&
           core->busRead32(core,probe+RHH_MON_BACK+4u*LIVE);
}

/* Continues the battle the previous proofs captured: a real menu action by
 * physical A presses, battle completion, return to the original map with real
 * player control, then a second original battle with the same sprite proof. */
static void xgba_expansion_native_battle_lifecycle(struct mCore *core,
        uint32_t probe, const char *target, const char *directory,
        const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled)
{
    enum { LIVE_LAYOUT=84, LIVE_FIRST=88, LIVE_X=92, LIVE_Y=96, LIVE_MOVES=100,
           LIVE_TRANSITIONS=104, LIVE_MAPS=108,
           M_ATT=0, M_ATTS=1, M_TR=2, M_TRS=3, M_TRB=4, M_TRH=5, M_TRG=6,
           M_TRR=7, M_FBC=8, M_FBS=9, M_FBB=10, M_FBH=11, M_OK=12,
           M_SPS=13, M_TILE=14, M_PAL=15, M_FRAME=16, M_LIVE=17 };
    unsigned dma_checks=0u;
    #define RHH_RD(offset) core->busRead32(core,probe+(offset))
    #define fail(message) (rhh_lifecycle_dump(core,probe,message),fail(message))
    if (RHH_RD(RHH_BATTLE_FLOW)!=2u || RHH_RD(RHH_BATTLE_STARTED)!=1u ||
        RHH_RD(RHH_BATTLE_EXITS)!=0u)
        fail("RHH battle lifecycle must start inside the first original battle");
    if (RHH_RD(RHH_LEASE_CROSS) || RHH_RD(RHH_LEASE_OWNER))
        fail("RHH first battle left or crossed a page lease owner");
    if (RHH_RD(RHH_BATTLE_PLAYER_MET_LEVEL)!=5u || RHH_RD(RHH_BATTLE_PLAYER_LEVEL)!=100u)
        fail("RHH trained fixture lead did not retain its legal met level");
    const uint32_t first_layout=RHH_RD(LIVE_FIRST);
    const uint32_t trainer_count1=RHH_RD(RHH_TRAINER_COUNT);
    const uint32_t trainer_hash1=RHH_RD(RHH_TRAINER_HASH);
    const uint32_t trainer_fb_hash1=RHH_RD(RHH_BATTLE_FALLBACK_HASH);
    uint32_t mon1[2][18];
    for (unsigned side=0;side<2u;++side)
        for (unsigned i=0;i<18u;++i)
            mon1[side][i]=RHH_RD((side?RHH_MON_BACK:RHH_MON_FRONT)+4u*i);
    if (enabled) {
        if (!RHH_RD(RHH_LEASE_FIELD) ||
            RHH_RD(RHH_LEASE_BATTLE)<trainer_count1+mon1[0][M_TR]+mon1[1][M_TR])
            fail("RHH battle leases are not attributed to field and battle owners");
    } else if (RHH_RD(RHH_LEASE_FIELD) || RHH_RD(RHH_LEASE_BATTLE)) {
        fail("RHH disabled provider was granted a field or battle lease");
    }

    /* Real action: tap the physical A button through the intro, FIGHT, the
     * move menu and every battle message until the engine leaves battle. */
    unsigned frame;
    for (frame=0;frame<12000u && !RHH_RD(RHH_BATTLE_EXITS);++frame)
        rhh_lifecycle_frame(core,probe,(frame%24u)<3u?1u:0u,&dma_checks);
    if (RHH_RD(RHH_BATTLE_EXITS)!=1u)
        fail("RHH original battle never completed and returned to the overworld");
    if (RHH_RD(RHH_BATTLE_OUTCOME)!=1u || RHH_RD(RHH_BATTLE_ACTIONS)<1u ||
        !RHH_RD(RHH_BATTLE_DAMAGED))
        fail("RHH battle did not complete through a real player move that won");
    const uint32_t outcome=RHH_RD(RHH_BATTLE_OUTCOME);
    const uint32_t actions=RHH_RD(RHH_BATTLE_ACTIONS);
    for (frame=0;frame<900u && !RHH_RD(RHH_BATTLE_CONTROLS);++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    if (!RHH_RD(RHH_BATTLE_CONTROLS))
        fail("RHH engine never released player controls after the battle");
    for (frame=0;frame<30u;++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    rhh_lifecycle_idle(core,probe,&dma_checks,"battle exit");
    if (RHH_RD(RHH_BATTLE_EXIT_LAYOUT)!=first_layout ||
        RHH_RD(LIVE_LAYOUT)!=first_layout || RHH_RD(LIVE_FIRST)!=first_layout)
        fail("RHH battle did not return to the original map");
    const uint32_t exit_x=RHH_RD(RHH_BATTLE_EXIT_X), exit_y=RHH_RD(RHH_BATTLE_EXIT_Y);
    const uint32_t exit_moves=RHH_RD(RHH_BATTLE_EXIT_MOVEMENTS);
    const uint32_t field_leases=RHH_RD(RHH_LEASE_FIELD);
    const uint32_t battle_leases=RHH_RD(RHH_LEASE_BATTLE);
    const uint32_t reads_after_exit=device->successful_reads;
    const uint32_t resource_reads_after_exit=resource->reads;
    if (RHH_RD(RHH_BATTLE_STARTED)!=1u)
        fail("RHH second battle began without real player movement");
    if (device->failed_reads)
        fail("RHH provider reported a failed read after the battle");
    char exit_path[1024];
    if (snprintf(exit_path,sizeof(exit_path),"%s/rhh-%s-battle-exit-%s.png",directory,
                 target,enabled?"external":"fallback")>=(int)sizeof(exit_path))
        fail("RHH battle exit screenshot path exceeds limit");
    save_native_frame(core,exit_path);

    /* The first battle may have loaded more Pokemon after its initial LCD
     * capture. Snapshot cumulative counts at the actual overworld boundary,
     * not at battle 1's intro, to require new transfers in battle 2. */
    const uint32_t attempts_exit=RHH_RD(RHH_TRAINER_ATTEMPTS);
    const uint32_t trainer_count_exit=RHH_RD(RHH_TRAINER_COUNT);
    const uint32_t trainer_bytes_exit=RHH_RD(RHH_TRAINER_BYTES);
    const uint32_t trainer_fb_exit=RHH_RD(RHH_BATTLE_FALLBACK_COUNT);
    const uint32_t generation_exit=RHH_RD(RHH_TRAINER_GENERATION);
    uint32_t mon_exit[2][18];
    for (unsigned side=0;side<2u;++side)
        for (unsigned i=0;i<18u;++i)
            mon_exit[side][i]=RHH_RD((side?RHH_MON_BACK:RHH_MON_FRONT)+4u*i);

    /* Real player control: physical D-pad moves the player; the guest starts
     * the second battle only after observing that movement. */
    static const uint32_t directions[4]={1u<<4,1u<<5,1u<<6,1u<<7};
    for (unsigned d=0;d<4u && RHH_RD(RHH_BATTLE_STARTED)==1u;++d) {
        for (frame=0;frame<24u && RHH_RD(RHH_BATTLE_STARTED)==1u;++frame)
            rhh_lifecycle_frame(core,probe,directions[d],&dma_checks);
        for (frame=0;frame<16u && RHH_RD(RHH_BATTLE_STARTED)==1u;++frame)
            rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    }
    if (RHH_RD(RHH_BATTLE_STARTED)!=2u ||
        RHH_RD(RHH_BATTLE_REENTRY_MOVEMENTS)<=exit_moves ||
        (RHH_RD(LIVE_X)==exit_x && RHH_RD(LIVE_Y)==exit_y))
        fail("RHH physical D-pad did not give the player control after battle");
    if (RHH_RD(LIVE_LAYOUT)!=first_layout)
        fail("RHH player left the original map before the second battle");

    /* The stock trainer slides in BEFORE the monsters are sent out. Observe
     * each sequence separately, while the corresponding sprite is live. Do
     * not press A through FIGHT trying to satisfy an impossible conjunction. */
    const uint32_t expected_pic=strcmp(target,"emerald")==0?11u:105u;
    for (frame=0;frame<4000u;++frame) {
        if (rhh_reentry_trainer_ready(core,probe,attempts_exit,2u))
            break;
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    }
    for (unsigned i=0;i<8u;++i)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    if (RHH_RD(RHH_BATTLE_FLOW)!=2u || RHH_RD(RHH_BATTLE_STARTED)!=2u ||
        RHH_RD(RHH_BATTLE_EXITS)!=1u || !RHH_RD(RHH_BATTLE_SPRITE_ARRIVED) ||
        !RHH_RD(RHH_BATTLE_SPRITE_VISIBLE))
        fail("RHH guest never re-entered an original battle from the overworld");
    if (RHH_RD(RHH_TRAINER_ATTEMPTS)<=attempts_exit ||
        RHH_RD(RHH_TRAINER_ATTEMPT_ID)!=expected_pic ||
        RHH_RD(RHH_BATTLE_SPRITE_PIC)!=expected_pic)
        fail("RHH second battle did not load the original trainer sprite again");
    if (RHH_RD(RHH_PAGE_RESIDENT) || RHH_RD(RHH_LEASE_OWNER) ||
        RHH_RD(RHH_LEASE_CROSS) || device->failed_reads)
        fail("RHH second trainer sprite left a lease or provider failure");
    if (enabled) {
        const uint32_t count=RHH_RD(RHH_TRAINER_COUNT);
        if (count<=trainer_count_exit ||
            RHH_RD(RHH_TRAINER_BYTES)-trainer_bytes_exit!=(count-trainer_count_exit)*2048u ||
            RHH_RD(RHH_TRAINER_LAST_ID)!=expected_pic ||
            RHH_RD(RHH_TRAINER_HASH)!=trainer_hash1 ||
            RHH_RD(RHH_TRAINER_GENERATION)<=generation_exit ||
            RHH_RD(RHH_BATTLE_FALLBACK_COUNT) || RHH_RD(RHH_TRAINER_RESIDENT))
            fail("RHH second trainer external tiles differ from the verified first battle");
    } else if (RHH_RD(RHH_TRAINER_COUNT) ||
               RHH_RD(RHH_BATTLE_FALLBACK_COUNT)<=trainer_fb_exit ||
               RHH_RD(RHH_BATTLE_FALLBACK_ID)!=expected_pic ||
               RHH_RD(RHH_BATTLE_FALLBACK_BYTES)!=2048u ||
               RHH_RD(RHH_BATTLE_FALLBACK_HASH)!=trainer_fb_hash1) {
        fail("RHH second trainer fallback differs from the verified first battle");
    }
    const uint32_t trainer_hash2=enabled?RHH_RD(RHH_TRAINER_HASH):RHH_RD(RHH_BATTLE_FALLBACK_HASH);
    char trainer_path[1024];
    if (snprintf(trainer_path,sizeof(trainer_path),"%s/rhh-%s-battle-reentry-trainer-%s.png",
                 directory,target,enabled?"external":"fallback")>=(int)sizeof(trainer_path))
        fail("RHH battle reentry trainer screenshot path exceeds limit");
    save_native_frame(core,trainer_path);

    /* Now allow the original send-out animation. Trainer visibility is no
     * longer required: both Pokemon must instead be live in OBJ VRAM. */
    for (frame=0;frame<4000u;++frame) {
        if (RHH_RD(RHH_BATTLE_ACTIONS)!=actions || RHH_RD(RHH_BATTLE_EXITS)!=1u)
            fail("RHH second battle advanced past initial send-out without sprite proof");
        if (rhh_reentry_pokemon_ready(core,probe,mon_exit[0][M_ATT],mon_exit[1][M_ATT],2u))
            break;
        rhh_lifecycle_frame(core,probe,(frame>1500u && (frame%60u)<2u)?1u:0u,&dma_checks);
    }
    for (unsigned i=0;i<8u;++i)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    if (RHH_RD(RHH_BATTLE_FLOW)!=2u || RHH_RD(RHH_BATTLE_STARTED)!=2u ||
        RHH_RD(RHH_BATTLE_EXITS)!=1u || !RHH_RD(RHH_BATTLE_SPRITE_ARRIVED) ||
        RHH_RD(RHH_BATTLE_OUTCOME)!=0u || RHH_RD(RHH_BATTLE_ACTIONS)!=actions)
        fail("RHH second battle left its initial sprite sequence before capture");
    if (RHH_RD(RHH_PAGE_RESIDENT) || RHH_RD(RHH_LEASE_OWNER) ||
        RHH_RD(RHH_LEASE_CROSS) || device->failed_reads)
        fail("RHH second battle left a lease or provider failure");
    uint32_t mon2[2][18];
    for (unsigned side=0;side<2u;++side)
        for (unsigned i=0;i<18u;++i)
            mon2[side][i]=RHH_RD((side?RHH_MON_BACK:RHH_MON_FRONT)+4u*i);
    if (!mon2[0][M_OK] || !mon2[1][M_OK] || !mon2[0][M_LIVE] || !mon2[1][M_LIVE] ||
        mon2[0][M_SPS]!=74u || mon2[1][M_SPS]!=1u ||
        mon2[0][M_ATTS]!=74u || mon2[1][M_ATTS]!=1u ||
        mon2[0][M_ATT]<=mon_exit[0][M_ATT] || mon2[1][M_ATT]<=mon_exit[1][M_ATT] ||
        mon2[0][M_PAL]!=mon1[0][M_PAL] || mon2[1][M_PAL]!=mon1[1][M_PAL] ||
        !mon2[0][M_FRAME] || mon2[0][M_FRAME]>2u || mon2[1][M_FRAME]!=1u)
        fail("RHH second battle Pokemon sprites were not reloaded from the original species");
    /* The live OBJ tiles must again equal the verified original source. */
    uint32_t vram=xgba_expansion_vram_hash(core,mon2[1][M_TILE]);
    if (vram!=xgba_expansion_resource_slice_hash(resource,"rhh.mon.b.0001",2048u,0u,2048u))
        fail("RHH second battle player Pokemon VRAM differs from the original source");
    vram=xgba_expansion_vram_hash(core,mon2[0][M_TILE]);
    if (vram!=xgba_expansion_resource_slice_hash(resource,"rhh.mon.f.004a",4096u,0u,2048u) &&
        vram!=xgba_expansion_resource_slice_hash(resource,"rhh.mon.f.004a",4096u,2048u,2048u))
        fail("RHH second battle opponent Pokemon VRAM differs from the original source");
    const uint32_t sizes[2]={4096u,2048u};
    const uint32_t species[2]={74u,1u};
    if (enabled) {
        for (unsigned side=0;side<2u;++side) {
            const uint32_t *now=mon2[side], *prior=mon_exit[side];
            if (now[M_TR]<=prior[M_TR] || now[M_TRS]!=species[side] ||
                now[M_TRB]-prior[M_TRB]!=(now[M_TR]-prior[M_TR])*sizes[side] ||
                now[M_TRH]!=mon1[side][M_TRH] || now[M_TRG]<=prior[M_TRG] ||
                now[M_TRR] || now[M_FBC])
                fail("RHH second battle external transfers differ from the verified first battle");
        }
        if (RHH_RD(RHH_LEASE_BATTLE)<=battle_leases ||
            RHH_RD(RHH_LEASE_FIELD)<field_leases ||
            device->successful_reads<=reads_after_exit ||
            resource->reads<=resource_reads_after_exit)
            fail("RHH second battle leases were not granted to the battle owner");
    } else {
        if (device->successful_reads || resource->reads || resource->lookups ||
            RHH_RD(RHH_LEASE_FIELD) || RHH_RD(RHH_LEASE_BATTLE) ||
            RHH_RD(RHH_TRAINER_COUNT) || mon2[0][M_TR] || mon2[1][M_TR])
            fail("RHH disabled second battle used the external provider");
        for (unsigned side=0;side<2u;++side) {
            if (mon2[side][M_FBC]<=mon_exit[side][M_FBC] ||
                mon2[side][M_FBS]!=species[side] || mon2[side][M_FBB]!=sizes[side] ||
                mon2[side][M_FBH]!=mon1[side][M_FBH])
                fail("RHH second battle original decompressors differ from the verified first battle");
        }
    }
    if (rhh_dma_hits_range(core,RHH_RD(RHH_PAGE_ADDRESS),16384u))
        fail("RHH second battle left a dangling DMA source on the page lease");
    if (dma_checks<100u)
        fail("RHH lifecycle DMA lease scan did not cover the battle transitions");
    char path[1024];
    if (snprintf(path,sizeof(path),"%s/rhh-%s-battle-reentry-%s.png",directory,
                 target,enabled?"external":"fallback")>=(int)sizeof(path))
        fail("RHH battle reentry screenshot path exceeds limit");
    save_native_frame(core,path);
    printf("PASS_XGBA_RHH_NATIVE_BATTLE_EXIT_REENTRY target=%s enabled=%d "
           "battles=2 exits=1 outcome=%u actions=%u opponent_damaged=1 "
           "layout=%u exit_xy=%u,%u controls_unlocked=1 movements=%u "
           "field_leases=%u battle_leases=%u cross_owner=0 dma_dangling=0 "
           "dma_checks=%u trainer_hash=%08x front_hash=%08x back_hash=%08x "
           "front_palette=%08x back_palette=%08x provider_reads=%u "
           "lease_released=1 real_lcd=%s\n",
           target,enabled,outcome,actions,first_layout,exit_x,exit_y,
           RHH_RD(RHH_BATTLE_REENTRY_MOVEMENTS)-exit_moves,
           RHH_RD(RHH_LEASE_FIELD),RHH_RD(RHH_LEASE_BATTLE),dma_checks,
           trainer_hash2,
           enabled?mon2[0][M_TRH]:mon2[0][M_FBH],
           enabled?mon2[1][M_TRH]:mon2[1][M_FBH],
           mon2[0][M_PAL],mon2[1][M_PAL],device->successful_reads,path);

    /* Keep the accepted reentry proof above unchanged. Now finish battle 2
     * through real physical A presses and exercise the original allocator
     * under peak free-heap pressure in the unlocked overworld. */
    for (frame=0;frame<12000u && RHH_RD(RHH_BATTLE_EXITS)<2u;++frame)
        rhh_lifecycle_frame(core,probe,(frame%24u)<3u?1u:0u,&dma_checks);
    if (RHH_RD(RHH_BATTLE_EXITS)!=2u || RHH_RD(RHH_BATTLE_STARTED)!=2u ||
        RHH_RD(RHH_BATTLE_OUTCOME)!=1u || RHH_RD(RHH_BATTLE_ACTIONS)<=actions)
        fail("RHH allocator pressure requires a second real victory and field return");
    /* Allocating/filling the actual ARM heap can span multiple LCD frames.
     * A running witness is not completed evidence. */
    for (frame=0;frame<900u && RHH_RD(RHH_PRESSURE_STATE)<2u;++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    if (RHH_RD(RHH_PRESSURE_STATE)!=2u || RHH_RD(RHH_PRESSURE_PASSES)!=1u || !RHH_RD(RHH_BATTLE_CONTROLS) ||
        RHH_RD(LIVE_LAYOUT)!=first_layout || RHH_RD(RHH_BATTLE_EXIT_LAYOUT)!=first_layout ||
        RHH_RD(RHH_PRESSURE_BYTES)<16384u || !RHH_RD(RHH_PRESSURE_BLOCKS) ||
        !RHH_RD(RHH_PRESSURE_EXHAUSTED) ||
        RHH_RD(RHH_PRESSURE_FREE_RESTORED)!=RHH_RD(RHH_PRESSURE_BYTES) ||
        RHH_RD(RHH_PRESSURE_GENERATION)!=RHH_RD(RHH_PAGE_GENERATION)) {
        fprintf(stderr,"RHH allocator pressure: state=%u bytes=%u blocks=%u exhausted=%u restored=%u pressure_gen=%u live_gen=%u\n",
                RHH_RD(RHH_PRESSURE_STATE),RHH_RD(RHH_PRESSURE_BYTES),
                RHH_RD(RHH_PRESSURE_BLOCKS),RHH_RD(RHH_PRESSURE_EXHAUSTED),
                RHH_RD(RHH_PRESSURE_FREE_RESTORED),RHH_RD(RHH_PRESSURE_GENERATION),
                RHH_RD(RHH_PAGE_GENERATION));
        fail("RHH original allocator exhaustion and recovery unverified");
    }
    rhh_lifecycle_idle(core,probe,&dma_checks,"second exit allocator pressure");
    if (device->failed_reads || (!enabled && (device->successful_reads || resource->reads || resource->lookups)))
        fail("RHH provider read contract failed during second battle exit");
    const uint32_t page=RHH_RD(RHH_PAGE_ADDRESS);
    for (uint32_t i=0;i<16384u;++i)
        if (core->busRead8(core,page+i)!=0xA5u)
            fail("RHH original allocator touched the released 16-KiB lease");
    if (rhh_dma_hits_range(core,page,16384u))
        fail("RHH allocator pressure left a DMA source on the released lease");
    for (frame=0;frame<30u;++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    rhh_lifecycle_idle(core,probe,&dma_checks,"continued field after allocator recovery");
    char pressure_path[1024];
    if (snprintf(pressure_path,sizeof(pressure_path),"%s/rhh-%s-battle-pressure-exit-%s.png",
                 directory,target,enabled?"external":"fallback")>=(int)sizeof(pressure_path))
        fail("RHH allocator pressure screenshot path exceeds limit");
    save_native_frame(core,pressure_path);
    printf("PASS_XGBA_RHH_NATIVE_BATTLE_ALLOCATOR_PRESSURE target=%s enabled=%d "
           "battles=2 exits=2 outcome=1 actions=%u allocator_bytes=%u allocator_blocks=%u "
           "allocator_exhausted=1 allocator_restored_bytes=%u lease_untouched=1 "
           "cross_owner=0 dma_dangling=0 dma_checks=%u real_lcd=%s\n",
           target,enabled,RHH_RD(RHH_BATTLE_ACTIONS),RHH_RD(RHH_PRESSURE_BYTES),
           RHH_RD(RHH_PRESSURE_BLOCKS),RHH_RD(RHH_PRESSURE_FREE_RESTORED),
           dma_checks,pressure_path);
    /* Repeated genuine connection transitions AFTER both victories and
     * allocator recovery. Stop key input immediately on the observed new
     * layout to avoid wandering into unrelated maps or encounters. */
    const uint32_t route_layout=strcmp(target,"emerald")==0?17u:492u;
    const uint32_t lane_min=strcmp(target,"emerald")==0?10u:12u;
    const uint32_t transitions0=RHH_RD(LIVE_TRANSITIONS);
    const uint32_t serial0=RHH_RD(RHH_CHURN_SERIAL);
    const uint32_t maps0=RHH_RD(LIVE_MAPS);
    const uint32_t field_grants0=RHH_RD(RHH_LEASE_FIELD);
    const uint32_t battle_grants0=RHH_RD(RHH_LEASE_BATTLE);
    uint32_t map_hash[2]={0u,0u};
    /* Align from the actual post-battle position while still in town.
     * Stop after each observed tile movement; never write coordinates. */
    for (unsigned step=0;step<12u;++step) {
        uint32_t x=RHH_RD(LIVE_X);
        if (x>=lane_min && x<=lane_min+1u)
            break;
        for (frame=0;frame<40u && RHH_RD(LIVE_X)==x;++frame)
            rhh_lifecycle_frame(core,probe,1u<<(x<lane_min?4u:5u),&dma_checks);
        for (frame=0;frame<16u;++frame)
            rhh_lifecycle_frame(core,probe,0u,&dma_checks);
        if (RHH_RD(LIVE_X)==x || RHH_RD(LIVE_LAYOUT)!=first_layout)
            fail("RHH map churn couldn't align to the original town exit");
    }
    if (RHH_RD(LIVE_X)<lane_min || RHH_RD(LIVE_X)>lane_min+1u)
        fail("RHH map churn didn't reach the pinned exit lane");
    for (unsigned hop=0;hop<8u;++hop) {
        const uint32_t from=(hop&1u)?route_layout:first_layout;
        const uint32_t to=(hop&1u)?first_layout:route_layout;
        const uint32_t moves=RHH_RD(LIVE_MOVES);
        const uint32_t transitions=RHH_RD(LIVE_TRANSITIONS);
        const uint32_t serial=RHH_RD(RHH_CHURN_SERIAL);
        const uint32_t generation=RHH_RD(RHH_PAGE_GENERATION);
        const uint32_t maps=RHH_RD(LIVE_MAPS);
        const uint32_t grants=RHH_RD(RHH_LEASE_FIELD);
        const unsigned reads=device->successful_reads;
        if (RHH_RD(LIVE_LAYOUT)!=from)
            fail("RHH map churn started a transition in the wrong layout");
        for (frame=0;frame<360u && RHH_RD(LIVE_LAYOUT)==from;++frame)
            rhh_lifecycle_frame(core,probe,1u<<((hop&1u)?7u:6u),&dma_checks);
        for (frame=0;frame<30u;++frame)
            rhh_lifecycle_frame(core,probe,0u,&dma_checks);
        rhh_lifecycle_idle(core,probe,&dma_checks,"map churn connection");
        fprintf(stderr,"RHH map churn hop=%u expected=%u actual=%u xy=%u,%u "
                "serial=%u generation=%u maps=%u external=%u\n",hop,to,
                RHH_RD(LIVE_LAYOUT),RHH_RD(LIVE_X),RHH_RD(LIVE_Y),
                RHH_RD(RHH_CHURN_SERIAL),RHH_RD(RHH_PAGE_GENERATION),
                RHH_RD(LIVE_MAPS),RHH_RD(RHH_CHURN_EXTERNAL));
        if (RHH_RD(LIVE_LAYOUT)!=to || RHH_RD(LIVE_TRANSITIONS)!=transitions+1u ||
            RHH_RD(LIVE_MOVES)<=moves || RHH_RD(RHH_CHURN_SERIAL)<=serial ||
            RHH_RD(RHH_CHURN_LAYOUT)!=to || RHH_RD(RHH_CHURN_GENERATION)<=generation ||
            RHH_RD(RHH_CHURN_GENERATION)>RHH_RD(RHH_PAGE_GENERATION) ||
            RHH_RD(RHH_CHURN_EXTERNAL)!=(uint32_t)enabled ||
            RHH_RD(RHH_BATTLE_STARTED)!=2u || RHH_RD(RHH_BATTLE_EXITS)!=2u ||
            RHH_RD(RHH_LEASE_BATTLE)!=battle_grants0)
            fail("RHH map churn missing a fresh original map/cache generation");
        char map_id[24];
        snprintf(map_id,sizeof(map_id),"rhh.m.%04x.",to);
        const uint32_t bytes=RHH_RD(RHH_CHURN_BYTES);
        if (!bytes || (bytes&1u) || bytes>65536u)
            fail("RHH map churn invalid original map byte count");
        const uint32_t hash=xgba_expansion_source_hash(resource,map_id,bytes);
        if (hash!=RHH_RD(RHH_CHURN_HASH) ||
            (hop>=2u && hash!=map_hash[hop&1u]))
            fail("RHH map churn actual backup grid differs from authentic source");
        map_hash[hop&1u]=hash;
        if (enabled ? (RHH_RD(LIVE_MAPS)<=maps || RHH_RD(RHH_LEASE_FIELD)<=grants ||
                       device->successful_reads<=reads) :
                      (RHH_RD(LIVE_MAPS) || RHH_RD(RHH_LEASE_FIELD) ||
                       device->successful_reads || resource->reads || resource->lookups))
            fail("RHH map churn provider mode or field lease contract failed");
        if (device->failed_reads || rhh_dma_hits_range(core,page,16384u))
            fail("RHH map churn provider failure or dangling DMA");
        for (uint32_t i=0;i<16384u;++i)
            if (core->busRead8(core,page+i)!=0xA5u)
                fail("RHH map churn released page sentinel corrupted");
        if (hop>=6u) {
            char churn_path[1024];
            if (snprintf(churn_path,sizeof(churn_path),"%s/rhh-%s-battle-map-churn-%s-%s.png",
                         directory,target,(hop&1u)?"town":"route",
                         enabled?"external":"fallback")>=(int)sizeof(churn_path))
                fail("RHH map churn screenshot path exceeds limit");
            save_native_frame(core,churn_path);
        }
    }
    printf("PASS_XGBA_RHH_NATIVE_BATTLE_MAP_CHURN target=%s enabled=%d "
           "round_trips=4 transitions=%u map_loads=%u source_maps=%u field_leases=%u "
           "route_hash=%08x town_hash=%08x cross_owner=0 dma_dangling=0 "
           "lease_intact=1 dma_checks=%u\n",target,enabled,
           RHH_RD(LIVE_TRANSITIONS)-transitions0,RHH_RD(RHH_CHURN_SERIAL)-serial0,
           RHH_RD(LIVE_MAPS)-maps0,RHH_RD(RHH_LEASE_FIELD)-field_grants0,
           map_hash[0],map_hash[1],dma_checks);
    /* A third original battle must follow the churn, after the original
     * field has stabilized. Capture fresh counters at this exact boundary,
     * not the earlier second-battle intro (which may have more loads). */
    for (frame=0;frame<300u && !RHH_RD(RHH_CHURN_READY);++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    if (!RHH_RD(RHH_CHURN_READY) || RHH_RD(LIVE_LAYOUT)!=first_layout ||
        RHH_RD(RHH_BATTLE_STARTED)!=2u || RHH_RD(RHH_BATTLE_EXITS)!=2u ||
        RHH_RD(RHH_CHURN_READY_MOVES)!=RHH_RD(LIVE_MOVES))
        fail("RHH post-churn field never stabilized for a third battle");
    rhh_lifecycle_idle(core,probe,&dma_checks,"post-churn field");
    const uint32_t churn_generation=RHH_RD(RHH_PAGE_GENERATION);
    const uint32_t churn_serial=RHH_RD(RHH_CHURN_SERIAL);
    const uint32_t churn_transitions=RHH_RD(LIVE_TRANSITIONS);
    const uint32_t churn_bytes=RHH_RD(RHH_CHURN_BYTES);
    if (RHH_RD(RHH_RESUME_MAP_STATE))
        fail("RHH resumed map audit ran before the third battle");
    const uint32_t churn_actions=RHH_RD(RHH_BATTLE_ACTIONS);
    const uint32_t churn_attempts=RHH_RD(RHH_TRAINER_ATTEMPTS);
    const uint32_t churn_trainer_count=RHH_RD(RHH_TRAINER_COUNT);
    const uint32_t churn_trainer_bytes=RHH_RD(RHH_TRAINER_BYTES);
    const uint32_t churn_trainer_fallback=RHH_RD(RHH_BATTLE_FALLBACK_COUNT);
    const uint32_t churn_battle_grants=RHH_RD(RHH_LEASE_BATTLE);
    const uint32_t churn_field_grants=RHH_RD(RHH_LEASE_FIELD);
    const uint32_t churn_provider_reads=device->successful_reads;
    const uint32_t churn_resource_reads=resource->reads;
    uint32_t mon_churn[2][18];
    for (unsigned side=0;side<2u;++side)
        for (unsigned i=0;i<18u;++i)
            mon_churn[side][i]=RHH_RD((side?RHH_MON_BACK:RHH_MON_FRONT)+4u*i);
    /* The north connection placed the player at the top of the town.
     * Move south through authentic collision (not into a new map). */
    for (frame=0;frame<120u && RHH_RD(RHH_BATTLE_STARTED)==2u;++frame)
        rhh_lifecycle_frame(core,probe,1u<<7,&dma_checks);
    if (RHH_RD(RHH_BATTLE_STARTED)!=3u ||
        RHH_RD(RHH_BATTLE_REENTRY_MOVEMENTS)<=RHH_RD(RHH_CHURN_READY_MOVES) ||
        RHH_RD(LIVE_LAYOUT)!=first_layout)
        fail("RHH real post-churn D-pad did not trigger battle 3");

    for (frame=0;frame<4000u;++frame) {
        if (rhh_reentry_trainer_ready(core,probe,churn_attempts,3u))
            break;
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    }
    for (frame=0;frame<8u;++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    if (!rhh_reentry_trainer_ready(core,probe,churn_attempts,3u) ||
        RHH_RD(RHH_TRAINER_ATTEMPT_ID)!=expected_pic ||
        RHH_RD(RHH_BATTLE_SPRITE_PIC)!=expected_pic)
        fail("RHH post-churn original trainer did not reach live sprite phase");
    if (enabled) {
        const uint32_t count=RHH_RD(RHH_TRAINER_COUNT);
        if (count<=churn_trainer_count ||
            RHH_RD(RHH_TRAINER_BYTES)-churn_trainer_bytes!=(count-churn_trainer_count)*2048u ||
            RHH_RD(RHH_TRAINER_LAST_ID)!=expected_pic ||
            RHH_RD(RHH_TRAINER_HASH)!=trainer_hash1 ||
            RHH_RD(RHH_TRAINER_GENERATION)<=churn_generation ||
            RHH_RD(RHH_TRAINER_RESIDENT) || RHH_RD(RHH_BATTLE_FALLBACK_COUNT))
            fail("RHH post-churn trainer external data is stale or incorrect");
    } else if (RHH_RD(RHH_TRAINER_COUNT) ||
               RHH_RD(RHH_BATTLE_FALLBACK_COUNT)<=churn_trainer_fallback ||
               RHH_RD(RHH_BATTLE_FALLBACK_ID)!=expected_pic ||
               RHH_RD(RHH_BATTLE_FALLBACK_BYTES)!=2048u ||
               RHH_RD(RHH_BATTLE_FALLBACK_HASH)!=trainer_fb_hash1)
        fail("RHH post-churn trainer ROM fallback is stale or incorrect");
    rhh_lifecycle_idle(core,probe,&dma_checks,"post-churn trainer");
    if (device->failed_reads || rhh_dma_hits_range(core,page,16384u))
        fail("RHH post-churn trainer left provider failure or dangling DMA");
    const uint32_t trainer_hash3=enabled?RHH_RD(RHH_TRAINER_HASH):RHH_RD(RHH_BATTLE_FALLBACK_HASH);
    char churn_trainer_path[1024];
    if (snprintf(churn_trainer_path,sizeof(churn_trainer_path),"%s/rhh-%s-battle-post-churn-trainer-%s.png",
                 directory,target,enabled?"external":"fallback")>=(int)sizeof(churn_trainer_path))
        fail("RHH post-churn trainer screenshot path exceeds limit");
    save_native_frame(core,churn_trainer_path);

    /* Require the new Pokemon sprite attempts, palettes, source hashes and
     * actual OBJ VRAM separately from the now-withdrawn trainer. */
    for (frame=0;frame<4000u;++frame) {
        if (RHH_RD(RHH_BATTLE_ACTIONS)!=churn_actions || RHH_RD(RHH_BATTLE_EXITS)!=2u)
            fail("RHH third battle advanced before live Pokemon sprite proof");
        if (rhh_reentry_pokemon_ready(core,probe,mon_churn[0][M_ATT],mon_churn[1][M_ATT],3u))
            break;
        rhh_lifecycle_frame(core,probe,(frame>1500u && (frame%60u)<2u)?1u:0u,&dma_checks);
    }
    for (frame=0;frame<8u;++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    if (!rhh_reentry_pokemon_ready(core,probe,mon_churn[0][M_ATT],mon_churn[1][M_ATT],3u) ||
        RHH_RD(RHH_BATTLE_ACTIONS)!=churn_actions || RHH_RD(RHH_BATTLE_OUTCOME)!=0u)
        fail("RHH third battle lacks fresh live Pokemon sprite witnesses");
    uint32_t mon3[2][18];
    for (unsigned side=0;side<2u;++side)
        for (unsigned i=0;i<18u;++i)
            mon3[side][i]=RHH_RD((side?RHH_MON_BACK:RHH_MON_FRONT)+4u*i);
    for (unsigned side=0;side<2u;++side) {
        const uint32_t *now=mon3[side], *prior=mon_churn[side];
        if (now[M_SPS]!=species[side] || now[M_ATTS]!=species[side] ||
            now[M_PAL]!=mon1[side][M_PAL] || !now[M_FRAME] || now[M_FRAME]>(side?1u:2u))
            fail("RHH post-churn original Pokemon identity, palette or frame mismatch");
        if (enabled) {
            if (now[M_TR]<=prior[M_TR] || now[M_TRS]!=species[side] ||
                now[M_TRB]-prior[M_TRB]!=(now[M_TR]-prior[M_TR])*sizes[side] ||
                now[M_TRH]!=mon1[side][M_TRH] || now[M_TRG]<=churn_generation ||
                now[M_TRR] || now[M_FBC])
                fail("RHH post-churn Pokemon external cache generation or source differs");
        } else if (now[M_TR] || now[M_FBC]<=prior[M_FBC] ||
                   now[M_FBS]!=species[side] || now[M_FBB]!=sizes[side] ||
                   now[M_FBH]!=mon1[side][M_FBH])
            fail("RHH post-churn fresh Pokemon fallback differs from original source");
    }
    vram=xgba_expansion_vram_hash(core,mon3[1][M_TILE]);
    if (vram!=xgba_expansion_resource_slice_hash(resource,"rhh.mon.b.0001",2048u,0u,2048u))
        fail("RHH post-churn player OBJ VRAM not authentic");
    vram=xgba_expansion_vram_hash(core,mon3[0][M_TILE]);
    if (vram!=xgba_expansion_resource_slice_hash(resource,"rhh.mon.f.004a",4096u,0u,2048u) &&
        vram!=xgba_expansion_resource_slice_hash(resource,"rhh.mon.f.004a",4096u,2048u,2048u))
        fail("RHH post-churn opponent OBJ VRAM not authentic");
    rhh_lifecycle_idle(core,probe,&dma_checks,"post-churn Pokemon");
    if (device->failed_reads || rhh_dma_hits_range(core,page,16384u) ||
        (enabled ? (RHH_RD(RHH_LEASE_BATTLE)<=churn_battle_grants ||
                    device->successful_reads<=churn_provider_reads ||
                    resource->reads<=churn_resource_reads) :
                   (RHH_RD(RHH_LEASE_FIELD) || RHH_RD(RHH_LEASE_BATTLE) ||
                    device->successful_reads || resource->reads || resource->lookups)))
        fail("RHH post-churn battle provider or lease contract failed");
    char churn_mons_path[1024];
    if (snprintf(churn_mons_path,sizeof(churn_mons_path),"%s/rhh-%s-battle-post-churn-pokemon-%s.png",
                 directory,target,enabled?"external":"fallback")>=(int)sizeof(churn_mons_path))
        fail("RHH post-churn Pokemon screenshot path exceeds limit");
    save_native_frame(core,churn_mons_path);
    const uint32_t pp3=RHH_RD(RHH_BATTLE_PLAYER_PP);
    const uint32_t battle_generation3=RHH_RD(RHH_PAGE_GENERATION);
    const unsigned battle_reads3=device->successful_reads;
    const unsigned battle_resources3=resource->reads;
    if (!pp3 || RHH_RD(RHH_BATTLE_PLAYER_MET_LEVEL)!=5u || RHH_RD(RHH_BATTLE_PLAYER_LEVEL)!=100u)
        fail("RHH post-churn battle lacks the original trained lead and usable move");

    /* Finish the battle through the actual menu, return to the original
     * field, and require a SECOND distinct allocator exhaustion/recovery. */
    for (frame=0;frame<12000u && RHH_RD(RHH_BATTLE_EXITS)<3u;++frame)
        rhh_lifecycle_frame(core,probe,(frame%24u)<3u?1u:0u,&dma_checks);
    if (RHH_RD(RHH_BATTLE_STARTED)!=3u || RHH_RD(RHH_BATTLE_EXITS)!=3u ||
        RHH_RD(RHH_BATTLE_OUTCOME)!=1u || !RHH_RD(RHH_BATTLE_DAMAGED) ||
        RHH_RD(RHH_BATTLE_ACTIONS)<=churn_actions || RHH_RD(RHH_BATTLE_PLAYER_PP)>=pp3)
        fail("RHH third original battle did not end in a real PP-consuming victory");
    for (frame=0;frame<900u && RHH_RD(RHH_PRESSURE_PASSES)<2u &&
         RHH_RD(RHH_PRESSURE_STATE)!=3u && RHH_RD(RHH_RESUME_MAP_STATE)!=3u;++frame)
        rhh_lifecycle_frame(core,probe,0u,&dma_checks);
    /* ResumeMap retains the already-authenticated grid; it does not invoke
     * InitMapLayoutData. Require a new audit of the live grid, tied to a
     * fresh source page lease (enabled) or ROM comparison (disabled), and
     * require that no transition or synthetic map reload has occurred. */
    fprintf(stderr,"RHH resumed map audit: state=%u layout=%u bytes=%u hash=%08x "
            "expected=%08x external=%u generation=%u battle_generation=%u "
            "serial=%u expected_serial=%u transitions=%u expected_transitions=%u\n",
            RHH_RD(RHH_RESUME_MAP_STATE),RHH_RD(RHH_RESUME_MAP_LAYOUT),
            RHH_RD(RHH_RESUME_MAP_BYTES),RHH_RD(RHH_RESUME_MAP_HASH),map_hash[1],
            RHH_RD(RHH_RESUME_MAP_EXTERNAL),RHH_RD(RHH_RESUME_MAP_GENERATION),
            battle_generation3,RHH_RD(RHH_CHURN_SERIAL),churn_serial,
            RHH_RD(LIVE_TRANSITIONS),churn_transitions);
    if (RHH_RD(RHH_RESUME_MAP_STATE)!=2u || RHH_RD(RHH_RESUME_MAP_LAYOUT)!=first_layout ||
        RHH_RD(RHH_RESUME_MAP_BYTES)!=churn_bytes || RHH_RD(RHH_RESUME_MAP_HASH)!=map_hash[1] ||
        RHH_RD(RHH_RESUME_MAP_EXTERNAL)!=(uint32_t)enabled ||
        RHH_RD(RHH_RESUME_MAP_GENERATION)<=battle_generation3 ||
        RHH_RD(RHH_RESUME_MAP_GENERATION)>RHH_RD(RHH_PAGE_GENERATION) ||
        RHH_RD(RHH_CHURN_SERIAL)!=churn_serial || RHH_RD(LIVE_TRANSITIONS)!=churn_transitions ||
        RHH_RD(RHH_CHURN_LAYOUT)!=first_layout || RHH_RD(RHH_CHURN_HASH)!=map_hash[1] ||
        RHH_RD(RHH_CHURN_EXTERNAL)!=(uint32_t)enabled ||
        (enabled && (RHH_RD(RHH_LEASE_FIELD)<=churn_field_grants ||
                     device->successful_reads<=battle_reads3 || resource->reads<=battle_resources3)))
        fail("RHH post-churn third battle did not authenticate the resumed town map");

    if (RHH_RD(RHH_PRESSURE_PASSES)!=2u || RHH_RD(RHH_PRESSURE_STATE)!=2u ||
        RHH_RD(RHH_PRESSURE_BYTES)<16384u || !RHH_RD(RHH_PRESSURE_BLOCKS) ||
        !RHH_RD(RHH_PRESSURE_EXHAUSTED) ||
        RHH_RD(RHH_PRESSURE_FREE_RESTORED)!=RHH_RD(RHH_PRESSURE_BYTES) ||
        RHH_RD(RHH_PRESSURE_GENERATION)!=RHH_RD(RHH_PAGE_GENERATION) ||
        RHH_RD(RHH_PRESSURE_GENERATION)<=battle_generation3 ||
        RHH_RD(RHH_BATTLE_EXIT_LAYOUT)!=first_layout || RHH_RD(LIVE_LAYOUT)!=first_layout ||
        !RHH_RD(RHH_BATTLE_CONTROLS))
        fail("RHH post-churn victory did not recover the original allocator and unlocked field");
    rhh_lifecycle_idle(core,probe,&dma_checks,"third battle exit and allocator recovery");
    if (device->failed_reads || rhh_dma_hits_range(core,page,16384u) ||
        (!enabled && (device->successful_reads || resource->reads || resource->lookups ||
                     RHH_RD(RHH_LEASE_FIELD) || RHH_RD(RHH_LEASE_BATTLE))))
        fail("RHH post-churn return violated provider/lease/DMA isolation");
    for (uint32_t i=0;i<16384u;++i)
        if (core->busRead8(core,page+i)!=0xA5u)
            fail("RHH third battle corrupted the released page sentinel");
    char churn_exit_path[1024];
    if (snprintf(churn_exit_path,sizeof(churn_exit_path),"%s/rhh-%s-battle-post-churn-exit-%s.png",
                 directory,target,enabled?"external":"fallback")>=(int)sizeof(churn_exit_path))
        fail("RHH post-churn exit screenshot path exceeds limit");
    save_native_frame(core,churn_exit_path);
    printf("PASS_XGBA_RHH_NATIVE_BATTLE_CACHE_CHURN target=%s enabled=%d "
           "battles=3 exits=3 outcome=1 actions=%u pressure_passes=2 "
           "allocator_bytes=%u allocator_restored_bytes=%u lease_intact=1 "
           "cross_owner=0 dma_dangling=0 fresh_sprites=1 map_restored=1 resumed_map_audited=1 "
           "trainer_hash=%08x front_hash=%08x back_hash=%08x "
           "front_palette=%08x back_palette=%08x town_hash=%08x dma_checks=%u\n",
           target,enabled,RHH_RD(RHH_BATTLE_ACTIONS),RHH_RD(RHH_PRESSURE_BYTES),
           RHH_RD(RHH_PRESSURE_FREE_RESTORED),trainer_hash3,
           enabled?mon3[0][M_TRH]:mon3[0][M_FBH],enabled?mon3[1][M_TRH]:mon3[1][M_FBH],
           mon3[0][M_PAL],mon3[1][M_PAL],RHH_RD(RHH_RESUME_MAP_HASH),dma_checks);
    #undef RHH_RD
    #undef fail
}

/* Final lifecycle contract: after repeated battles and map transitions no
 * page lease, graphics staging lease or DMA source remains outstanding. */
static void xgba_expansion_native_outstanding(struct mCore *core, uint32_t probe,
        const char *target, int enabled)
{
    #define RHH_RD(offset) core->busRead32(core,probe+(offset))
    const uint32_t page=RHH_RD(RHH_PAGE_ADDRESS);
    const uint32_t granted=RHH_RD(RHH_GFX_GRANTED);
    if (RHH_RD(RHH_PAGE_RESIDENT) || RHH_RD(RHH_LEASE_OWNER) || RHH_RD(RHH_LEASE_CROSS) ||
        RHH_RD(RHH_GFX_PENDING) || granted!=RHH_RD(RHH_GFX_RELEASED) ||
        rhh_dma_hits_range(core,page,16384u) || (!enabled && granted))
        fail("RHH lifecycle ended with an outstanding page lease, graphics lease or DMA");
    printf("PASS_XGBA_RHH_NATIVE_LIFECYCLE_QUIESCENT target=%s enabled=%d "
           "gfx_granted=%u gfx_released=%u gfx_pending=0 gfx_refused=%u "
           "page_resident=0 lease_owner=0 dma_dangling=0 page_generation=%u\n",
           target,enabled,granted,RHH_RD(RHH_GFX_RELEASED),RHH_RD(RHH_GFX_REFUSED),
           RHH_RD(RHH_PAGE_GENERATION));
    #undef RHH_RD
}

/* Native acceptance for the original RHH trainer battle graphics loader.
 * The guest alone reaches DecompressTrainerFrontPic; the host only observes
 * guest witnesses, provider counters and the real LCD. */
static void xgba_expansion_native_trainer_battle(struct mCore *core,
        uint32_t probe, const char *target, const char *directory,
        const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled)
{
    if (!target || !directory || probe<0x02000000u ||
        probe>0x02040000u-RHH_TRAINER_PROOF_END || (probe&3u))
        fail("RHH trainer battle proof must be aligned actual game EWRAM");
    /* The guest alone enters the original battle; wait (bounded by the
     * launcher frame budget) until its own witnesses report the real
     * trainer sprite on screen, then continue a few frames and re-check. */
    if (core->busRead32(core,probe+RHH_BATTLE_FLOW)!=2u ||
        !core->busRead32(core,probe+RHH_BATTLE_SPRITE_ARRIVED) ||
        !core->busRead32(core,probe+RHH_BATTLE_SPRITE_VISIBLE))
        fail("RHH guest never rendered an original trainer battle opponent sprite");
    core->setKeys(core,0u);
    for (unsigned i=0;i<8u;++i)
        core->runFrame(core);
    if (core->busRead32(core,probe+RHH_BATTLE_FLOW)!=2u ||
        !core->busRead32(core,probe+RHH_BATTLE_SPRITE_VISIBLE))
        fail("RHH trainer battle opponent sprite not on screen at LCD capture");
    const uint32_t attempts=core->busRead32(core,probe+RHH_TRAINER_ATTEMPTS);
    const uint32_t attempt_id=core->busRead32(core,probe+RHH_TRAINER_ATTEMPT_ID);
    const uint32_t count=core->busRead32(core,probe+RHH_TRAINER_COUNT);
    const uint32_t bytes=core->busRead32(core,probe+RHH_TRAINER_BYTES);
    const uint32_t last_id=core->busRead32(core,probe+RHH_TRAINER_LAST_ID);
    const uint32_t hash=core->busRead32(core,probe+RHH_TRAINER_HASH);
    const uint32_t generation=core->busRead32(core,probe+RHH_TRAINER_GENERATION);
    const uint32_t resident=core->busRead32(core,probe+RHH_TRAINER_RESIDENT);
    const uint32_t fallback_count=core->busRead32(core,probe+RHH_BATTLE_FALLBACK_COUNT);
    const uint32_t fallback_hash=core->busRead32(core,probe+RHH_BATTLE_FALLBACK_HASH);
    const uint32_t fallback_id=core->busRead32(core,probe+RHH_BATTLE_FALLBACK_ID);
    const uint32_t fallback_bytes=core->busRead32(core,probe+RHH_BATTLE_FALLBACK_BYTES);
    const uint32_t sprite_pic=core->busRead32(core,probe+RHH_BATTLE_SPRITE_PIC);
    const uint32_t opponent=core->busRead32(core,probe+RHH_BATTLE_OPPONENT);
    const uint32_t main_frames=core->busRead32(core,probe+RHH_BATTLE_MAIN_FRAMES);
    /* The pinned engine selects the version-specific original Hiker artwork. */
    const uint32_t expected_pic = strcmp(target,"emerald")==0 ? 11u : 105u;
    fprintf(stderr,"RHH battle witnesses: opponent=%u attempt=%u sprite=%u count=%u bytes=%u last=%u fallback=%u resident=%u generation=%u\n", opponent,attempt_id,sprite_pic,count,bytes,last_id,fallback_count,resident,generation);
    const uint32_t expected_opponent = strcmp(target,"emerald")==0 ? 1u : 87u;
    if (opponent!=expected_opponent || main_frames<1u || attempts<1u || attempt_id!=expected_pic ||
        sprite_pic!=expected_pic)
        fail("RHH trainer battle did not draw the original Hiker opponent");
    if (core->busRead32(core,probe+RHH_PAGE_RESIDENT)!=0u)
        fail("RHH trainer battle left the external page lease resident");
    if (device->failed_reads)
        fail("RHH trainer battle provider reported a failed read");
    char id[24];
    if (snprintf(id,sizeof(id),"rhh.trainer.%04x",attempt_id)>=(int)sizeof(id))
        fail("RHH trainer source ID format exceeds host space");
    const uint32_t source_hash=xgba_expansion_source_hash(resource,id,2048u);
    if (enabled) {
        if (count<1u || count>attempts || bytes!=count*2048u || last_id!=expected_pic ||
            resident!=0u || generation<1u || fallback_count)
            fail("RHH trainer battle external transfer witness invalid");
        if (hash!=source_hash)
            fail("RHH trainer battle sprite differs from verified source page");
        if (device->successful_reads<=count || resource->reads<=count)
            fail("RHH trainer battle provider reads do not cover transfers");
    } else {
        if (count || bytes || hash || last_id || device->successful_reads ||
            resource->reads || resource->lookups)
            fail("RHH disabled trainer battle used the external provider");
        if (fallback_count<1u || fallback_id!=expected_pic || fallback_bytes!=2048u ||
            fallback_hash!=source_hash)
            fail("RHH original fallback decompressor differs from verified source sprite");
    }
    char path[1024];
    if (snprintf(path,sizeof(path),"%s/rhh-%s-trainer-battle-%s.png",directory,
                 target,enabled?"external":"fallback")>=(int)sizeof(path))
        fail("RHH trainer battle screenshot path exceeds limit");
    const void *pixels=NULL;
    size_t stride=0u;
    core->getPixels(core,&pixels,&stride);
    if (!pixels || stride<240u)
        fail("RHH trainer battle LCD framebuffer unattached");
    save_native_frame(core,path);
    printf("PASS_XGBA_RHH_NATIVE_TRAINER_BATTLE target=%s enabled=%d "
           "attempts=%u attempt_id=%u transfers=%u trainer_bytes=%u "
           "trainer_id=%u trainer_hash=%08x source_hash=%08x "
           "fallback_decodes=%u battle_frames=%u provider_reads=%u "
           "lease_released=1 real_lcd=%s\n",
           target,enabled,attempts,attempt_id,count,bytes,last_id,
           enabled?hash:fallback_hash,source_hash,fallback_count,main_frames,
           device->successful_reads,path);
    xgba_expansion_native_pokemon_battle(core,probe,target,directory,device,
                                         resource,enabled);
    xgba_expansion_native_battle_lifecycle(core,probe,target,directory,device,
                                           resource,enabled);
    xgba_expansion_native_outstanding(core,probe,target,enabled);
}

/* Even a refused corrupt save runs the authenticated synthetic boot-page
 * probe before original Flash validation. No real game pages may be read. */
static int xgba_expansion_corrupt_flash_refused(const uint32_t v[16],
        const struct XgbaGbaDevice *device, const struct ResourceFile *resource, int enabled)
{
    const unsigned boot_reads = enabled ? 1u : 0u;
    if (v[1] != 6u || v[2] != 2u || v[3] || v[4] || v[14] || v[15] ||
        device->failed_reads || device->successful_reads != boot_reads ||
        resource->lookups != boot_reads || resource->reads != boot_reads)
        return 0;
    for (unsigned i = 0; i < resource->extra_count; ++i)
        if (resource->extra[i].complete_reads)
            return 0;
    return 1;
}

/* A single process executes exactly one phase. The Python harness compares
 * witnesses and the real 128 KiB file across independent processes. */
static void xgba_expansion_native_flash(struct mCore *core,
        uint32_t battle, uint32_t flash, const char *phase, const char *target,
        const char *directory, const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled)
{
    const int writing = !strcmp(phase,"write"), corrupt = !strcmp(phase,"corrupt");
    uint32_t v[16];
    if (!target || (strcmp(target,"emerald") && strcmp(target,"firered") &&
                    strcmp(target,"leafgreen")))
        fail("RHH Flash phase needs a known original target");
    if (writing) {
        if (core->busRead32(core,flash) != 0x58464c31u ||
            core->busRead32(core,flash+4u) != 2u || core->busRead32(core,flash+8u))
            fail("RHH Flash write requires a native empty-file boot");
        xgba_expansion_native_trainer_battle(core,battle,target,directory,device,resource,enabled);
        core->setKeys(core,1u<<2); /* physical GBA SELECT */
        for (unsigned i=0;i<3u;++i) core->runFrame(core);
        core->setKeys(core,0u);
    }
    for (unsigned i=0;i<1800u;++i) {
        core->runFrame(core);
        for (unsigned j=0;j<16u;++j) v[j]=core->busRead32(core,flash+4u*j);
        if ((writing && v[1]==5u) || (corrupt && v[1]==6u) ||
            (!writing && !corrupt && v[15]==1u)) break;
    }
    if (!writing && !corrupt) {
        /* Let the cold-restarted original field draw and reacquire pages, then
         * capture its real LCD and require the witness to stay latched. */
        for (unsigned i=0;i<60u;++i) core->runFrame(core);
        for (unsigned j=0;j<16u;++j) v[j]=core->busRead32(core,flash+4u*j);
        char path[1024];
        if (snprintf(path,sizeof(path),"%s/rhh-%s-flash-cold-continue-%s.png",directory,
                     target,enabled?"external":"fallback")>=(int)sizeof(path))
            fail("RHH cold Continue screenshot path exceeds limit");
        const void *pixels=NULL;
        size_t stride=0u;
        core->getPixels(core,&pixels,&stride);
        if (!pixels || stride<240u)
            fail("RHH cold Continue LCD framebuffer unattached");
        save_native_frame(core,path);
    }
    if (v[0]!=0x58464c31u || device->failed_reads ||
        (!enabled && (device->successful_reads || resource->reads || resource->lookups)))
        fail("RHH Flash proof or authenticated provider counters invalid");
    if (writing && (v[1]!=5u || v[2]!=0u || v[3]!=1u || v[4]!=1u || v[14]!=1u || v[15]))
        fail("RHH original Flash write did not finish exactly once");
    if (!writing && !corrupt &&
        (v[1]!=3u || v[2]!=1u || v[3] || v[4] || v[14] || v[15]!=1u))
        fail("RHH cold process did not reach the original playable Continue field");
    if (corrupt && !xgba_expansion_corrupt_flash_refused(v,device,resource,enabled)) {
        fprintf(stderr,"RHH corrupt phase: state=%u load_result=%u write_result=%u writes=%u "
                "battle=%u continued=%u reads=%u lookups=%u\n",v[1],v[2],v[3],v[4],
                v[14],v[15],device->successful_reads,resource->lookups);
        fail("RHH corrupt native Flash was not refused without a write");
    }
    if (!corrupt && (!v[6] || !v[11] || v[11]>6u))
        fail("RHH Flash original layout or party witness missing");
    if (!writing && !corrupt && enabled) {
        char map[32], primary[32];
        snprintf(map,sizeof(map),"rhh.m.%04x.",v[6]);
        snprintf(primary,sizeof(primary),"rhh.p.%04x.",v[6]);
        unsigned found_map=0, found_primary=0;
        for (unsigned i=0;i<resource->extra_count;++i) {
            const struct ExtraResourceFile *item=&resource->extra[i];
            if (item->complete_reads) {
                found_map |= !strncmp(item->id,map,strlen(map));
                found_primary |= !strncmp(item->id,primary,strlen(primary));
                printf("RHH_FLASH_RESOURCE id=%s reads=%u\n",item->id,item->complete_reads);
            }
        }
        if (!found_map || !found_primary || device->successful_reads<2u)
            fail("RHH cold field did not reacquire authenticated map and tileset pages");
    }
    printf("RHH_FLASH_WITNESS phase=%s",phase);
    for (unsigned j=0;j<16u;++j) printf(" %08x",v[j]);
    putchar('\n');
}
#endif
