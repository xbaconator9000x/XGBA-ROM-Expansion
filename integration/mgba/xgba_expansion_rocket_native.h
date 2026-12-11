/* Emerald-only Fly and NPC loop. All inputs use real mGBA keys and host
 * reads of witnesses. Native save and fresh-process Continue are separate. */
#ifndef XGBA_EXPANSION_ROCKET_NATIVE_H
#define XGBA_EXPANSION_ROCKET_NATIVE_H

enum { ROCKET_READY, ROCKET_CURSOR, ROCKET_ATTEMPT, ROCKET_REFUSAL,
       ROCKET_CONFIRM, ROCKET_DISPATCH, ROCKET_CANCEL, ROCKET_FIELD,
       ROCKET_REWARD, ROCKET_DUPLICATE, ROCKET_TRAVEL_STAGE, ROCKET_EFFECT_DETAIL, ROCKET_RELOAD_OBJECT, ROCKET_RELOAD_POINTER, ROCKET_SPRITE_BUFFER,
       ROCKET_SAVE_CURSOR, ROCKET_SAVE_CONFIRMS, ROCKET_SAVE_WRITES,
       ROCKET_CONTINUE_MENU, ROCKET_CONTINUE_SELECTED, ROCKET_FIELD_LAYOUT, ROCKET_UNFADED_PALETTES, ROCKET_FADED_PALETTES,
       ROCKET_SYMBOL_COUNT };

/* Only enabled gameplay is recorded here. Each PNG is the actual LCD sampled
 * every five emulated frames, in chronological order, never a composited shot. */
static const char *rocket_record_directory;
static unsigned rocket_record_ticks;
static unsigned rocket_record_limit=3600u;

static void rocket_step(struct mCore *core, uint32_t keys, unsigned frames)
{
    core->setKeys(core, keys);
    while (frames--) {
        core->runFrame(core);
        if (rocket_record_directory && rocket_record_ticks++ % 5u == 0u) {
            char path[1024];
            if (rocket_record_ticks>rocket_record_limit
                    || snprintf(path,sizeof(path),"%s/rocket-record-%04u.png",
                                rocket_record_directory,(rocket_record_ticks-1u)/5u)>=(int)sizeof(path))
                fail("Rocket gameplay frame capture exceeded its bound");
            save_native_frame(core,path);
        }
    }
}

static void rocket_press(struct mCore *core, uint32_t keys, unsigned settled)
{
    rocket_step(core, keys, 2);
    rocket_step(core, 0, settled);
}

static void rocket_open_fly(struct mCore *core)
{
    rocket_press(core,1u<<3,30); /* Start */
    rocket_press(core,1u,90);    /* Pokemon */
    rocket_press(core,1u,20);    /* First party member */
    rocket_press(core,1u<<7,12); /* Summary -> Fly */
    rocket_press(core,1u,100);
}

/* Capture the exact guest instruction reporting a bad render memory access;
 * video-frame sampling is too coarse to recover it after startup clears RAM. */
struct RocketFaultLogger {
    struct mLogger logger;
    const struct ARMCore *cpu;
    struct mCore *core;
    uint32_t reload_object, reload_pointer;
    unsigned reports;
};

static void rocket_fault_log(struct mLogger *logger, int category,
                             enum mLogLevel level, const char *format, va_list args)
{
    (void)category;
    struct RocketFaultLogger *trace=(struct RocketFaultLogger *)logger;
    if (level!=mLOG_GAME_ERROR || trace->reports>=12u
            || (!strstr(format,"Bad BIOS Load") && !strstr(format,"Bad memory Load")))
        return;
    ++trace->reports;
    char detail[128];
    vsnprintf(detail,sizeof(detail),format,args);
    const struct ARMCore *cpu=trace->cpu;
    fprintf(stderr,"RHH Rocket render fault: pc=%08x lr=%08x thumb=%u reload=%08x gfx=%08x %s\n",
            (uint32_t)cpu->gprs[ARM_PC],(uint32_t)cpu->gprs[ARM_LR],
            cpu->executionMode==MODE_THUMB,
            trace->core->busRead32(trace->core,trace->reload_object),
            trace->core->busRead32(trace->core,trace->reload_pointer),detail);
}

/* Match an active native OBJ's tile bytes against one complete 16x32 frame.
 * No guest status flag can substitute for the actual upload to sprite VRAM. */
static bool rocket_sprite_in_oam(struct mCore *core, uint32_t buffer, uint32_t unfaded, uint32_t faded)
{
    for (unsigned i=0;i<128u;++i) {
        uint32_t oam=0x07000000u+8u*i;
        uint16_t attr0=core->busRead16(core,oam);
        uint16_t attr1=core->busRead16(core,oam+2u);
        if ((attr0&0x0300u)==0x0200u || (attr0>>14)!=2u || (attr1>>14)!=2u)
            continue;
        const uint32_t tile=core->busRead16(core,oam+4u)&0x03ffu;
        if (tile>1016u) continue;
        for (unsigned frame=0;frame<9u;++frame) {
            unsigned b=0;
            for (;b<256u;++b)
                if (core->busRead8(core,0x06010000u+32u*tile+b)
                        !=core->busRead8(core,buffer+256u*frame+b))
                    break;
            if (b==256u) {
                const uint32_t slot=core->busRead16(core,oam+4u)>>12;
                const uint32_t palette=32u*slot;
                bool source_exact=true, hardware_exact=true, visible=false;
                uint16_t first=0;
                for (unsigned color=1u;color<16u;++color) {
                    const uint32_t offset=0x200u+palette+2u*color;
                    const uint16_t rgb=core->busRead16(core,buffer+2304u+2u*color)&0x7fffu;
                    const uint16_t stock=core->busRead16(core,unfaded+offset)&0x7fffu;
                    const uint16_t lit=core->busRead16(core,faded+offset)&0x7fffu;
                    const uint16_t live=core->busRead16(core,0x05000000u+offset)&0x7fffu;
                    source_exact &= stock==rgb;
                    /* The stock game owns time-of-day/light transforms. Compare
                     * the actual selected OBJ bank with both native buffers. */
                    hardware_exact &= live==lit;
                    if (color==1u) first=live;
                    else if (live!=first) visible=true;
                }
                if (source_exact && hardware_exact && visible) return true;
            }
        }
    }
    return false;
}

static void xgba_expansion_native_rocket(struct mCore *core, uint32_t probe,
        const char *addresses, const char *directory, const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled, bool write_flash, bool cold_continue)
{
    bool three=false;
    for (unsigned i=0;i<resource->extra_count;++i)
        if (!strcmp(resource->extra[i].id,"hns.goldenrod.grid.00")) three=true;
    const unsigned symbols=ROCKET_SYMBOL_COUNT+(three?1u:0u);
    uint32_t addr[ROCKET_SYMBOL_COUNT+1u];
    const char *value = addresses;
    for (unsigned i=0; i<symbols; ++i) {
        char *end = NULL;
        unsigned long a = strtoul(value,&end,16);
        if (end==value || *end!=(i+1u==symbols ? '\0' : ',')
                || a<0x02000000ul || a>0x0203fffcUL || (a&3u))
            fail("Rocket Fly witnesses require distinct aligned EWRAM ELF symbols");
        for (unsigned j=0;j<i;++j)
            if (addr[j]==a)
                fail("Rocket Fly ELF symbols overlap");
        addr[i]=(uint32_t)a;
        if (*end) value=end+1;
    }
    #define RR(i) core->busRead32(core,addr[(i)])
    #define RP(i) core->busRead32(core,probe+(i))
    bool tre = false;
    for (unsigned i=0;i<resource->extra_count;++i)
        if (!strcmp(resource->extra[i].id,"tre.burned.map.00")) tre = true;
    if (cold_continue) {
        rocket_step(core,0,300);
        for (unsigned n=0;n<8u && !RR(ROCKET_CONTINUE_MENU);++n)
            rocket_press(core,1u<<3,110); /* physical Start at stock title */
        if (!RR(ROCKET_CONTINUE_MENU) || RR(ROCKET_CONTINUE_SELECTED)
                || RR(ROCKET_FIELD) || RR(ROCKET_REWARD) || RR(ROCKET_DUPLICATE))
            fail("Fresh Flash proof did not reach an unselected valid Continue menu");
        rhh_overworld_screen(core,directory,"emerald","rocket-07-cold-title",enabled);
        for (unsigned n=0;n<5u && !RR(ROCKET_CONTINUE_SELECTED);++n)
            rocket_press(core,1u,90); /* first item is native Continue */
        for (unsigned f=0;f<720u && !(RR(ROCKET_FIELD)&0x80000000u);++f)
            rocket_step(core,0,1);
        if (RR(ROCKET_CONTINUE_SELECTED)!=1u || RR(ROCKET_FIELD_LAYOUT)!=10u
                || RR(ROCKET_FIELD)!=0x80010001u || RR(ROCKET_REWARD) || RR(ROCKET_DUPLICATE)
                || RR(ROCKET_SAVE_CONFIRMS) || RR(ROCKET_SAVE_WRITES) || device->failed_reads)
            fail("Cold native Continue did not keep one item and flag without replaying the NPC");
        rhh_overworld_screen(core,directory,"emerald","rocket-08-cold-continued",enabled);
        if (three) printf("XGBA_THREE_WORLD_PARTY_COLD %08x\n",core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u));
        puts(tre ? "PASS_XGBA_TRE_COLD_CONTINUE target=emerald will_o_wisp=1 story_flag=1 home_layout=10" : "PASS_XGBA_ROCKET_COLD_CONTINUE target=emerald stardust=1 story_flag=1 home_layout=10");
        if (tre) {
            /* Re-enter through stock input after cold Continue. This proves
             * the actual repeat refusal survives restart, not just flag bits. */
            rocket_step(core,0,90);
            rocket_open_fly(core);
            if (RR(ROCKET_CURSOR)!=0u)
                fail("Cold Burned Tower fixture did not reopen Fly at Littleroot");
            rocket_press(core,1u<<6,20);
            rocket_press(core,1u<<6,20);
            if (RR(ROCKET_CURSOR)!=1u)
                fail("Cold Burned Tower Fly cursor did not reach the external slot");
            rocket_press(core,1u,2);
            for (unsigned n=0;n<1500u &&
                    (RR(ROCKET_FIELD_LAYOUT)!=786u || !(RR(ROCKET_FIELD)&0x80000000u));++n)
                rocket_step(core,0,1);
            if (RR(ROCKET_FIELD_LAYOUT)!=786u || RR(ROCKET_FIELD)!=0x80010001u)
                fail("Cold re-entry did not reach the real room with its claim and item intact");
            rocket_step(core,1u<<6,12);
            rocket_step(core,0,40);
            rocket_press(core,1u,85);
            if (RR(ROCKET_REWARD) || RR(ROCKET_DUPLICATE)!=1u ||
                    (RR(ROCKET_FIELD)&0x1ffffu)!=0x10001u || device->failed_reads)
                fail("Burned Tower cold revisit did not refuse a duplicate reward");
            puts("PASS_XGBA_TRE_COLD_REVISIT will_o_wisp=1 duplicate_refusal=1");
        }
        return;
    }
    const struct ExtraResourceFile *camp=NULL, *sprite=NULL;
    for (unsigned i=0;i<resource->extra_count;++i) {
        if (!strcmp(resource->extra[i].id,tre ? "tre.burned.map.00" : "rhh.m.0312.00"))
            camp=&resource->extra[i];
        if (!strcmp(resource->extra[i].id,tre ? "tre.burned.npc.00" : "rhh.ow.0114"))
            sprite=&resource->extra[i];
    }
    if (!camp || camp->length!=(tre ? 684u : 392u) || camp->complete_reads)
        fail("Rocket Camp page missing or read before the Fly test");
    if (addr[ROCKET_UNFADED_PALETTES] > 0x02040000u-1024u
            || addr[ROCKET_FADED_PALETTES] > 0x02040000u-1024u)
        fail("Unfaded palette witness exceeds EWRAM");
    if (!sprite || sprite->length!=2336u || sprite->complete_reads
            || addr[ROCKET_SPRITE_BUFFER] > 0x02040000u - sprite->length)
        fail("Rocket NPC sprite must come from the authenticated sidecar");
    for (unsigned i=0;i<sprite->length;++i)
        if (core->busRead8(core,addr[ROCKET_SPRITE_BUFFER]+i)!=0u)
            fail("Rocket NPC sprite buffer must start empty");
    if (RP(RHH_LIVE_STATE)!=1u || RP(RHH_LIVE_LAYOUT)!=10u)
        fail("Rocket Fly test did not boot at Emerald home");
    for (unsigned i=0;i<ROCKET_SYMBOL_COUNT;++i)
        if (i!=ROCKET_FIELD_LAYOUT && i!=ROCKET_UNFADED_PALETTES && i!=ROCKET_FADED_PALETTES && (RR(i) & (i==ROCKET_FIELD ? 0x1ffffu : 0xffffffffu)))
            fail("Rocket Fly witness changed before any player input");
    rocket_step(core,0,90); /* let the location popup and native fade finish */
    const uint32_t original_party=three?core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u):0u;
    if (enabled) {
        rocket_record_directory=directory;
        rocket_record_ticks=0;
        rocket_record_limit=three ? 12000u : tre ? 5400u : 3600u;
    }
    rhh_overworld_screen(core,directory,"emerald","rocket-00-home",enabled);
    rocket_open_fly(core);
    fprintf(stderr,"RHH Rocket Fly menu: ready=%u cursor=%u live_layout=%u\n",
            RR(ROCKET_READY),RR(ROCKET_CURSOR),RP(RHH_LIVE_LAYOUT));
    if (RR(ROCKET_READY)<3u || RR(ROCKET_CURSOR)!=0u)
        fail("Rocket test did not open native Fly at Littleroot");
    rocket_press(core,1u<<6,20);
    rocket_press(core,1u<<6,20);
    if (RR(ROCKET_CURSOR)!=1u)
        fail("Rocket test could not move native Fly cursor to the Oldale slot");
    rhh_overworld_screen(core,directory,"emerald","rocket-01-fly-menu",enabled);
    rocket_press(core,1u,2);
    if (RR(ROCKET_ATTEMPT)!=1u)
        fail("Rocket test did not record exactly one physical A attempt");
    if (enabled) {
        if (RR(ROCKET_REFUSAL) || RR(ROCKET_CONFIRM)!=1u || RR(ROCKET_DISPATCH)
                || camp->complete_reads!=1u || sprite->complete_reads!=1u)
            fail("Rocket Fly preflight must precede native warp and fetch exactly once");
        uint32_t sprite_hash=2166136261u;
        for (unsigned i=0;i<sprite->length;++i)
            sprite_hash=(sprite_hash^core->busRead8(core,addr[ROCKET_SPRITE_BUFFER]+i))*16777619u;
        if (!three && sprite_hash!=xgba_expansion_resource_slice_hash(resource,sprite->id,2336u,0u,2336u))
            fail("Transferred Rocket NPC sprite differs from the authenticated sidecar");
        fprintf(stderr,"RHH Rocket NPC sprite: external_reads=%u bytes=%u fnv=%08x\n",
                sprite->complete_reads,(unsigned)sprite->length,sprite_hash);
        for (unsigned f=0;f<900u && RP(RHH_LIVE_LAYOUT)!=786u;++f)
            rocket_step(core,0,1);
        rocket_step(core,0,80);
        fprintf(stderr,"RHH Rocket arrival: dispatch=%u cancelled=%u layout=%u coordinates=(%u,%u) "
                "camp_reads=%u failed_reads=%u missing_pages=%u hash_rejections=%u\n",
                RR(ROCKET_DISPATCH),RR(ROCKET_CANCEL),RP(RHH_LIVE_LAYOUT),
                RP(RHH_LIVE_X),RP(RHH_LIVE_Y),camp->complete_reads,device->failed_reads,
                device->provider_not_found,device->provider_bad_sha256);
        if (RR(ROCKET_DISPATCH)!=1u || RR(ROCKET_CANCEL) || RP(RHH_LIVE_LAYOUT)!=786u
                || RP(RHH_LIVE_X)!=(tre ? 14u : 7u) || RP(RHH_LIVE_Y)!=(tre ? 5u : 9u) || camp->complete_reads<2u
                || device->failed_reads)
            fail("Rocket Fly arrival lacks native landing and a separate authenticated field read");
    } else {
        if (RR(ROCKET_REFUSAL)!=1u || RR(ROCKET_CONFIRM) || RR(ROCKET_DISPATCH)
                || camp->complete_reads || sprite->complete_reads || device->successful_reads || device->failed_reads)
            fail("Rocket Fly provider-off run did not refuse travel without a provider read");
        const uint32_t field_frames=RP(RHH_LIVE_FRAMES), menu_frames=RR(ROCKET_READY);
        rocket_step(core,0,16);
        if (RR(ROCKET_READY)<=menu_frames || RP(RHH_LIVE_FRAMES)!=field_frames)
            fail("Refused player must remain in native Fly until pressing B");
        rocket_press(core,1u<<1,100); /* Fly map -> party via stock callbacks */
        rocket_press(core,1u<<1,100); /* Party -> overworld with Start menu */
        rocket_press(core,1u<<1,25);  /* Close Start menu */
        if (RR(ROCKET_CANCEL)!=1u || RR(ROCKET_DISPATCH) || RP(RHH_LIVE_LAYOUT)!=10u
                || RP(RHH_LIVE_FRAMES)<=field_frames || device->successful_reads || device->failed_reads)
            fail("Rocket Fly cancellation did not give control back on the home map");
    }
    if (RP(RHH_PAGE_RESIDENT) || RP(RHH_LEASE_OWNER) || RP(RHH_GFX_PENDING))
        fail("Rocket Fly test left an outstanding resource lease");
    rhh_overworld_screen(core,directory,"emerald","rocket-02-result",enabled);
    printf("PASS_XGBA_ROCKET_FLY_FIRST_LEG target=emerald enabled=%d "
           "attempts=%u refusals=%u confirms=%u dispatches=%u cancels=%u layout=%u camp_reads=%u\n",
           enabled,RR(ROCKET_ATTEMPT),RR(ROCKET_REFUSAL),RR(ROCKET_CONFIRM),
           RR(ROCKET_DISPATCH),RR(ROCKET_CANCEL),RP(RHH_LIVE_LAYOUT),camp->complete_reads);
    if (!enabled && (RR(ROCKET_FIELD)!=0x80000000u || RR(ROCKET_REWARD) || RR(ROCKET_DUPLICATE)))
        fail("Provider-off cancellation must leave controls unlocked, reward and flag untouched");
    if (enabled) {
        for (unsigned f=0;f<240u && !(RR(ROCKET_FIELD)&0x80000000u);++f)
            rocket_step(core,0,1);
        if (RR(ROCKET_FIELD)!=0x80000000u || RR(ROCKET_REWARD) || RR(ROCKET_DUPLICATE))
            fail("Initial Rocket landing must leave controls unlocked with no reward");

        /* A real path north from the landing to face the only NPC. Hold the
         * key only up to the expected row to avoid double-stepping. */
        for (unsigned f=0;f<180u && RP(RHH_LIVE_Y)>(tre ? 4u : 6u);++f)
            rocket_step(core,1u<<6,1);
        rocket_step(core,0,32);
        fprintf(stderr,"RHH Rocket NPC approach: x=%u y=%u field=%08x\n",
                RP(RHH_LIVE_X),RP(RHH_LIVE_Y),RR(ROCKET_FIELD));
        if (RP(RHH_LIVE_X)!=(tre ? 14u : 7u) || RP(RHH_LIVE_Y)!=(tre ? 4u : 6u) || RR(ROCKET_FIELD)!=0x80000000u)
            fail("Physical D-pad did not reach the tile facing the Rocket NPC");
        if (!rocket_sprite_in_oam(core,addr[ROCKET_SPRITE_BUFFER],addr[ROCKET_UNFADED_PALETTES],addr[ROCKET_FADED_PALETTES]))
            fail("Active 16x32 Rocket NPC OBJ lacks either its external tiles or its authentic RGB555 palette");
        fprintf(stderr,"RHH Rocket NPC object: external_sprite_in_vram=1 external_palette_in_obj_ram=1\n");


        for (unsigned talk=0;talk<2u;++talk) {
            rocket_press(core,1u,54);
            if (tre && !talk)
                for (unsigned advance=0;advance<(three?28u:8u) && !RR(ROCKET_REWARD);++advance)
                    rocket_press(core,1u,three?140u:68u);
            fprintf(stderr,"RHH Rocket A interaction: visit=%u field=%08x reward=%u duplicate=%u\n",
                    talk+1u,RR(ROCKET_FIELD),RR(ROCKET_REWARD),RR(ROCKET_DUPLICATE));
            if (RR(ROCKET_FIELD)!=0x10001u || RR(ROCKET_REWARD)!=1u || RR(ROCKET_DUPLICATE)!=talk)
                fail("Real NPC script failed to grant one item or refused repeat branch");
            if (three) rocket_step(core,0,420);
            rhh_overworld_screen(core,directory,"emerald",talk?"rocket-04-duplicate":
                                "rocket-03-reward",enabled);
            for (unsigned a=0;a<(three?24u:12u) && !(RR(ROCKET_FIELD)&0x80000000u);++a)
                rocket_press(core,1u,three ? 145u : tre ? 105u : 24u);
            if (RR(ROCKET_FIELD)!=0x80010001u || RR(ROCKET_REWARD)!=1u || RR(ROCKET_DUPLICATE)!=talk)
                fail("Rocket NPC dialogue did not close with exactly one item and set flag");
        }

        const uint32_t menu_before=RR(ROCKET_READY);
        rocket_open_fly(core);
        if (RR(ROCKET_READY)<=menu_before || RR(ROCKET_CURSOR)!=1u)
            fail("Native return Fly menu did not open at Rocket Camp's map slot");
        if (three) {
            for (unsigned d=0;d<3u;++d) rocket_press(core,1u<<5,20);
            if (RR(ROCKET_CURSOR)!=7u)
                fail("Rocket to Goldenrod Fly cursor did not reach its registered slot");
            rocket_press(core,1u,2);
            for (unsigned n=0;n<1100u &&
                (RP(RHH_LIVE_LAYOUT)!=787u || !(RR(ROCKET_FIELD)&0x80000000u));++n)
                rocket_step(core,0,1);
            if (RP(RHH_LIVE_LAYOUT)!=787u || RP(RHH_LIVE_X)!=39u || RP(RHH_LIVE_Y)!=24u ||
                    RR(ROCKET_FIELD)!=0x80010001u || RR(ROCKET_DISPATCH)!=2u ||
                    !rocket_sprite_in_oam(core,addr[ROCKET_SPRITE_BUFFER],addr[ROCKET_UNFADED_PALETTES],addr[ROCKET_FADED_PALETTES]))
                fail("Three-world run did not land in Goldenrod with its authentic NPC and inventory");
            rhh_overworld_screen(core,directory,"emerald","goldenrod-arrival",enabled);
            for (unsigned n=0;n<50u && RP(RHH_LIVE_Y)>23u;++n)
                rocket_step(core,1u<<6,1);
            rocket_step(core,0,35);
            if (RP(RHH_LIVE_X)!=39u || RP(RHH_LIVE_Y)!=23u)
                fail("D-pad didn't reach the source Goldenrod NPC");
            rocket_press(core,1u,125);
            if (RR(ROCKET_SYMBOL_COUNT)!=1u || (RR(ROCKET_FIELD)&0x80000000u))
                fail("Goldenrod NPC did not run its authenticated source event under native script UI");
            rocket_step(core,0,330);
            rhh_overworld_screen(core,directory,"emerald","goldenrod-original-dialogue",enabled);
            for (unsigned d=0;d<15u && !(RR(ROCKET_FIELD)&0x80000000u);++d)
                rocket_press(core,1u,100);
            if (RR(ROCKET_FIELD)!=0x80010001u)
                fail("Goldenrod dialogue left the controls or prior reward in a bad state");
            rocket_open_fly(core);
            if (RR(ROCKET_CURSOR)!=7u)
                fail("Goldenrod return Fly did not open at the expected slot");
            for (unsigned d=0;d<3u;++d) rocket_press(core,1u<<4,20);
        }
        rocket_press(core,1u<<7,20);
        rocket_press(core,1u<<7,20);
        if (RR(ROCKET_CURSOR)!=0u)
            fail("Return Fly did not move the map cursor to Littleroot");
        rocket_press(core,1u,2);
        if (RR(ROCKET_CONFIRM)!=(three?3u:2u) || RR(ROCKET_DISPATCH)!=(three?2u:1u))
            fail("Return Fly did not record a second native confirmation");
        uint32_t last_stage=RR(ROCKET_TRAVEL_STAGE), last_detail=RR(ROCKET_EFFECT_DETAIL);
        const struct GBA *gba=core->board;
        struct RocketFaultLogger faults={{rocket_fault_log,NULL},gba->cpu,core,
            addr[ROCKET_RELOAD_OBJECT],addr[ROCKET_RELOAD_POINTER],0};
        struct mLogger *prior_logger=mLogGetContext();
        mLogSetDefaultLogger(&faults.logger);
        for (unsigned f=0;f<900u && (RP(RHH_LIVE_LAYOUT)!=10u
                || !(RR(ROCKET_FIELD)&0x80000000u));++f) {
            rocket_step(core,0,1);
            const uint32_t stage=RR(ROCKET_TRAVEL_STAGE);
            const uint32_t detail=RR(ROCKET_EFFECT_DETAIL);
            if (detail!=last_detail || stage!=last_stage || RR(ROCKET_CONFIRM)!=(three?3u:2u) || !(f%120u))
                fprintf(stderr,"RHH Rocket return transition: t=%u old=%u stage=%u layout=%u "
                        "confirm=%u dispatch=%u effect=%08x prior_effect=%08x reads=%u failures=%u\n",f,last_stage,stage,
                        RP(RHH_LIVE_LAYOUT),RR(ROCKET_CONFIRM),RR(ROCKET_DISPATCH),
                        detail,last_detail,device->successful_reads,device->failed_reads);
            if (RR(ROCKET_CONFIRM)!=(three?3u:2u))
                fail("Return Fly lost the running game state before landing");
            last_stage=stage;
            last_detail=detail;
        }
        mLogSetDefaultLogger(prior_logger);
        rocket_step(core,0,64);
        fprintf(stderr,"RHH Rocket return: layout=%u x=%u y=%u confirmations=%u dispatches=%u field=%08x\n",
                RP(RHH_LIVE_LAYOUT),RP(RHH_LIVE_X),RP(RHH_LIVE_Y),
                RR(ROCKET_CONFIRM),RR(ROCKET_DISPATCH),RR(ROCKET_FIELD));
        if (RP(RHH_LIVE_LAYOUT)!=10u || RP(RHH_LIVE_X)!=10u || RP(RHH_LIVE_Y)!=4u
                || RR(ROCKET_CONFIRM)!=(three?3u:2u) || RR(ROCKET_DISPATCH)!=(three?3u:2u)
                || RR(ROCKET_ATTEMPT)!=1u || RR(ROCKET_REFUSAL)
                || RR(ROCKET_CANCEL) || RR(ROCKET_FIELD)!=0x80010001u
                || RR(ROCKET_REWARD)!=1u || RR(ROCKET_DUPLICATE)!=1u
                || device->failed_reads || faults.reports || RP(RHH_PAGE_RESIDENT)
                || RP(RHH_LEASE_OWNER) || RP(RHH_GFX_PENDING))
            fail("Native Fly back did not preserve one reward, the flag and usable player controls");
        rhh_overworld_screen(core,directory,"emerald","rocket-05-returned",enabled);
        if (three) {
            const uint32_t party=core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u);
            if (!party || party!=original_party)
                fail("Three-world trip changed the native party data");
            printf("XGBA_THREE_WORLD_PARTY_SAVED %08x\n",party);
        }
        if (write_flash) {
            rocket_press(core,1u<<3,35); /* native Start Menu */
            for (unsigned n=0;n<10u && !RR(ROCKET_SAVE_CURSOR);++n)
                rocket_press(core,1u<<7,12); /* physical Down */
            if (!RR(ROCKET_SAVE_CURSOR) || RR(ROCKET_SAVE_CONFIRMS) || RR(ROCKET_SAVE_WRITES))
                fail("Physical Start menu input could not highlight original Save");
            rocket_press(core,1u,130); /* open the Save confirmation */
            for (unsigned n=0;n<7u && !RR(ROCKET_SAVE_WRITES);++n)
                rocket_press(core,1u,100); /* original Yes (plus any stock overwrite prompt) */
            if (RR(ROCKET_SAVE_CONFIRMS)!=1u || RR(ROCKET_SAVE_WRITES)!=1u
                    || RR(ROCKET_FIELD_LAYOUT)!=10u || (RR(ROCKET_FIELD)&0x1ffffu)!=0x10001u)
                fail("Stock Save did not confirm and write one time with the quest data");
            rhh_overworld_screen(core,directory,"emerald","rocket-06-saved",enabled);
            if (three) puts("PASS_XGBA_THREE_WORLD_ROUTE native_fly=3 goldenrod_original_dialogue=1");
            puts(tre ? "PASS_XGBA_TRE_NATIVE_SAVE target=emerald will_o_wisp=1 story_flag=1 home_layout=10" : "PASS_XGBA_ROCKET_NATIVE_SAVE target=emerald stardust=1 story_flag=1 home_layout=10");
        }

        printf("%s target=emerald reward_branches=1 duplicate_branches=1 %s=1 story_flag=1 home_layout=%u "
               "controls_unlocked=1 save_tested=%u\n",
               tre ? "PASS_XGBA_TRE_NPC_AND_RETURN" : "PASS_XGBA_ROCKET_NPC_AND_RETURN",
               tre ? "will_o_wisp" : "stardust", RP(RHH_LIVE_LAYOUT),write_flash);
    }
    rocket_record_directory=NULL;
    #undef RP
    #undef RR
}
#endif
