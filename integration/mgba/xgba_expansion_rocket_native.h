/* Emerald-only Fly and NPC loop. All inputs use real mGBA keys and host
 * reads of witnesses. Native save and fresh-process Continue are separate. */
#ifndef XGBA_EXPANSION_ROCKET_NATIVE_H
#define XGBA_EXPANSION_ROCKET_NATIVE_H

enum { ROCKET_READY, ROCKET_CURSOR, ROCKET_ATTEMPT, ROCKET_REFUSAL,
       ROCKET_CONFIRM, ROCKET_DISPATCH, ROCKET_CANCEL, ROCKET_FIELD,
       ROCKET_REWARD, ROCKET_DUPLICATE, ROCKET_TRAVEL_STAGE, ROCKET_EFFECT_DETAIL, ROCKET_RELOAD_OBJECT, ROCKET_RELOAD_POINTER, ROCKET_SPRITE_BUFFER, ROCKET_SYMBOL_COUNT };

/* Only enabled gameplay is recorded here. Each PNG is the actual LCD sampled
 * every five emulated frames, in chronological order, never a composited shot. */
static const char *rocket_record_directory;
static unsigned rocket_record_ticks;

static void rocket_step(struct mCore *core, uint32_t keys, unsigned frames)
{
    core->setKeys(core, keys);
    while (frames--) {
        core->runFrame(core);
        if (rocket_record_directory && rocket_record_ticks++ % 5u == 0u) {
            char path[1024];
            if (rocket_record_ticks>3600u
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
static bool rocket_sprite_in_oam(struct mCore *core, uint32_t buffer)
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
            if (b==256u) return true;
        }
    }
    return false;
}

static void xgba_expansion_native_rocket(struct mCore *core, uint32_t probe,
        const char *addresses, const char *directory, const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled)
{
    uint32_t addr[ROCKET_SYMBOL_COUNT];
    const char *value = addresses;
    for (unsigned i=0; i<ROCKET_SYMBOL_COUNT; ++i) {
        char *end = NULL;
        unsigned long a = strtoul(value,&end,16);
        if (end==value || *end!=(i+1u==ROCKET_SYMBOL_COUNT ? '\0' : ',')
                || a<0x02000000ul || a>0x0203fffcUL || (a&3u))
            fail("Rocket Fly witnesses require distinct aligned EWRAM ELF symbols");
        for (unsigned j=0;j<i;++j)
            if (addr[j]==a)
                fail("Rocket Fly ELF symbols overlap");
        addr[i]=(uint32_t)a;
        if (*end) value=end+1;
    }
    const struct ExtraResourceFile *camp=NULL, *sprite=NULL;
    for (unsigned i=0;i<resource->extra_count;++i) {
        if (!strcmp(resource->extra[i].id,"rhh.m.0312.00"))
            camp=&resource->extra[i];
        if (!strcmp(resource->extra[i].id,"rhh.ow.0114"))
            sprite=&resource->extra[i];
    }
    if (!camp || camp->length!=392u || camp->complete_reads)
        fail("Rocket Camp page missing or read before the Fly test");
    if (!sprite || sprite->length!=2304u || sprite->complete_reads
            || addr[ROCKET_SPRITE_BUFFER] > 0x02040000u - sprite->length)
        fail("Rocket NPC sprite must come from the authenticated sidecar");
    for (unsigned i=0;i<sprite->length;++i)
        if (core->busRead8(core,addr[ROCKET_SPRITE_BUFFER]+i)!=0u)
            fail("Rocket NPC sprite buffer must start empty");
    #define RR(i) core->busRead32(core,addr[(i)])
    #define RP(i) core->busRead32(core,probe+(i))
    if (RP(RHH_LIVE_STATE)!=1u || RP(RHH_LIVE_LAYOUT)!=10u)
        fail("Rocket Fly test did not boot at Emerald home");
    for (unsigned i=0;i<ROCKET_SYMBOL_COUNT;++i)
        if (RR(i) & (i==ROCKET_FIELD ? 0x1ffffu : 0xffffffffu))
            fail("Rocket Fly witness changed before any player input");
    rocket_step(core,0,90); /* let the location popup and native fade finish */
    if (enabled) {
        rocket_record_directory=directory;
        rocket_record_ticks=0;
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
        if (sprite_hash!=xgba_expansion_resource_slice_hash(resource,sprite->id,2304u,0u,2304u))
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
                || RP(RHH_LIVE_X)!=7u || RP(RHH_LIVE_Y)!=9u || camp->complete_reads<2u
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
        for (unsigned f=0;f<180u && RP(RHH_LIVE_Y)>6u;++f)
            rocket_step(core,1u<<6,1);
        rocket_step(core,0,32);
        fprintf(stderr,"RHH Rocket NPC approach: x=%u y=%u field=%08x\n",
                RP(RHH_LIVE_X),RP(RHH_LIVE_Y),RR(ROCKET_FIELD));
        if (RP(RHH_LIVE_X)!=7u || RP(RHH_LIVE_Y)!=6u || RR(ROCKET_FIELD)!=0x80000000u)
            fail("Physical D-pad did not reach the tile facing the Rocket NPC");
        if (!rocket_sprite_in_oam(core,addr[ROCKET_SPRITE_BUFFER]))
            fail("Active 16x32 Rocket NPC OBJ lacks its external artwork in native VRAM");
        fprintf(stderr,"RHH Rocket NPC object: external_sprite_in_vram=1\n");


        for (unsigned talk=0;talk<2u;++talk) {
            rocket_press(core,1u,54);
            fprintf(stderr,"RHH Rocket A interaction: visit=%u field=%08x reward=%u duplicate=%u\n",
                    talk+1u,RR(ROCKET_FIELD),RR(ROCKET_REWARD),RR(ROCKET_DUPLICATE));
            if (RR(ROCKET_FIELD)!=0x10001u || RR(ROCKET_REWARD)!=1u || RR(ROCKET_DUPLICATE)!=talk)
                fail("Real NPC script failed to grant one item or refused repeat branch");
            rhh_overworld_screen(core,directory,"emerald",talk?"rocket-04-duplicate":
                                "rocket-03-reward",enabled);
            for (unsigned a=0;a<12u && !(RR(ROCKET_FIELD)&0x80000000u);++a)
                rocket_press(core,1u,24);
            if (RR(ROCKET_FIELD)!=0x80010001u || RR(ROCKET_REWARD)!=1u || RR(ROCKET_DUPLICATE)!=talk)
                fail("Rocket NPC dialogue did not close with exactly one Stardust and set flag");
        }

        const uint32_t menu_before=RR(ROCKET_READY);
        rocket_open_fly(core);
        if (RR(ROCKET_READY)<=menu_before || RR(ROCKET_CURSOR)!=1u)
            fail("Native return Fly menu did not open at Rocket Camp's map slot");
        rocket_press(core,1u<<7,20);
        rocket_press(core,1u<<7,20);
        if (RR(ROCKET_CURSOR)!=0u)
            fail("Return Fly did not move the map cursor to Littleroot");
        rocket_press(core,1u,2);
        if (RR(ROCKET_CONFIRM)!=2u || RR(ROCKET_DISPATCH)!=1u)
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
            if (detail!=last_detail || stage!=last_stage || RR(ROCKET_CONFIRM)!=2u || !(f%120u))
                fprintf(stderr,"RHH Rocket return transition: t=%u old=%u stage=%u layout=%u "
                        "confirm=%u dispatch=%u effect=%08x prior_effect=%08x reads=%u failures=%u\n",f,last_stage,stage,
                        RP(RHH_LIVE_LAYOUT),RR(ROCKET_CONFIRM),RR(ROCKET_DISPATCH),
                        detail,last_detail,device->successful_reads,device->failed_reads);
            if (RR(ROCKET_CONFIRM)!=2u)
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
                || RR(ROCKET_CONFIRM)!=2u || RR(ROCKET_DISPATCH)!=2u
                || RR(ROCKET_ATTEMPT)!=1u || RR(ROCKET_REFUSAL)
                || RR(ROCKET_CANCEL) || RR(ROCKET_FIELD)!=0x80010001u
                || RR(ROCKET_REWARD)!=1u || RR(ROCKET_DUPLICATE)!=1u
                || device->failed_reads || faults.reports || RP(RHH_PAGE_RESIDENT)
                || RP(RHH_LEASE_OWNER) || RP(RHH_GFX_PENDING))
            fail("Native Fly back did not preserve one reward, the flag and usable player controls");
        rhh_overworld_screen(core,directory,"emerald","rocket-05-returned",enabled);
        printf("PASS_XGBA_ROCKET_NPC_AND_RETURN target=emerald "
               "reward_branches=1 duplicate_branches=1 stardust=1 story_flag=1 home_layout=%u "
               "controls_unlocked=1 save_tested=0\n",RP(RHH_LIVE_LAYOUT));
    }
    rocket_record_directory=NULL;
    #undef RP
    #undef RR
}
#endif
