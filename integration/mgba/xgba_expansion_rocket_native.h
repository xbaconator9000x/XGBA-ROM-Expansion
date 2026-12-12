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
static unsigned rocket_record_limit=12000u;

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

static void rocket_sajadi_walk(struct mCore *core,uint32_t probe,
                                  uint32_t layout,const unsigned path[][3],unsigned count)
{
    for (unsigned j=0;j<count;++j) {
        const uint32_t x=path[j][1],y=path[j][2];
        for (unsigned f=0; f<140u && (core->busRead32(core,probe+RHH_LIVE_X)!=x ||
                                      core->busRead32(core,probe+RHH_LIVE_Y)!=y); ++f)
            rocket_step(core,path[j][0],1);
        rocket_step(core,0,12);
        if (core->busRead32(core,probe+RHH_LIVE_X)!=x ||
            core->busRead32(core,probe+RHH_LIVE_Y)!=y ||
            core->busRead32(core,probe+RHH_LIVE_LAYOUT)!=layout)
            fail("D-pad path hit a wall or left Burned Tower before Sajadi");
    }
}

/* Observe actual stock heap blocks without allocating or touching game state. */
static bool rocket_sajadi_heap(struct mCore *core,uint32_t heap,uint32_t *available,uint32_t *largest)
{
    const uint32_t limit=heap+0x18500u;
    uint32_t previous=heap,at=heap;
    *available=*largest=0u;
    for (unsigned n=0;n<1536u && at<=limit-16u;++n) {
        const uint32_t flag=core->busRead32(core,at), size=core->busRead32(core,at+4u)&0x3ffffu;
        const uint32_t prev=core->busRead32(core,at+8u), next=core->busRead32(core,at+12u);
        const uint32_t end=at+16u+size;
        if ((flag>>16)!=0xa3a3u || (size&3u) || end>limit || (at!=heap && prev!=previous))
            return false;
        if (!(flag&1u)) {
            *available+=size;
            if (size>*largest) *largest=size;
        }
        if (end==limit) return next==heap;
        if (next!=end) return false;
        previous=at;
        at=end;
    }
    return false;
}

/* Extract the occupied/free partition at a validated Moonblast heap low.
 * Reads actual native headers, never guesses from total and largest. */
static void rocket_effect_holes(struct mCore *core,uint32_t heap,unsigned frame,unsigned lcd,uint32_t move,uint32_t free,uint32_t largest)
{
    const uint32_t limit=heap+0x18500u;
    printf("XGBA_PLAYER_EFFECT_HEAP frame=%u lcd_frame=%u move=%u free=%u largest=%u holes=",
           frame,lcd,move,free,largest);
    for (uint32_t at=heap;at<limit;) {
        const uint32_t flag=core->busRead32(core,at), size=core->busRead32(core,at+4u)&0x3ffffu;
        if (!(flag&1u))
            printf("%05" PRIx32 ":%" PRIu32 ",",at-heap,size);
        at+=16u+size;
    }
    putchar('\n');
}
struct RocketHeapMinimum {
    uint32_t free, largest, count;
};

static void rocket_heap_sample(struct mCore *core,uint32_t address,struct RocketHeapMinimum *minimum)
{
    uint32_t free,largest;
    if (rocket_sajadi_heap(core,address,&free,&largest)) {
        if (free<minimum->free) minimum->free=free;
        if (largest<minimum->largest) minimum->largest=largest;
        ++minimum->count;
    }
}

static bool rocket_art_in_oam(struct mCore *core,const uint8_t art[2080],bool allow_partially_offscreen)
{
    for (unsigned i=0;i<128u;++i) {
        const uint32_t base=0x07000000u+8u*i;
        const uint16_t a=core->busRead16(core,base);
        const uint16_t b=core->busRead16(core,base+2u);
        const uint16_t c=core->busRead16(core,base+4u);
        const unsigned ys=a&255u, xs=b&511u;
        const bool visible=(!allow_partially_offscreen && ys<152u && xs<232u) ||
            (allow_partially_offscreen && (ys<160u || ys>192u) && (xs<240u || xs>448u));
        if ((a&0xe000u) || (a&0x0300u)==0x0200u || (b&0xc000u)!=0xc000u ||
            !visible || (c&1023u)>960u)
            continue;
        const uint32_t obj=0x06010000u+32u*(c&1023u);
        bool found=true;
        for (unsigned off=0;off<2048u;off+=2u)
            if (core->busRead16(core,obj+off)!=(art[off]|art[off+1u]<<8)) {
                found=false; break;
            }
        if (!found) continue;
        const uint32_t palette=0x05000200u+32u*(c>>12);
        for (unsigned off=2;off<32u;off+=2u)
            if (core->busRead16(core,palette+off)!=(art[2048u+off]|art[2049u+off]<<8)) {
                found=false; break;
            }
        if (found) return true;
    }
    return false;
}

static bool rocket_sajadi_portrait_in_oam(struct mCore *core,const uint8_t art[2080])
{
    return rocket_art_in_oam(core,art,false);
}

/* Independently match authenticated host pack bytes to physical BG/OAM. */
static void rocket_compound_read(const struct ResourceFile *resource,
        const char *name, uint8_t *dest, size_t size)
{
    const struct ExtraResourceFile *entry=NULL;
    for (unsigned i=0;i<resource->extra_count;++i)
        if (!strcmp(resource->extra[i].id,name))
            entry=resource->extra+i;
    FILE *in=entry ? fopen(resource->path,"rb") : NULL;
    if (!in || entry->length!=size || fseeko(in,(off_t)entry->offset,SEEK_SET)
        || fread(dest,1,size,in)!=size)
        fail("Missing compound battle witness page");
    fclose(in);
}

static bool rocket_compound_linked(struct mCore *core, uint32_t address,
        const uint8_t *src, unsigned bytes)
{
    for (unsigned i=0;i<bytes;i+=2u)
        if (core->busRead16(core,address+i)!=(src[i]|src[i+1u]<<8))
            return false;
    return true;
}

static void rocket_sajadi_approach(struct mCore *core,uint32_t probe)
{
    const unsigned path[][3]={{1u<<5,12,4},{1u<<7,12,5},{1u<<5,11,5},{1u<<7,11,11},
        {1u<<5,5,11},{1u<<6,5,9},{1u<<5,2,9},{1u<<7,2,10}};
    rocket_sajadi_walk(core,probe,786u,path,sizeof(path)/sizeof(*path));
    rocket_step(core,1u<<5,10);
    rocket_step(core,0,20);
}

static void rocket_imported_battle(struct mCore *core,uint32_t probe,const char *directory,
        int enabled,uint32_t witness,uint32_t heap,const struct ResourceFile *resource,unsigned trainer)
{
    const char *const prefixes[]={"tre.burned.sajadi","hns.route35.bryan","hns.route35.kim"};
    const char *const labels[]={"sajadi","bryan","kim"};
    const char *const passes[]={"PASS_XGBA_SAJADI_BATTLE","PASS_XGBA_NATIVE_BRYAN","PASS_XGBA_NATIVE_KIM"};
    const unsigned original_ids[]={751u,31u,321u};
    char portrait_id[64], shot[64];
    if (trainer>=sizeof(prefixes)/sizeof(*prefixes))
        fail("Unsupported acceptance trainer");
    snprintf(portrait_id,sizeof(portrait_id),"%s.portrait.00",prefixes[trainer]);
    uint32_t min_free=UINT32_MAX,min_largest=UINT32_MAX;
    unsigned heap_samples=0, min_frame=0;
    bool min_portrait_visible=false;
    uint8_t portrait[2080];
    bool portrait_seen=false;
    bool compound=trainer==2u && getenv("XGBA_NATIVE_COMPOUND_KIM");
    const bool doubles=compound && getenv("XGBA_NATIVE_COMPOUND_DOUBLE");
    bool double_appear=false, double_switch=false;
    const bool player_back=doubles && getenv("XGBA_NATIVE_COMPOUND_PLAYER_BACK");
    const bool reshow_first=player_back && getenv("XGBA_RESHOW_SCRATCH_FIRST");
    const bool offline_queues=reshow_first && getenv("XGBA_OMIT_LOCAL_LINK_QUEUES");
    uint32_t queue_send=0,queue_recv=0;
    bool queue_witness=false;
    if (offline_queues) {
        queue_send=(uint32_t)strtoul(getenv("XGBA_OFFLINE_LINK_SEND"),NULL,10);
        queue_recv=(uint32_t)strtoul(getenv("XGBA_OFFLINE_LINK_RECV"),NULL,10);
        if (queue_send<0x02000000u || queue_send>0x0203fffcu || (queue_send&3u) ||
            queue_recv<0x02000000u || queue_recv>0x0203fffcu || (queue_recv&3u) || queue_recv==queue_send)
            fail("Invalid linked offline transport buffer symbols");
    }
    const char *cancel_env=reshow_first ? getenv("XGBA_RESHOW_CANCEL_ROUNDS") : NULL;
    const unsigned cancel_rounds=cancel_env?(unsigned)strtoul(cancel_env,NULL,10):0u;
    if (cancel_rounds>3u) fail("Unexpected re-show cancel count");
    bool four_art=false, reserve_art=false, party_initiated=false, switch_back_selected=false, returned_lead=false;
    uint32_t pfuncs=0, paction=0, pcursor=0, pmove=0, panim=0, pattacker=0;
    unsigned p_effect_frames=0, p_effect_obj=0;
    struct RocketHeapMinimum p_effect_heap={UINT32_MAX,UINT32_MAX,0};
    const char *p_fault=player_back ? getenv("XGBA_NATIVE_PLAYER_BACK_FAULT") : NULL;
    const struct ExtraResourceFile *p_reserve=NULL;
    unsigned p_reserve_reads=0, p_accept_reads=0;
    uint8_t p_stock[2080];
    uint8_t rayquaza[2080], latios[2080], gardevoir[2080];
    uint8_t weezing[2080];
    uint32_t double_flags=0u,double_count=0u;
    unsigned double_peak_obj=0u;
    uint32_t compound_w=0u;
    const struct ExtraResourceFile *compound_front=NULL;
    const char *fault_fallback=compound ? getenv("XGBA_NATIVE_COMPOUND_SWITCH_FAULT") : NULL;
    uint8_t fallback[4128];
    unsigned baseline_front_reads=0u, exact_oam_read_delta=0u;
    bool seen0=false, seen1=false, seen_bg=false;
    unsigned mark0=0u, mark1=0u, mark_bg=0u, frames0=0u, frames1=0u, frames_bridging=0u;
    uint32_t min0=UINT32_MAX,min1=UINT32_MAX,min_between=UINT32_MAX;
    unsigned clip_start=0u;
    uint8_t front0[2080], front1[4128], front1_vram[2080];
    uint8_t bgtiles[3136], bgmap[4096], bgpalette[96];
    if (compound) {
        rocket_record_directory=directory;
        rocket_record_ticks=0u;
        rocket_record_limit=cancel_rounds ? 32200u : player_back ? 25100u : doubles ? 23000u : 14000u;
        compound_w=(uint32_t)strtoul(getenv("XGBA_NATIVE_COMPOUND_WITNESS"),NULL,10);
        if (compound_w<0x02000000u || compound_w>0x02040000u-16u || (compound_w&3u))
            fail("Invalid linked compound witness address");
        rocket_compound_read(resource,"hns.route35.kim.front.00",front0,sizeof(front0));
        rocket_compound_read(resource,"hns.route35.kim.front.01",front1,sizeof(front1));
        for (unsigned i=0;i<resource->extra_count;++i)
            if (!strcmp(resource->extra[i].id,"hns.route35.kim.front.01"))
                compound_front=resource->extra+i;
        if (!compound_front) fail("Selected compound front wasn't registered");
        baseline_front_reads=compound_front->complete_reads;
        if (doubles) {
            const char *flags_env=getenv("XGBA_NATIVE_COMPOUND_DOUBLE_FLAGS");
            const char *count_env=getenv("XGBA_NATIVE_COMPOUND_DOUBLE_COUNT");
            if (!flags_env || !count_env) fail("Link witnesses required for actual doubles");
            double_flags=(uint32_t)strtoul(flags_env,NULL,10);
            double_count=(uint32_t)strtoul(count_env,NULL,10);
            if (double_flags<0x02000000u || double_flags>0x0203fffcu || (double_flags&3u) ||
                double_count<0x02000000u || double_count>=0x02040000u)
                fail("Invalid double battle witness address");
            rocket_compound_read(resource,"hns.route35.kim.front.02",weezing,sizeof(weezing));
        }
        if (player_back) {
            rocket_compound_read(resource,"hns.route35.kim.back.00",rayquaza,sizeof(rayquaza));
            rocket_compound_read(resource,"hns.route35.kim.back.01",latios,sizeof(latios));
            rocket_compound_read(resource,"hns.route35.kim.back.02",gardevoir,sizeof(gardevoir));
            for (unsigned i=0;i<resource->extra_count;++i)
                if (!strcmp(resource->extra[i].id,"hns.route35.kim.back.02"))
                    p_reserve=resource->extra+i;
            if (!p_reserve) fail("Missing authenticated player reserve page");
            p_reserve_reads=p_reserve->complete_reads;
            if (p_fault) {
                FILE *q=fopen(p_fault,"rb");
                if (!q || fread(p_stock,1,sizeof(p_stock),q)!=sizeof(p_stock) || fgetc(q)!=EOF || ferror(q))
                    fail("Missing exact linked stock player fallback");
                fclose(q);
                if (!memcmp(p_stock,gardevoir,sizeof(p_stock))) fail("Player fallback not distinct from donor");
            }
            pmove=(uint32_t)strtoul(getenv("XGBA_NATIVE_PLAYER_BACK_MOVE"),NULL,10);
            panim=(uint32_t)strtoul(getenv("XGBA_NATIVE_PLAYER_BACK_ANIM"),NULL,10);
            pattacker=(uint32_t)strtoul(getenv("XGBA_NATIVE_PLAYER_BACK_ATTACKER"),NULL,10);
            if (pmove<0x02000000u || pmove>0x0203fffeu || panim<0x02000000u || panim>0x0203ffffu ||
                pattacker<0x02000000u || pattacker>0x0203ffffu)
                fail("Invalid linked native effect symbols");
            pfuncs=(uint32_t)strtoul(getenv("XGBA_NATIVE_PLAYER_BACK_FUNCTIONS"),NULL,10);
            paction=(uint32_t)strtoul(getenv("XGBA_NATIVE_PLAYER_BACK_ACTION"),NULL,10)|1u;
            pcursor=(uint32_t)strtoul(getenv("XGBA_NATIVE_PLAYER_BACK_CURSOR"),NULL,10);
            if (pfuncs<0x03000000u || pfuncs>0x03007ff0u || pcursor<0x02000000u || pcursor>0x0203fffcu
                || paction<0x08000001u || paction>0x09ffffffu)
                fail("Invalid player action witnesses");
        }
        if (fault_fallback) {
            FILE *f=fopen(fault_fallback,"rb");
            if (!f || fread(fallback,1,sizeof(fallback),f)!=sizeof(fallback)
                || fgetc(f)!=EOF || ferror(f))
                fail("Could not read exact engine fallback graphics witness");
            fclose(f);
            if (!memcmp(fallback,front1,sizeof(fallback)))
                fail("Stock fallback and external art must differ");
        }
        rocket_compound_read(resource,"hns.route35.kim.arena.00",bgtiles,sizeof(bgtiles));
        rocket_compound_read(resource,"hns.route35.kim.arena.01",bgmap,sizeof(bgmap));
        rocket_compound_read(resource,"hns.route35.kim.arena.02",bgpalette,sizeof(bgpalette));
    }

    const uint32_t prior_portrait_loads=core->busRead32(core,witness);
    const struct ExtraResourceFile *art=NULL;
    for (unsigned i=0;i<resource->extra_count;++i)
        if (!strcmp(resource->extra[i].id,portrait_id))
            art=resource->extra+i;
    FILE *f=art ? fopen(resource->path,"rb") : NULL;
    if (!f || art->length!=sizeof(portrait) || fseeko(f,(off_t)art->offset,SEEK_SET) ||
        fread(portrait,1,sizeof(portrait),f)!=sizeof(portrait))
        fail("Missing original trainer portrait bytes for native OAM comparison");
    fclose(f);
    if (trainer) rocket_step(core,1u<<6,10);
    else rocket_sajadi_approach(core,probe);
    rocket_press(core,1u,130);
    snprintf(shot,sizeof(shot),"%s-01-original-intro",labels[trainer]);
    rhh_overworld_screen(core,directory,"emerald",shot,enabled);
    for (unsigned a=0; a<(cancel_rounds ? 2110u : player_back ? 1690u : doubles ? 1540u : 920u) && !core->busRead32(core,witness+4u); ++a) {
        for (unsigned f=0;f<14u;++f) {
            uint32_t free_bytes,largest;
            if (player_back && four_art && (!party_initiated || (p_effect_frames && !switch_back_selected))
                && core->busRead32(core,pfuncs)==paction) {
                const bool switch_back=party_initiated;
                party_initiated=true;
                switch_back_selected=switch_back;
                if (!switch_back && cancel_rounds) {
                    uint32_t cancel_largest=UINT32_MAX, cancel_total=UINT32_MAX;
                    for (unsigned i=0;i<cancel_rounds;++i) {
                        const unsigned cursor=core->busRead8(core,pcursor);
                        if (cursor&1u) rocket_press(core,1u<<5u,3);
                        if (!(cursor&2u)) rocket_press(core,1u<<7u,3);
                        if (core->busRead8(core,pcursor)!=2u) fail("Repeat did not select Pokemon menu");
                        rocket_press(core,1u,80);
                        if (core->busRead32(core,pfuncs)==paction) fail("Repeat did not actually enter party screen");
                        if (i==0u) rhh_overworld_screen(core,directory,"emerald","kim-cancel-real-party-menu",enabled);
                        rocket_press(core,1u<<1u,100);
                        for (unsigned wait=0u;wait<180u && core->busRead32(core,pfuncs)!=paction;++wait)
                            rocket_step(core,0u,1);
                        uint32_t total,largest;
                        if (core->busRead32(core,pfuncs)!=paction ||
                            !rocket_art_in_oam(core,front0,true) || !rocket_art_in_oam(core,weezing,true) ||
                            !rocket_art_in_oam(core,rayquaza,true) || !rocket_art_in_oam(core,latios,true) ||
                            core->busRead32(core,probe+RHH_PAGE_RESIDENT) || core->busRead32(core,probe+RHH_LEASE_OWNER) ||
                            p_reserve->complete_reads!=p_reserve_reads || !rocket_sajadi_heap(core,heap,&total,&largest))
                            fail("Repeat cancel changed active art, loaded reserve, leaked resources, or lost controls");
                        if (i==cancel_rounds-1u) rhh_overworld_screen(core,directory,"emerald","kim-cancel-returned-real-battle",enabled);
                        if (largest<9820u || total<9820u) fail("Party cancel fell below verified post-re-show headroom");
                        if (largest<cancel_largest) cancel_largest=largest;
                        if (total<cancel_total) cancel_total=total;
                        printf("XGBA_RESHOW_CANCEL iteration=%u largest=%u free=%u active_art=4 lease=0 reserve_reads=0\n",
                               i+1u,largest,total);
                    }
                    printf("PASS_XGBA_RESHOW_CANCEL repeats=%u minimum_largest=%u minimum_total_free=%u\n",
                           cancel_rounds,cancel_largest,cancel_total);
                }
                if (p_fault && !switch_back) {
                    if (compound_short_delivered || compound_short_target || p_reserve->complete_reads!=p_reserve_reads)
                        fail("Player reserve page was touched before the actual switch");
                    compound_short_target=p_reserve;
                }
                const unsigned menu=core->busRead8(core,pcursor);
                if (menu&1u) rocket_press(core,1u<<5,3);
                if (!(menu&2u)) rocket_press(core,1u<<7,3);
                if (core->busRead8(core,pcursor)!=2u) fail("Player Pokemon submenu was not selected by D-pad");
                rocket_press(core,1u,80);
                if (!switch_back) rhh_overworld_screen(core,directory,"emerald","kim-player-party-before-switch",enabled);
                rocket_press(core,1u<<4,8); /* right from active left to reserve at top right */
                if (!switch_back) rhh_overworld_screen(core,directory,"emerald","kim-player-party-reserve-selected",enabled);
                rocket_press(core,1u,25);  /* choose reserve */
                rocket_press(core,1u,100); /* Shift */
                if (!switch_back) rhh_overworld_screen(core,directory,"emerald","kim-player-party-switch-confirmed",enabled);
            }
            uint32_t primary=f==0u?1u:0u;
            if (player_back && party_initiated && core->busRead32(core,pfuncs)==paction &&
                (core->busRead8(core,pcursor)&2u))
                primary=f==0u?1u<<6:0u; /* restore Fight after previous switch */
            rocket_step(core,primary,1);
            if (!portrait_seen && core->busRead32(core,witness)>prior_portrait_loads && rocket_sajadi_portrait_in_oam(core,portrait)) {
                portrait_seen=true;
                snprintf(shot,sizeof(shot),"%s-02-original-portrait",labels[trainer]);
                rhh_overworld_screen(core,directory,"emerald",shot,enabled);
            }
            if (compound && (portrait_seen || a>90u)) {
                const unsigned elapsed=132u+14u*a+f+1u;
                const uint32_t loaded=core->busRead32(core,compound_w);
                if (!seen0 && (loaded & 1u) && rocket_art_in_oam(core,front0,doubles)) {
                    seen0=true; mark0=elapsed;
                    if (fault_fallback && !doubles) {
                        if (compound_short_delivered) fail("Switch fault already consumed on first opponent");
                        compound_short_target=compound_front;
                    }
                    rhh_overworld_screen(core,directory,"emerald","kim-compound-firered-magcargo-front",enabled);
                }
                if (player_back && !four_art && (loaded&0x305u)==0x305u &&
                    core->busRead8(core,double_count)==4u &&
                    rocket_art_in_oam(core,front0,true) && rocket_art_in_oam(core,weezing,true) &&
                    rocket_art_in_oam(core,rayquaza,true) && rocket_art_in_oam(core,latios,true)) {
                    four_art=true;
                    if (offline_queues) {
                        if (core->busRead32(core,double_flags)!=0xdu ||
                            core->busRead32(core,queue_send) || core->busRead32(core,queue_recv))
                            fail("Exact offline four-art battle still allocated link queues or changed mode");
                        queue_witness=true;
                    }
                    printf("WITNESS_XGBA_SIMULTANEOUS_EXTERNAL_ART fronts=2 backs=2 frame=%u\n",elapsed);
                    fflush(stdout);
                    rhh_overworld_screen(core,directory,"emerald","kim-doubles-four-active-donor-art",enabled);
                }
                if (player_back && !reserve_art && (((loaded&0x605u)==0x605u) ||
                    (p_fault && compound_short_delivered && (loaded&0x605u)==0x205u)) &&
                    core->busRead8(core,double_count)==4u &&
                    rocket_art_in_oam(core,front0,true) && rocket_art_in_oam(core,weezing,true) &&
                    rocket_art_in_oam(core,p_fault ? p_stock : gardevoir,true) && rocket_art_in_oam(core,latios,true) &&
                    !rocket_art_in_oam(core,rayquaza,true)) {
                    if (core->busRead32(core,probe+RHH_PAGE_RESIDENT) || core->busRead32(core,probe+RHH_LEASE_OWNER))
                        fail("Incoming player rear art reached OAM while the provider held a lease");
                    reserve_art=true;
                    p_accept_reads=p_reserve->complete_reads-p_reserve_reads;
                    fprintf(stderr,"WITNESS_XGBA_NATIVE_PLAYER_SWITCH reserve=gardevoir fronts=2 backs=2 frame=%u\n",elapsed);
                    rhh_overworld_screen(core,directory,"emerald","kim-gba-player-reserve-four-donor-art",enabled);
                }
                if (player_back && switch_back_selected && !returned_lead &&
                    rocket_art_in_oam(core,rayquaza,true) && rocket_art_in_oam(core,latios,true) &&
                    !rocket_art_in_oam(core,gardevoir,true) && !(p_fault && rocket_art_in_oam(core,p_stock,true))) {
                    returned_lead=true;
                    rhh_overworld_screen(core,directory,"emerald","kim-gba-player-original-lead-restored",enabled);
                }
                if (doubles && elapsed==2000u)
                    fprintf(stderr,"doubles live flags=%" PRIx32 " count=%u first=%u second=%u\n",
                        core->busRead32(core,double_flags),core->busRead8(core,double_count),
                        rocket_art_in_oam(core,front0,true),rocket_art_in_oam(core,weezing,true));
                if (doubles && seen0 && !double_appear && (loaded&4u) &&
                    (core->busRead32(core,double_flags)&9u)==9u &&
                    core->busRead8(core,double_count)==4u &&
                    rocket_art_in_oam(core,front0,doubles) &&
                    rocket_art_in_oam(core,weezing,doubles)) {
                    double_appear=true;
                    if (fault_fallback) compound_short_target=compound_front;
                    rhh_overworld_screen(core,directory,"emerald","kim-doubles-two-active-donor-fronts",enabled);
                }
                if (seen0 && !seen1 && ((loaded & 2u) || (fault_fallback && compound_short_delivered))) {
                    const uint8_t *expected=fault_fallback ? fallback : front1;
                    memcpy(front1_vram+2048u,expected+4096u,32u);
                    for (unsigned off=0;off<4096u;off+=2048u) {
                        memcpy(front1_vram,expected+off,2048u);
                        if (rocket_art_in_oam(core,front1_vram,doubles))
                            { seen1=true; mark1=elapsed; break; }
                    }
                    if (seen1) {
                        if (core->busRead32(core,probe+RHH_PAGE_RESIDENT) ||
                            core->busRead32(core,probe+RHH_LEASE_OWNER))
                            fail("Second opponent was shown while a provider page remained leased");
                        exact_oam_read_delta=compound_front->complete_reads-baseline_front_reads;
                        rhh_overworld_screen(core,directory,"emerald",fault_fallback ?
                            "kim-compound-stock-tentacruel-fallback":"kim-compound-emerald-tentacruel-front",enabled);
                    }
                }
                if (doubles && seen1 && !double_switch &&
                    (core->busRead32(core,double_flags)&9u)==9u && core->busRead8(core,double_count)==4u &&
                    (rocket_art_in_oam(core,front0,doubles) || rocket_art_in_oam(core,weezing,doubles))) {
                    const uint8_t *expected=fault_fallback ? fallback : front1;
                    memcpy(front1_vram+2048u,expected+4096u,32u);
                    for (unsigned off=0;off<4096u;off+=2048u) {
                        memcpy(front1_vram,expected+off,2048u);
                        if (rocket_art_in_oam(core,front1_vram,doubles))
                            { double_switch=true; break; }
                    }
                    if (double_switch)
                        rhh_overworld_screen(core,directory,"emerald","kim-doubles-remaining-spot-after-switch",enabled);
                }
                if (doubles && double_appear && (core->busRead32(core,double_flags)&9u)==9u) {
                    unsigned visible=0u;
                    for (unsigned n=0;n<128u;++n) {
                        const uint32_t oa=0x07000000u+n*8u;
                        const uint16_t a0=core->busRead16(core,oa);
                        const uint16_t a1=core->busRead16(core,oa+2u);
                        if ((a0&0x0300u)!=0x0200u && (a0&255u)<160u && (a1&511u)<240u)
                            ++visible;
                    }
                    if (visible>double_peak_obj) double_peak_obj=visible;
                    if (reserve_art && core->busRead16(core,pmove)==585u && core->busRead8(core,panim)
                        && core->busRead8(core,pattacker)==0u) {
                        if (!p_effect_frames)
                            rhh_overworld_screen(core,directory,"emerald","kim-gba-player-moonblast",enabled);
                        ++p_effect_frames;
                        if (visible>p_effect_obj) p_effect_obj=visible;
                        uint32_t effect_free,effect_largest;
                        if (rocket_sajadi_heap(core,heap,&effect_free,&effect_largest)) {
                            if (effect_largest<p_effect_heap.largest)
                                rocket_effect_holes(core,heap,elapsed,rocket_record_ticks,585u,effect_free,effect_largest);
                            if (effect_free<p_effect_heap.free) p_effect_heap.free=effect_free;
                            if (effect_largest<p_effect_heap.largest) p_effect_heap.largest=effect_largest;
                            ++p_effect_heap.count;
                        }
                    }
                }
                if (!seen_bg && core->busRead32(core,compound_w+8u)==7u &&
                    rocket_compound_linked(core,0x06008000u,bgtiles,sizeof(bgtiles)) &&
                    rocket_compound_linked(core,0x0600d000u,bgmap,sizeof(bgmap)) &&
                    rocket_compound_linked(core,0x05000040u,bgpalette,sizeof(bgpalette))) {
                    seen_bg=true; mark_bg=elapsed;
                }
            }
            if (core->busRead32(core,witness) && rocket_sajadi_heap(core,heap,&free_bytes,&largest)) {
                if (free_bytes<min_free) {
                    min_free=free_bytes;
                    min_frame=132u+14u*a+f+1u;
                    min_portrait_visible=portrait_seen;
                }
                if (largest<min_largest) {
                    min_largest=largest;
                    if (player_back && largest<8252u)
                        printf("XGBA_PLAYER_FIRST_HEAP_LOW frame=%u lcd_frame=%u phase=%s move=%u active=%u free=%u largest=%u\n",
                            132u+14u*a+f+1u,rocket_record_ticks,
                            !party_initiated ? "opening" : !reserve_art ? "incoming" :
                            !switch_back_selected ? "reserve_active" : !returned_lead ? "returning" : "lead_restored",
                            core->busRead16(core,pmove),core->busRead8(core,panim),free_bytes,largest);
                }
                ++heap_samples;
                if (compound && seen0) {
                    const uint32_t load=core->busRead32(core,compound_w);
                    if (seen1) { ++frames1; if (largest<min1) min1=largest; }
                    else if ((load&2u) || (fault_fallback && compound_short_delivered)) { ++frames_bridging; if (largest<min_between) min_between=largest; }
                    else { ++frames0; if (largest<min0) min0=largest; }
                }
            }
        }
        if (core->busRead32(core,witness) && a%8u==0) {
            snprintf(shot,sizeof(shot),"%s-02-native-battle",labels[trainer]);
            rhh_overworld_screen(core,directory,"emerald",shot,enabled);
        }
    }
    fprintf(stderr,"RHH Imported trainer battle: portrait=%u exact_oam=%u defeat=%u x=%u y=%u\n",core->busRead32(core,witness),portrait_seen,core->busRead32(core,witness+4u),core->busRead32(core,probe+RHH_LIVE_X),core->busRead32(core,probe+RHH_LIVE_Y));
    if (!portrait_seen || !core->busRead32(core,witness) || core->busRead32(core,witness+4u)!=1u)
        fail("Imported trainer did not complete a native trainer defeat with the external portrait");
    rocket_step(core,0,80);
    printf("%s original_trainer=%u native_defeat=1 external_portrait=1 heap_samples=%u min_free=%u min_largest=%u min_frame_from_interaction=%u stage=%s\n",
            passes[trainer],original_ids[trainer],
            heap_samples,heap_samples?min_free:0u,heap_samples?min_largest:0u,min_frame,
            min_portrait_visible ? "portrait_seen_or_later" : "portrait_loading");
    if (compound) {
        const uint32_t loaded=core->busRead32(core,compound_w);
        const uint32_t moves=core->busRead32(core,compound_w+4u);
        const uint32_t arena=core->busRead32(core,compound_w+8u);
        uint32_t returned_free=0u,returned_largest=0u;
        const bool return_heap=rocket_sajadi_heap(core,heap,&returned_free,&returned_largest);
        const bool reads_ok=(!fault_fallback && exact_oam_read_delta>=2u) ||
            (fault_fallback && exact_oam_read_delta==1u && compound_short_delivered==1u &&
             compound_short_bytes+1u==compound_front->length && !compound_short_target);
        const uint32_t expected_loaded=(fault_fallback ? 1u : 3u) | (doubles ? 4u : 0u);
        const uint32_t expected_moves=doubles ? 7u : 3u;
        const bool p_read_ok=p_fault
            ? (p_accept_reads==0u && compound_short_delivered==1u && compound_short_bytes==2079u && !compound_short_target)
            : (p_accept_reads>=1u);
        if (player_back && (min_largest<5708u || min_free<8220u || returned_largest<87840u || returned_free<87840u))
            fail("Pinned player-back stress fell below its known contiguous or total native heap baseline");
        if (offline_queues && (!queue_witness || core->busRead32(core,queue_send) || core->busRead32(core,queue_recv)))
            fail("The offline fixture did not preserve its omitted queue lifecycle");
        if (offline_queues)
            printf("PASS_XGBA_EXACT_OFFLINE_NO_LINK_QUEUES live_flags=d native_active_art=4 send=0 recv=0 minimum_total=%u minimum_largest=%u moonblast_total=%u moonblast_largest=%u\n",
                min_free,min_largest,p_effect_heap.free,p_effect_heap.largest);
        if (reshow_first && (min_largest<8252u || min_free<8252u || p_effect_heap.largest<9820u || p_effect_heap.free<9820u))
            fail("Opt-in order did not retain the verified ordinary re-show and move headroom");
        if ((player_back && (!four_art || !reserve_art || !returned_lead || !p_effect_frames || !p_effect_heap.count || !p_read_ok)) || !seen0 || !seen1 || !seen_bg || (loaded & ~(p_fault ? 0x400u : 0u))!=(expected_loaded | (player_back ? (p_fault ? 0x300u : 0x700u) : 0u)) || moves!=expected_moves || arena!=7u ||
            !frames0 || !frames1 || !frames_bridging || !return_heap || !reads_ok ||
            (doubles && (!double_appear || !double_switch))) {
            fprintf(stderr,"compound: observed=%u,%u,%u loaded=%u moves=%u arena=%u frames=%u,%u,%u return=%u\n",
                seen0,seen1,seen_bg,loaded,moves,arena,frames0,frames_bridging,frames1,return_heap);
            if (doubles) fprintf(stderr,"doubles: simultaneous initial=%u switch=%u\n",double_appear,double_switch);
            fail("Compound battle did not prove both original fronts, both moves, exact arena and heap transition");
        }
        printf("PASS_XGBA_COMPOUND_BATTLE arena=fire_red_grass hns_map_portrait=1 emerald_field=1 "
               "first=tre_record_firered_art second=%s moves=emerald_protect_detect "
               "arena_frame=%u first_frame=%u switch_frame=%u heap_largest_bytes=%u,%u,%u "
               "heap_samples=%u,%u,%u heap_return_free=%u heap_return_largest=%u clip=%u:%u\n",
               fault_fallback ? "hns_record_rhh_fallback_art" : "hns_record_emerald_art",
               mark_bg,mark0,mark1,min0,min_between,min1,frames0,frames_bridging,frames1,
               returned_free,returned_largest,clip_start,rocket_record_ticks/5u);
        if (fault_fallback)
            printf("PASS_XGBA_COMPOUND_SWITCH_FALLBACK id=%s offset=%" PRIu64 " size=%" PRIu64
                   " actual=%zu completed_prefetch_reads=%u exact_stock_oam=1 "
                   "first_active_before_fault=1 lease_released_before_oam=1\n",
                   compound_front->id,compound_front->offset,compound_front->length,
                   compound_short_bytes,exact_oam_read_delta);
        else
            printf("PASS_XGBA_COMPOUND_FRONT_SEEK id=%s offset=%" PRIu64 " size=%" PRIu64
                   " complete_guest_reads_since_preflight=%u exact_oam=1\n",
                   compound_front->id,compound_front->offset,compound_front->length,exact_oam_read_delta);
        if (player_back)
            printf("PASS_XGBA_PLAYER_BACK_SWITCH fronts=2 backs=2 reserve=gardevoir short=%u complete_reads_at_visible=%u moonblast_native_frames=%u peak_visible_obj=%u effect_heap_free=%u effect_heap_largest=%u lease=0\n",
                p_fault ? compound_short_delivered : 0u,p_accept_reads,p_effect_frames,p_effect_obj,p_effect_heap.free,p_effect_heap.largest);
        if (doubles)
            printf("PASS_XGBA_COMPOUND_DOUBLE first_two_donor_fronts_simultaneous=1 "
                   "reserve_transition_with_existing_opponent=1 battlers=4 moves=protect_splash_detect "
                   "minimum_total_free=%u minimum_largest=%u peak_visible_obj=%u\n",min_free,min_largest,double_peak_obj);
        rocket_record_directory=NULL;
    }
    snprintf(shot,sizeof(shot),"%s-03-return-to-field",labels[trainer]);
    rhh_overworld_screen(core,directory,"emerald",shot,enabled);
}

static void rocket_sajadi_missing(struct mCore *core,uint32_t probe,const uint32_t *addr,
        unsigned sajadiSym,const struct XgbaGbaDevice *device,uint32_t expected_field)
{
#define MISSING_WITNESS(i) core->busRead32(core,addr[(i)])
    if (device->failed_reads!=1u || device->provider_not_found!=1u ||
        MISSING_WITNESS(ROCKET_REFUSAL)!=1u || MISSING_WITNESS(ROCKET_CONFIRM) ||
        MISSING_WITNESS(ROCKET_DISPATCH) || MISSING_WITNESS(sajadiSym) ||
        core->busRead32(core,probe+RHH_PAGE_RESIDENT) ||
        core->busRead32(core,probe+RHH_LEASE_OWNER) || MISSING_WITNESS(ROCKET_SAVE_WRITES))
        fail("Missing external portrait failed to refuse before overworld travel");
    rocket_press(core,1u<<1,100);
    rocket_press(core,1u<<1,100);
    rocket_press(core,1u<<1,25);
    if (MISSING_WITNESS(ROCKET_CANCEL)!=1u || core->busRead32(core,probe+RHH_LIVE_LAYOUT)!=10u ||
        MISSING_WITNESS(ROCKET_FIELD)!=expected_field || MISSING_WITNESS(ROCKET_SAVE_WRITES))
        fail("Missing portrait left home controls locked or modified the save");
    puts("PASS_XGBA_SAJADI_MISSING_PORTRAIT refused=1 native_battle=0 guest_save_writes=0");
#undef MISSING_WITNESS
}

static void rocket_johto_cross(struct mCore *core,uint32_t probe,unsigned key,
                                unsigned layout,unsigned x,unsigned y)
{
    for (unsigned n=0;n<22u && core->busRead32(core,probe+RHH_LIVE_LAYOUT)!=layout;++n)
        rocket_step(core,key,1);
    for (unsigned n=0;n<600u && core->busRead32(core,probe+RHH_LIVE_LAYOUT)!=layout;++n)
        rocket_step(core,0,1);
    rocket_step(core,0,85);
    fprintf(stderr,"RHH Johto crossing layout=%u x=%u y=%u expected=%u:%u,%u\n",
            core->busRead32(core,probe+RHH_LIVE_LAYOUT),
            core->busRead32(core,probe+RHH_LIVE_X),core->busRead32(core,probe+RHH_LIVE_Y),layout,x,y);
    if (core->busRead32(core,probe+RHH_LIVE_LAYOUT)!=layout ||
        core->busRead32(core,probe+RHH_LIVE_X)!=x || core->busRead32(core,probe+RHH_LIVE_Y)!=y ||
        core->busRead32(core,probe+RHH_LEASE_OWNER))
        fail("Native D-pad did not cross the authenticated Johto doorway");
}

struct RocketStressLead { uint32_t ptr; uint8_t raw[100]; };

static struct RocketStressLead rocket_stress_read_lead(struct mCore *core)
{
    const char *party=getenv("XGBA_NATIVE_STRESS_PARTY_PTR");
    const char *count=getenv("XGBA_NATIVE_STRESS_COUNT_PTR");
    if (!party || !count) fail("Missing lead snapshot symbols");
    const uint32_t count_ptr=core->busRead32(core,strtoul(count,NULL,10));
    struct RocketStressLead lead={.ptr=core->busRead32(core,strtoul(party,NULL,10))};
    if (count_ptr<0x02000000u || count_ptr>=0x02040000u ||
        lead.ptr<0x02000000u || lead.ptr+sizeof(lead.raw)>0x02040000u ||
        core->busRead8(core,count_ptr)!=1u)
        fail("Native stress needs the pinned one-mon fixture");
    for (size_t i=0;i<sizeof(lead.raw);++i)
        lead.raw[i]=core->busRead8(core,lead.ptr+i);
    return lead;
}

/* The fixture's pinned 100-byte Gen III party record. Walking can advance
 * friendship and consequently change the encrypted byte and its checksum.
 * All other bytes, including stats and PP, must remain exactly unchanged. */
static unsigned rocket_stress_check_lead(const struct RocketStressLead *a,
                                         const struct RocketStressLead *b)
{
    const uint8_t growth_slots[24]={0,0,0,0,0,0,1,1,2,3,2,3,1,1,2,3,2,3,1,1,2,3,2,3};
    const uint32_t personality=(uint32_t)a->raw[0]|((uint32_t)a->raw[1]<<8)|
        ((uint32_t)a->raw[2]<<16)|((uint32_t)a->raw[3]<<24);
    const unsigned friend_off=32u+12u*growth_slots[personality%24u]+9u;
    const unsigned key=a->raw[1]^a->raw[5];
    const unsigned friendship_a=a->raw[friend_off]^key, friendship_b=b->raw[friend_off]^key;
    if (a->ptr!=b->ptr || friendship_b<friendship_a)
        fail("Unexpected lead replacement or friendship decrease on route");
    for (size_t i=0;i<sizeof(a->raw);++i)
        if (i!=28u && i!=29u && i!=friend_off && a->raw[i]!=b->raw[i])
            fail("Native mixed-stress changed a lead byte outside friendship/checksum");
    const unsigned check_a=a->raw[28]+256u*a->raw[29],check_b=b->raw[28]+256u*b->raw[29];
    if (check_b!=((check_a+256u*(friendship_b-friendship_a))&0xffffu))
        fail("Native mixed-stress friendship checksum delta was invalid");
    return friendship_b-friendship_a;
}

static bool rocket_johto_circuit(struct mCore *core,uint32_t probe,const char *directory,
                                const struct ResourceFile *resource,uint32_t witness,uint32_t heap,
                                const struct XgbaGbaDevice *device,bool first)
{
    const unsigned to_gate[][3]={{1u<<5,38,23},{1u<<6,38,21},{1u<<5,35,21},
        {1u<<6,35,14},{1u<<6,35,8},{1u<<5,33,8}};
    if (first) rocket_sajadi_walk(core,probe,787u,to_gate,sizeof(to_gate)/sizeof(*to_gate));
    rocket_johto_cross(core,probe,1u<<6,788,7,8);
    rhh_overworld_screen(core,directory,"emerald","johto-gatehouse",1);
    rocket_sajadi_walk(core,probe,788u,(const unsigned [][3]){{1u<<6,7,2}},1);
    const char *fault=getenv("XGBA_NATIVE_MIXED_PARTY_FAULT");
    if (fault) {
        const uint32_t before=device->failed_reads;
        const uint32_t absent=device->provider_not_found;
        const uint32_t bad=device->provider_bad_sha256;
        for (unsigned retry=1;retry<=3u;++retry) {
            for (unsigned f=0;f<100u && device->failed_reads<before+retry;++f)
                rocket_step(core,1u<<6,1);
            rocket_step(core,0,85);
            if (device->failed_reads!=before+retry ||
                device->provider_not_found!=absent+(!strcmp(fault,"missing")?retry:0u) ||
                device->provider_bad_sha256!=bad+(!strcmp(fault,"corrupt")?retry:0u) ||
                core->busRead32(core,probe+RHH_LIVE_LAYOUT)!=788u ||
                core->busRead32(core,probe+RHH_LIVE_X)!=7u ||
                core->busRead32(core,probe+RHH_LIVE_Y)!=1u ||
                core->busRead32(core,probe+RHH_LEASE_OWNER) ||
                core->busRead32(core,witness+8u) || core->busRead32(core,witness+12u) ||
                core->busRead32(core,witness+16u) || core->busRead32(core,witness+20u) ||
                core->busRead32(core,witness+24u))
                fail("Mixed party fault did not leave the gate and trainer state intact");
            rocket_sajadi_walk(core,probe,788u,(const unsigned [][3]){{1u<<7,7,2}},1);
        }
        rocket_sajadi_walk(core,probe,788u,(const unsigned [][3]){{1u<<7,7,8}},1);
        rocket_johto_cross(core,probe,1u<<7,787,33,8);
        return false;
    }
    rocket_johto_cross(core,probe,1u<<6,789,13,47);
    rhh_overworld_screen(core,directory,"emerald","johto-route35",1);
    const bool double_only=getenv("XGBA_NATIVE_COMPOUND_DOUBLE")!=NULL;
    if (first && getenv("XGBA_NATIVE_BRYAN")) {
        const unsigned toward[][3]={{1u<<6,13,40},{1u<<6,13,36},{1u<<4,20,36},{1u<<4,25,36},{1u<<6,25,29},{1u<<6,25,23},{1u<<5,19,23},{1u<<6,19,16},{1u<<6,19,9},{1u<<4,26,9},{1u<<4,31,9},{1u<<7,31,16},{1u<<7,31,23},{1u<<7,31,30},{1u<<7,31,37},{1u<<7,31,40},{1u<<5,24,40},{1u<<5,20,40},{1u<<7,20,42},{1u<<5,18,42}};
        const unsigned back[][3]={{1u<<4,19,42},{1u<<6,19,40},{1u<<4,26,40},{1u<<4,30,40},{1u<<6,30,39},{1u<<4,31,39},{1u<<6,31,32},{1u<<6,31,25},{1u<<6,31,18},{1u<<6,31,11},{1u<<6,31,9},{1u<<5,24,9},{1u<<5,19,9},{1u<<7,19,16},{1u<<7,19,23},{1u<<7,19,25},{1u<<4,25,25},{1u<<7,25,32},{1u<<7,25,38},{1u<<5,18,38},{1u<<5,16,38},{1u<<7,16,45},{1u<<7,16,47},{1u<<5,13,47}};
        if (getenv("XGBA_NATIVE_KIM")) {
            const unsigned to_kim[][3]={{1u<<6,13,40},{1u<<6,13,39},{1u<<5,10,39}};
            const unsigned from_kim[][3]={{1u<<4,13,39},{1u<<7,13,40},{1u<<7,13,47}};
            rocket_sajadi_walk(core,probe,789u,to_kim,sizeof(to_kim)/sizeof(*to_kim));
            rocket_imported_battle(core,probe,directory,1,witness+16u,heap,resource,2u);
            if (getenv("XGBA_NATIVE_MIXED_KIM")) {
                if (core->busRead32(core,witness+24u)!=7u)
                    fail("Mixed trainer did not use live Emerald field art, TRE Magcargo or Emerald Protect");
                puts("PASS_XGBA_MIXED_TRAINER emerald_field=1 hns_portrait=1 tre_magcargo_level=73 emerald_protect_used=1");
            }
            if (core->busRead32(core,witness+4u)!=(double_only ? 0u : 1u) || core->busRead32(core,witness+8u) ||
                core->busRead32(core,witness+12u) || core->busRead32(core,witness+20u)!=1u)
                fail("Defeating Kim affected Bryan or Sajadi");
            rocket_sajadi_walk(core,probe,789u,from_kim,sizeof(from_kim)/sizeof(*from_kim));
        }
        if (!double_only) {
            rocket_sajadi_walk(core,probe,789u,toward,sizeof(toward)/sizeof(*toward));
            rocket_imported_battle(core,probe,directory,1,witness+8u,heap,resource,1u);
            if (core->busRead32(core,witness+4u)!=1u || core->busRead32(core,witness+12u)!=1u)
                fail("Trainer defeat flags were not independent after the second battle");
            rocket_sajadi_walk(core,probe,789u,back,sizeof(back)/sizeof(*back));
        }
    }
    rocket_johto_cross(core,probe,1u<<7,788,7,2);
    rocket_sajadi_walk(core,probe,788u,(const unsigned [][3]){{1u<<7,7,8}},1);
    rocket_johto_cross(core,probe,1u<<7,787,33,8);
    if (first) puts("PASS_XGBA_NATIVE_ROUTE35 crossings=4 two_way=1 authenticated=1");
    return true;
}

static void xgba_expansion_native_rocket(struct mCore *core, uint32_t probe,
        const char *addresses, const char *directory, const struct XgbaGbaDevice *device,
        const struct ResourceFile *resource, int enabled, bool write_flash, bool cold_continue)
{
    bool three=false, sajadi=false;
    const char *signoff = getenv("XGBA_SAJADI_SIGNOFF");
    const bool loss = signoff && !strcmp(signoff,"loss");
    const char *loss_arg=getenv("XGBA_NATIVE_BLACKOUTS");
    char *loss_end=NULL;
    unsigned long configured_losses=loss_arg ? strtoul(loss_arg,&loss_end,10) : 1u;
    if (loss && (!configured_losses || configured_losses>8u ||
                 (loss_arg && (loss_end==loss_arg || *loss_end))))
        fail("Native blackout stress requires one to eight cycles");
    const unsigned loss_count=loss ? (unsigned)configured_losses : 0u;
    const bool missing = signoff && !strcmp(signoff,"missing");
    const bool double_only=getenv("XGBA_NATIVE_COMPOUND_DOUBLE")!=NULL;
    for (unsigned i=0;i<resource->extra_count;++i) {
        if (!strcmp(resource->extra[i].id,"hns.goldenrod.grid.00")) three=true;
        if (!strcmp(resource->extra[i].id,"tre.burned.sajadi.field.00")) sajadi=true;
    }
    const unsigned symbols=ROCKET_SYMBOL_COUNT+(three?1u:0u)+(sajadi?2u:0u)+(loss?1u:0u);
    uint32_t addr[ROCKET_SYMBOL_COUNT+4u];
    const unsigned sajadiSym=ROCKET_SYMBOL_COUNT+1u;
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
        if (sajadi && double_only) {
            if (RR(sajadiSym) || core->busRead32(core,addr[sajadiSym]+4u)
                || core->busRead32(core,addr[sajadiSym]+8u) ||
                core->busRead32(core,addr[sajadiSym]+12u) ||
                core->busRead32(core,addr[sajadiSym]+16u) ||
                core->busRead32(core,addr[sajadiSym]+20u)!=1u)
                fail("Cold doubles did not preserve Kim alone with independent unset flags");
            puts("PASS_XGBA_NATIVE_KIM_COLD native_defeat=1 independent_flags=1");
        } else if (sajadi) {
            if (core->busRead32(core,addr[sajadiSym]+4u)!=1u || RR(sajadiSym))
                fail("Cold Continue lost the independently registered native trainer defeat");
            puts("PASS_XGBA_SAJADI_COLD_DEFEAT");
            if (getenv("XGBA_NATIVE_BRYAN")) {
                if (core->busRead32(core,addr[sajadiSym]+8u) ||
                    core->busRead32(core,addr[sajadiSym]+12u)!=1u)
                    fail("Cold Continue did not restore Bryan's independent defeat");
                puts("PASS_XGBA_NATIVE_BRYAN_COLD native_defeat=1 independent_flags=1");
                if (getenv("XGBA_NATIVE_KIM")) {
                    if (core->busRead32(core,addr[sajadiSym]+16u) ||
                        core->busRead32(core,addr[sajadiSym]+20u)!=1u)
                        fail("Cold Continue did not restore Kim's independent defeat");
                    puts("PASS_XGBA_NATIVE_KIM_COLD native_defeat=1 independent_flags=1");
                }
            }
        }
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
            if (missing) {
                rocket_sajadi_missing(core,probe,addr,sajadiSym,device,0x80010001u);
                return;
            }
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
            if (sajadi && !double_only) {
                for (unsigned n=0;n<20u && !(RR(ROCKET_FIELD)&0x80000000u);++n)
                    rocket_press(core,1u,150);
                rocket_sajadi_approach(core,probe);
                rocket_press(core,1u,180);
                if (RR(sajadiSym) || core->busRead32(core,addr[sajadiSym]+4u)!=1u ||
                    RR(ROCKET_FIELD)!=0x80010001u || device->failed_reads)
                    fail("Cold revisit of defeated trainer unexpectedly restarted a battle or locked the field");
                puts("PASS_XGBA_SAJADI_COLD_REVISIT native_rebattle=0 controls_unlocked=1");
            }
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
    uint32_t expected_party=three?core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u):0u;
    if (enabled && !signoff && !getenv("XGBA_NATIVE_ROUTE35")) {
        rocket_record_directory=directory;
        rocket_record_ticks=0;
        rocket_record_limit=sajadi ? 22000u : three ? 12000u : tre ? 5400u : 3600u;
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
    if (enabled && missing) {
        rocket_sajadi_missing(core,probe,addr,sajadiSym,device,0x80000000u);
        return;
    }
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

        uint32_t reentry_free=0, reentry_largest=0;
        for (unsigned rematch=0; sajadi && rematch<loss_count; ++rematch) {
            const uint32_t initial_loads=RR(sajadiSym);
            const uint32_t party=addr[sajadiSym+2u], hp=party+86u, speed=party+94u;
            rocket_sajadi_approach(core,probe);
            /* Test setup only: one HP and low speed. The actual KO,
             * blackout, healing and return are ordinary game code. */
            if (core->busRead16(core,hp)<2u || core->busRead16(core,speed)<2u)
                fail("Weak-party setup did not find the expected live lead");
            const uint16_t original_speed=core->busRead16(core,speed);
            core->busWrite16(core,hp,1u);
            core->busWrite16(core,speed,1u);
            rocket_press(core,1u,130);
            unsigned samples=0, min_free=UINT32_MAX, min_largest=UINT32_MAX, min_frame=0;
            const char *min_stage="unobserved";
            bool faint=false;
            for (unsigned t=0;t<45000u;++t) {
                uint32_t free,largest;
                rocket_step(core,t%14u==0u?1u:0u,1);
                faint |= core->busRead16(core,hp)==0u;
                if (RR(sajadiSym)>initial_loads && rocket_sajadi_heap(core,addr[sajadiSym+1u],&free,&largest)) {
                    ++samples;
                    if (free<min_free) {
                        min_free=free;
                        min_frame=132u+t+1u;
                        min_stage=RP(RHH_LIVE_LAYOUT)!=786u ? "respawn" :
                                  faint ? "post_faint" : "battle_before_faint";
                    }
                    if (largest<min_largest) min_largest=largest;
                }
                if (faint && RP(RHH_LIVE_LAYOUT)!=786u && RR(ROCKET_FIELD)==0x80010001u &&
                    core->busRead16(core,hp)>1u) break;
            }
            fprintf(stderr,"RHH Sajadi blackout: layout=%u pos=%u,%u field=%08x HP=%u load=%u defeat=%u faint=%u\n",
               RP(RHH_LIVE_LAYOUT),RP(RHH_LIVE_X),RP(RHH_LIVE_Y),RR(ROCKET_FIELD),
               core->busRead16(core,hp),RR(sajadiSym),core->busRead32(core,addr[sajadiSym]+4u),faint);
            if (!faint || !samples || RR(sajadiSym)!=initial_loads+1u ||
                core->busRead32(core,addr[sajadiSym]+4u) ||
                RP(RHH_LIVE_LAYOUT)!=1u || RR(ROCKET_FIELD)!=0x80010001u || core->busRead16(core,hp)<2u)
                fail("Native blackout did not recover in Petalburg with one item and an undefeated trainer");
            core->busWrite16(core,speed,original_speed);
            printf("PASS_XGBA_SAJADI_BLACKOUT cycle=%u respawn=1 trainer_defeat=0 min_free=%u min_largest=%u heap_samples=%u min_frame_from_interaction=%u stage=%s\n",
                rematch+1u,min_free,min_largest,samples,min_frame,min_stage);
            rocket_open_fly(core);
            if (RR(ROCKET_CURSOR)!=7u) fail("Blackout recovery did not reopen Fly at Petalburg");
            for (unsigned n=0;n<3u;++n) rocket_press(core,1u<<4,20);
            if (RR(ROCKET_CURSOR)!=1u) fail("Blackout recovery did not find the expansion Fly slot");
            rocket_press(core,1u,2);
            for (unsigned n=0;n<1500u &&
                    (RP(RHH_LIVE_LAYOUT)!=786u || RR(ROCKET_FIELD)!=0x80010001u);++n)
                rocket_step(core,0,1);
            if (RP(RHH_LIVE_LAYOUT)!=786u || RR(ROCKET_FIELD)!=0x80010001u || RP(RHH_LEASE_OWNER))
                fail("Could not return to Burned Tower after native blackout");
            /* The battle path starts adjacent to the exorcist, at (14,4). */
            rocket_sajadi_walk(core,probe,786u,(const unsigned [][3]){{1u<<6,14,4}},1);
            uint32_t resumed_free,resumed_largest;
            if (!rocket_sajadi_heap(core,addr[sajadiSym+1u],&resumed_free,&resumed_largest))
                fail("Re-entry did not restore a valid heap chain");
            if (!rematch) {
                reentry_free=resumed_free;
                reentry_largest=resumed_largest;
            } else if (resumed_free!=reentry_free || resumed_largest!=reentry_largest) {
                fail("Repeated battle did not restore the same post-Fly heap checkpoint");
            }
            printf("PASS_XGBA_SAJADI_BLACKOUT_REENTRY cycle=%u same_session=1 will_o_wisp=1 heap_free=%u heap_largest=%u\n",
                   rematch+1u,resumed_free,resumed_largest);
            expected_party=core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u);
        }
        if (sajadi && !double_only) {
            rocket_imported_battle(core,probe,directory,enabled,addr[sajadiSym],addr[sajadiSym+1u],resource,0u);
            const uint32_t trained_party=core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u);
            if (!trained_party || trained_party==expected_party || RR(ROCKET_FIELD)!=0x80010001u)
                fail("Native battle did not change the party bytes or preserve the gift");
            expected_party=trained_party;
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
            fprintf(stderr,"RHH Goldenrod attempt: layout=%u xy=%u,%u field=%08x dispatch=%u fails=%u missing=%u hash=%u oam=%u\n",
                RP(RHH_LIVE_LAYOUT),RP(RHH_LIVE_X),RP(RHH_LIVE_Y),RR(ROCKET_FIELD),RR(ROCKET_DISPATCH),device->failed_reads,
                device->provider_not_found,device->provider_bad_sha256,
                rocket_sprite_in_oam(core,addr[ROCKET_SPRITE_BUFFER],addr[ROCKET_UNFADED_PALETTES],addr[ROCKET_FADED_PALETTES]));
            if (RP(RHH_LIVE_LAYOUT)!=787u || RP(RHH_LIVE_X)!=39u || RP(RHH_LIVE_Y)!=24u ||
                    RR(ROCKET_FIELD)!=0x80010001u || RR(ROCKET_DISPATCH)!=(2u+loss_count) ||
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
            if (getenv("XGBA_NATIVE_ROUTE35")) {
                if (!rocket_johto_circuit(core,probe,directory,resource,
                    sajadi?addr[sajadiSym]:0u,sajadi?addr[sajadiSym+1u]:0u,device,true)) {
                    if (RR(ROCKET_FIELD)!=0x80010001u || RR(ROCKET_SAVE_WRITES) ||
                        core->busRead32(core,addr[sajadiSym]+4u)!=1u ||
                        core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u)!=expected_party)
                        fail("Rejected mixed route changed reward, party, trainer or Flash state");
                    printf("PASS_XGBA_MIXED_PARTY_FAULT kind=%s refusals=3 backtracked=1 reward_party_unchanged=1\n",
                        getenv("XGBA_NATIVE_MIXED_PARTY_FAULT"));
                    return;
                }
                if (getenv("XGBA_NATIVE_BRYAN")) {
                    const uint32_t after_bryan=core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u);
                    if (!after_bryan || after_bryan==expected_party || RR(ROCKET_FIELD)!=0x80010001u)
                        fail("Second battle failed to update the actual party or preserve the prior gift");
                    expected_party=after_bryan;
                }
                const char *extra=getenv("XGBA_NATIVE_MIXED_STRESS_EXTRA");
                const unsigned repeat=extra?(unsigned)strtoul(extra,NULL,10):0u;
                if (repeat>15u || (repeat && !getenv("XGBA_NATIVE_MIXED_KIM")))
                    fail("Invalid native mixed-stress lap count");
                if (repeat) {
                    const uint32_t witness=addr[sajadiSym];
                    const uint32_t reads=device->successful_reads;
                    const struct RocketStressLead before_lead=rocket_stress_read_lead(core);
                    unsigned walking_gain=0;
                    for (unsigned i=0;i<repeat;++i) {
                        if (!rocket_johto_circuit(core,probe,directory,resource,witness,
                                addr[sajadiSym+1u],device,false) ||
                            device->failed_reads || RR(ROCKET_FIELD)!=0x80010001u ||
                            core->busRead32(core,witness+4u)!=1u ||
                            core->busRead32(core,witness+12u)!=1u ||
                            core->busRead32(core,witness+20u)!=1u)
                            fail("Native mixed-stress lap leaked state or lost established progress");
                        const struct RocketStressLead now=rocket_stress_read_lead(core);
                        walking_gain=rocket_stress_check_lead(&before_lead,&now);
                        expected_party=core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u);
                    }
                    if (device->successful_reads < reads + repeat*4u)
                        fail("Native mixed-stress laps did not exercise fresh external reads");
                    printf("PASS_XGBA_MIXED_ROUTE_STRESS laps=%u crossings=%u extra_reads=%u failed_reads=0 walking_friendship_gain=%u\n",
                           1u+repeat,4u*(1u+repeat),device->successful_reads-reads,walking_gain);
                }
            }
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
        if (RR(ROCKET_CONFIRM)!=(three?3u+loss_count:2u) || RR(ROCKET_DISPATCH)!=(three?2u+loss_count:1u))
            fail("Return Fly did not record a second native confirmation");
        uint32_t last_stage=RR(ROCKET_TRAVEL_STAGE), last_detail=RR(ROCKET_EFFECT_DETAIL);
        const struct GBA *gba=core->board;
        struct RocketFaultLogger faults={{rocket_fault_log,NULL},gba->cpu,core,
            addr[ROCKET_RELOAD_OBJECT],addr[ROCKET_RELOAD_POINTER],0};
        struct mLogger *prior_logger=mLogGetContext();
        mLogSetDefaultLogger(&faults.logger);
        struct RocketHeapMinimum return_heap={UINT32_MAX,UINT32_MAX,0u};
        for (unsigned f=0;f<900u && (RP(RHH_LIVE_LAYOUT)!=10u
                || !(RR(ROCKET_FIELD)&0x80000000u));++f) {
            rocket_step(core,0,1);
            if (sajadi && loss)
                rocket_heap_sample(core,addr[sajadiSym+1u],&return_heap);
            const uint32_t stage=RR(ROCKET_TRAVEL_STAGE);
            const uint32_t detail=RR(ROCKET_EFFECT_DETAIL);
            if (detail!=last_detail || stage!=last_stage || RR(ROCKET_CONFIRM)!=(three?3u+loss_count:2u) || !(f%120u))
                fprintf(stderr,"RHH Rocket return transition: t=%u old=%u stage=%u layout=%u "
                        "confirm=%u dispatch=%u effect=%08x prior_effect=%08x reads=%u failures=%u\n",f,last_stage,stage,
                        RP(RHH_LIVE_LAYOUT),RR(ROCKET_CONFIRM),RR(ROCKET_DISPATCH),
                        detail,last_detail,device->successful_reads,device->failed_reads);
            if (RR(ROCKET_CONFIRM)!=(three?3u+loss_count:2u))
                fail("Return Fly lost the running game state before landing");
            last_stage=stage;
            last_detail=detail;
        }
        mLogSetDefaultLogger(prior_logger);
        if (sajadi && loss) {
            if (!return_heap.count) fail("No initialized native heap samples during final Fly");
            printf("PASS_XGBA_SAJADI_RETURN_HEAP min_free=%u min_largest=%u heap_samples=%u\n",
                return_heap.free,return_heap.largest,return_heap.count);
        }
        rocket_step(core,0,64);
        fprintf(stderr,"RHH Rocket return: layout=%u x=%u y=%u confirmations=%u dispatches=%u field=%08x\n",
                RP(RHH_LIVE_LAYOUT),RP(RHH_LIVE_X),RP(RHH_LIVE_Y),
                RR(ROCKET_CONFIRM),RR(ROCKET_DISPATCH),RR(ROCKET_FIELD));
        if (RP(RHH_LIVE_LAYOUT)!=10u || RP(RHH_LIVE_X)!=10u || RP(RHH_LIVE_Y)!=4u
                || RR(ROCKET_CONFIRM)!=(three?3u+loss_count:2u) || RR(ROCKET_DISPATCH)!=(three?3u+loss_count:2u)
                || RR(ROCKET_ATTEMPT)!=(1u+loss_count) || RR(ROCKET_REFUSAL)
                || RR(ROCKET_CANCEL) || RR(ROCKET_FIELD)!=0x80010001u
                || RR(ROCKET_REWARD)!=1u || RR(ROCKET_DUPLICATE)!=1u
                || device->failed_reads!=compound_short_delivered ||
                device->provider_other_failures!=compound_short_delivered ||
                faults.reports || RP(RHH_PAGE_RESIDENT)
                || RP(RHH_LEASE_OWNER) || RP(RHH_GFX_PENDING))
            fail("Native Fly back did not preserve one reward, the flag and usable player controls");
        rhh_overworld_screen(core,directory,"emerald","rocket-05-returned",enabled);
        if (three) {
            const uint32_t party=core->busRead32(core,addr[ROCKET_SYMBOL_COUNT]+4u);
            if (!party || party!=expected_party)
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
