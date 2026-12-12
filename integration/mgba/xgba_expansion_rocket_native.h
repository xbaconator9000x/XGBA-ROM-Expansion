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
static const char *rocket_record_prefix="rocket-record";
static unsigned rocket_record_ticks;
static unsigned rocket_record_limit=12000u;
static const char *rocket_fly_trace_directory;
static bool rocket_fly_trace_active;
static unsigned rocket_fly_trace_index;

static void rocket_step(struct mCore *core, uint32_t keys, unsigned frames)
{
    core->setKeys(core, keys);
    while (frames--) {
        core->runFrame(core);
        if (rocket_fly_trace_active) {
            char path[1024];
            if (rocket_fly_trace_index>=2000u || snprintf(path,sizeof(path),"%s/fly-full-rate-%04u.png",
                    rocket_fly_trace_directory,rocket_fly_trace_index++) >= (int)sizeof(path))
                fail("Full-rate Fly LCD trace exceeded its bound");
            save_native_frame(core,path);
        }
        if (rocket_record_directory && rocket_record_ticks++ % 5u == 0u) {
            char path[1024];
            if (rocket_record_ticks>rocket_record_limit
                    || snprintf(path,sizeof(path),"%s/%s-%04u.png",
                                rocket_record_directory,rocket_record_prefix,(rocket_record_ticks-1u)/5u)>=(int)sizeof(path))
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
    rocket_fly_trace_active=rocket_fly_trace_directory!=NULL;
    rocket_press(core,1u,100);
    rocket_fly_trace_active=false;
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
            || (!strstr(format,"Bad BIOS Load") && !strstr(format,"Bad memory Load")
                && !strstr(format,"Jumped to invalid address") && !strstr(format,"Illegal opcode")))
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

static bool rocket_sajadi_portrait_in_oam(struct mCore *core,const uint8_t art[2080])
{
    for (unsigned i=0;i<128u;++i) {
        const uint32_t base=0x07000000u+8u*i;
        const uint16_t a=core->busRead16(core,base);
        const uint16_t b=core->busRead16(core,base+2u);
        const uint16_t c=core->busRead16(core,base+4u);
        if ((a&0xe000u) || (a&0x0300u)==0x0200u || (b&0xc000u)!=0xc000u ||
            (a&255u)>=152u || (b&511u)>=232u || (c&1023u)>960u)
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
    for (unsigned a=0; a<920u && !core->busRead32(core,witness+4u); ++a) {
        for (unsigned f=0;f<14u;++f) {
            uint32_t free_bytes,largest;
            rocket_step(core,f==0u?1u:0u,1);
            if (!portrait_seen && core->busRead32(core,witness)>prior_portrait_loads && rocket_sajadi_portrait_in_oam(core,portrait)) {
                portrait_seen=true;
                snprintf(shot,sizeof(shot),"%s-02-original-portrait",labels[trainer]);
                rhh_overworld_screen(core,directory,"emerald",shot,enabled);
            }
            if (core->busRead32(core,witness) && rocket_sajadi_heap(core,heap,&free_bytes,&largest)) {
                if (free_bytes<min_free) {
                    min_free=free_bytes;
                    min_frame=132u+14u*a+f+1u;
                    min_portrait_visible=portrait_seen;
                }
                if (largest<min_largest) min_largest=largest;
                ++heap_samples;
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
            if (core->busRead32(core,witness+4u)!=1u || core->busRead32(core,witness+8u) ||
                core->busRead32(core,witness+12u) || core->busRead32(core,witness+20u)!=1u)
                fail("Defeating Kim affected Bryan or Sajadi");
            rocket_sajadi_walk(core,probe,789u,from_kim,sizeof(from_kim)/sizeof(*from_kim));
        }
        rocket_sajadi_walk(core,probe,789u,toward,sizeof(toward)/sizeof(*toward));
        rocket_imported_battle(core,probe,directory,1,witness+8u,heap,resource,1u);
        if (core->busRead32(core,witness+4u)!=1u || core->busRead32(core,witness+12u)!=1u)
            fail("Trainer defeat flags were not independent after the second battle");
        rocket_sajadi_walk(core,probe,789u,back,sizeof(back)/sizeof(*back));
    }
    rocket_johto_cross(core,probe,1u<<7,788,7,2);
    rocket_sajadi_walk(core,probe,788u,(const unsigned [][3]){{1u<<7,7,8}},1);
    rocket_johto_cross(core,probe,1u<<7,787,33,8);
    if (first) puts("PASS_XGBA_NATIVE_ROUTE35 crossings=4 two_way=1 authenticated=1");
    return true;
}

/* Native physical-input acceptance, selected only by the pinned fixture. */
/* Cut power between real ARM instructions. Inspect the native NOR backing
 * only; never fabricate sectors, complete the save, or deinit the emulator
 * on the cut path. This runs only in the dedicated acceptance harness. */
static void rocket_campaign_cut_flash(struct mCore *core, unsigned threshold, uint32_t done, unsigned prior)
{
    struct GBASavedata *flash=&((struct GBA *)core->board)->memory.savedata;
    if (!flash->data || flash->type!=GBA_SAVEDATA_FLASH1M || !flash->vf)
        fail("Campaign power cut needs real 128 KiB Flash");
    static uint8_t baseline[0x20000];
    memcpy(baseline,flash->data,sizeof(baseline));
    for (unsigned button=0;button<8u;++button) {
        core->setKeys(core,1u);
        for (unsigned i=0;i<20000u;++i) {
            if (i==700u) core->setKeys(core,0u);
            for (unsigned j=0;j<512u;++j) core->step(core);
            if (core->busRead32(core,done)!=prior) {
                if (threshold==UINT32_MAX && core->busRead32(core,done)==prior+1u) {
                    core->setKeys(core,0);
                    return;
                }
                fail("Second native Save finished before requested power cut");
            }
            unsigned changed=0;
            for (unsigned k=0;k<sizeof(baseline);++k)
                changed+=baseline[k]!=flash->data[k];
            if (changed>=threshold) {
                if (flash->vf->sync && !flash->vf->sync(flash->vf,flash->data,sizeof(baseline)))
                    fail("Could not persist the interrupted NOR image");
                printf("PASS_XGBA_CAMPAIGN_FLASH_CUT lower_bound=%u changed_bytes=%u native_save_incomplete=1\n",threshold,changed);
                fflush(stdout);
                _Exit(0);
            }
        }
    }
    fail("Native Save never wrote enough Flash bytes to interrupt");
}

static void rocket_campaign_save(struct mCore *core,const uint32_t *addr,unsigned prior,unsigned threshold)
{
    #define WRITE(n) core->busRead32(core,addr[(n)])
    rocket_press(core,1u<<3,35);
    for (unsigned n=0;n<10u && !WRITE(ROCKET_SAVE_CURSOR);++n)
        rocket_press(core,1u<<7,12);
    if (!WRITE(ROCKET_SAVE_CURSOR) || WRITE(ROCKET_SAVE_CONFIRMS)!=prior || WRITE(ROCKET_SAVE_WRITES)!=prior)
        fail("Cannot reach the native Save option");
    rocket_press(core,1u,130);
    if (threshold) rocket_campaign_cut_flash(core,threshold,addr[ROCKET_SAVE_WRITES],prior);
    for (unsigned n=0;n<7u && WRITE(ROCKET_SAVE_WRITES)==prior;++n)
        rocket_press(core,1u,100);
    if (WRITE(ROCKET_SAVE_CONFIRMS)!=prior+1u || WRITE(ROCKET_SAVE_WRITES)!=prior+1u)
        fail("Campaign fixture failed a physical native Save");
    #undef WRITE
}

static void rocket_campaign_wild_capture(struct mCore *core,const char *directory,
    uint32_t wc,uint32_t state,const uint32_t *addr,uint32_t probe,uint32_t party_addr)
{
    #define WILD(n) core->busRead32(core,wc+4u*(n))
    #define FIELD(n) core->busRead32(core,addr[(n)])
    #define POS(n) core->busRead32(core,probe+(n))
    #define WSCREEN(n) rhh_overworld_screen(core,directory,"emerald",n,true)
    if (WILD(0)||WILD(3)||WILD(5)||WILD(6)!=1u || FIELD(ROCKET_FIELD)!=0x80010001u)
        fail("Catch setup must retain the native Rocket TM, with only the acceptance ball");
    fprintf(stderr,"Wild before walk x=%u y=%u layout=%u\n",POS(RHH_LIVE_X),POS(RHH_LIVE_Y),FIELD(ROCKET_FIELD_LAYOUT));
    for (unsigned i=0;i<80u && POS(RHH_LIVE_X)<11u;++i)
        rocket_step(core,1u<<4,1); /* use east half of the path, around the twin */
    rocket_step(core,0,16);
    for (unsigned i=0;i<400u && !WILD(0) && (FIELD(ROCKET_FIELD_LAYOUT)!=17u || POS(RHH_LIVE_Y)>16u);++i)
        rocket_step(core,1u<<6,1);
    if (FIELD(ROCKET_FIELD_LAYOUT)!=17u) {
        fprintf(stderr,"Wild after walk x=%u y=%u layout=%u field=%x\n",POS(RHH_LIVE_X),POS(RHH_LIVE_Y),FIELD(ROCKET_FIELD_LAYOUT),FIELD(ROCKET_FIELD));
        WSCREEN("campaign-wild-walk-blocked");
        fail("Native walk did not cross from Littleroot onto Route 101");
    }
    for (unsigned i=0;i<30u && !WILD(0);++i)
        for (unsigned j=0;j<100u && !WILD(0);++j)
            rocket_step(core,1u<<((i&1u)?4u:5u),1);
    if (WILD(0)!=1u || !WILD(1) || WILD(3))
        fail("No naturally generated Route 101 wild battle from walking in grass");
    rocket_step(core,0,540);
    WSCREEN("campaign-real-wild-encounter");
    unsigned controller=0, choose=0;
    const char *action=getenv("XGBA_NATIVE_CAMPAIGN_WILD_ACTION");
    if (!action || sscanf(action,"%x,%x",&controller,&choose)!=2 ||
        controller<0x03000000u || controller>0x03007ffcu ||
        choose<0x08000001u || choose>0x09ffffffu || !(choose&1u))
        fail("Missing safe ELF witnesses for the native action menu");
    bool choosing=false;
    for (unsigned i=0;i<12u && !choosing;++i) {
        for (unsigned n=0;n<4u;++n)
            choosing|=core->busRead32(core,controller+4u*n)==choose;
        if (!choosing) rocket_press(core,1u,100);
    }
    if (!choosing) {
        WSCREEN("campaign-real-wild-action-blocked");
        fail("Wild battle did not reach its native action menu");
    }
    rocket_press(core,1u<<4,20); /* Fight -> Bag */
    rocket_press(core,1u,100);
    WSCREEN("campaign-real-wild-initial-bag");
    rocket_press(core,1u<<4,80); /* Items -> Poké Balls */
    WSCREEN("campaign-real-wild-ball-pocket");
    rocket_press(core,1u,100);
    rocket_press(core,1u,220);
    WSCREEN("campaign-real-wild-ball-result");
    for (unsigned i=0;i<22u && (!WILD(3)||!(FIELD(ROCKET_FIELD)&0x80000000u));++i)
        rocket_press(core,1u<<1,95); /* advance result; decline the nickname */
    if (!WILD(3) && !(FIELD(ROCKET_FIELD)&0x80000000u)) {
        /* RHH expanded saves optionally ask whether to replace one of
         * six existing party members. Explicitly pick No and keep the PC path. */
        WSCREEN("campaign-real-wild-keep-party");
        rocket_press(core,1u<<7,18);
        rocket_press(core,1u,150);
        /* If the stock chooser opened before menu debounce, Cancel
         * takes the same no-replacement branch. Never select a slot. */
        for (unsigned i=0;i<5u && !WILD(3);++i)
            rocket_press(core,1u<<1,120);
        WSCREEN("campaign-real-wild-box-result");
        for (unsigned i=0;i<12u && (!WILD(3)||!(FIELD(ROCKET_FIELD)&0x80000000u));++i)
            rocket_press(core,1u,90);
    }
    if (WILD(3)!=WILD(1)||WILD(4)!=WILD(2)||!WILD(5)||WILD(6) ||
        FIELD(ROCKET_FIELD)!=0x80010001u) {
        fprintf(stderr,"Wild finish enemy=%u/%08x boxed=%u/%08x caught=%u ball=%u field=%08x\n",
                WILD(1),WILD(2),WILD(3),WILD(4),WILD(5),WILD(6),FIELD(ROCKET_FIELD));
        WSCREEN("campaign-real-wild-capture-blocked");
        fail("Native Ball did not box the exact encountered Pokémon with caught bit intact");
    }
    WSCREEN("campaign-real-wild-field-after-catch");
    const uint32_t party_after=core->busRead32(core,party_addr);
    /* Return on foot through the same native map connection, then Fly
     * out of its local route context to prove campaign persistence. */
    for (unsigned i=0;i<250u && POS(RHH_LIVE_X)<11u;++i)
        rocket_step(core,1u<<4,1);
    for (unsigned i=0;i<250u && FIELD(ROCKET_FIELD_LAYOUT)!=10u;++i)
        rocket_step(core,1u<<7,1);
    rocket_step(core,0,75);
    if (FIELD(ROCKET_FIELD_LAYOUT)!=10u || FIELD(ROCKET_FIELD)!=0x80010001u)
        fail("Did not return on foot from Route 101 with the Rocket TM");
    rocket_open_fly(core);
    rocket_press(core,1u<<9,20);
    if (core->busRead32(core,state)!=0u)
        fail("Wild catch carry check did not page to Rocket");
    rocket_press(core,1u,2);
    for (unsigned i=0;i<1500u && (FIELD(ROCKET_FIELD_LAYOUT)!=786u || !(FIELD(ROCKET_FIELD)&0x80000000u));++i)
        rocket_step(core,0,1);
    if (FIELD(ROCKET_FIELD_LAYOUT)!=786u || FIELD(ROCKET_FIELD)!=0x80010001u ||
        WILD(3)!=WILD(1)||WILD(4)!=WILD(2)||!WILD(5)||WILD(6))
        fail("Rocket Fly landing lost the native caught Pokémon or carried item");
    WSCREEN("campaign-real-wild-rocket-carry");
    rocket_open_fly(core);
    rocket_press(core,1u<<8,20);
    if (core->busRead32(core,state)!=1u)
        fail("Wild catch carry check did not page back to Hoenn");
    rocket_press(core,1u,2);
    for (unsigned i=0;i<1500u && (FIELD(ROCKET_FIELD_LAYOUT)!=10u || !(FIELD(ROCKET_FIELD)&0x80000000u));++i)
        rocket_step(core,0,1);
    if (FIELD(ROCKET_FIELD_LAYOUT)!=10u || FIELD(ROCKET_FIELD)!=0x80010001u ||
        WILD(3)!=WILD(1)||WILD(4)!=WILD(2)||!WILD(5)||WILD(6))
        fail("Second Hoenn Fly landing lost the native caught Pokémon or carried item");
    if (!party_after || party_after!=core->busRead32(core,party_addr))
        fail("Fly changed the travelling party after the wild battle");
    printf("PASS_XGBA_CAMPAIGN_WILD species=%u pid=%08x dex_caught=1 rocket_tm=1\n",WILD(3),WILD(4));
    #undef WILD
    #undef FIELD
    #undef POS
    #undef WSCREEN
}

static void rocket_campaign_fly(struct mCore *core, const char *directory, bool enabled,
    bool cold, bool write_flash, uint32_t probe, const uint32_t *addr,
    uint32_t party_addr, const struct XgbaGbaDevice *device, const char *witness)
{
    char *end = NULL;
    unsigned long parsed = strtoul(witness, &end, 16);
    if (!end || end == witness || *end || parsed < 0x02000000ul
        || parsed > 0x0203ffecUL || (parsed & 3u))
        fail("Invalid campaign witness address");
    const uint32_t w = (uint32_t)parsed;
    const char *starter_arg=getenv("XGBA_NATIVE_CAMPAIGN_STARTER");
    const bool firered=getenv("XGBA_NATIVE_CAMPAIGN_FIRERED_STARTER")!=NULL;
    const bool johto=getenv("XGBA_NATIVE_CAMPAIGN_JOHTO_STARTER")!=NULL;
    const bool map_art=getenv("XGBA_NATIVE_CAMPAIGN_MAP_ART")!=NULL;
    const char *wild_arg=getenv("XGBA_NATIVE_CAMPAIGN_WILD_CATCH");
    uint32_t wild=0;
    if (wild_arg) {
        const unsigned long wa=strtoul(wild_arg,&end,16);
        if (end==wild_arg||*end||wa<0x02000000u||wa>0x0203ffe0u||(wa&3u))
            fail("Invalid wild capture witness address");
        wild=(uint32_t)wa;
    }
    uint32_t starter=0;
    if (starter_arg) {
        const unsigned long st=strtoul(starter_arg,&end,16);
        if (end==starter_arg || *end || st<0x02000000ul || st>0x0203ffccUL || (st&3u) || st==w)
            fail("Invalid campaign starter witness address");
        starter=(uint32_t)st;
    }
    #define SC(n) core->busRead32(core,starter+4u*(n))
    #define WC(n) core->busRead32(core,w+4u*(n))
    #define RC(n) core->busRead32(core,addr[(n)])
    #define PC(n) core->busRead32(core,probe+(n))
    #define SCREEN(name) rhh_overworld_screen(core,directory,"emerald",name,enabled)
    const bool rocket_first=getenv("XGBA_NATIVE_CAMPAIGN_ROCKET_FIRST")!=NULL;
    const bool flash_baseline=getenv("XGBA_CAMPAIGN_FLASH_BASELINE")!=NULL;
    const char *flash_cut=getenv("XGBA_CAMPAIGN_FLASH_CUT");
    const char *flash_recover=getenv("XGBA_CAMPAIGN_FLASH_RECOVER");
    const char *hop=getenv("XGBA_NATIVE_WHOLE_ROCKET_HOP");
    if (hop) {
        const unsigned long m=strtoul(hop,&end,16);
        if (end==hop||*end||m<0x02000000u||m>0x0203ffecu||(m&3u)||cold||!write_flash||!map_art)
            fail("Invalid native whole-Rocket handoff witness");
        const bool target=getenv("XGBA_NATIVE_WHOLE_ROCKET_READY")!=NULL;
        #define WH(n) core->busRead32(core,(uint32_t)m+4u*(n))
        rocket_step(core,0,110);
        if (RC(ROCKET_FIELD_LAYOUT)!=10u||RC(ROCKET_FIELD)!=0x80000000u||WH(1))
            fail("Whole-cartridge hop must begin under native source field input");
        rocket_record_directory=directory;
        rocket_record_ticks=0;
        rocket_record_limit=6200u;
        rocket_press(core,1u<<4,20);
        rocket_press(core,1u,420);
        SCREEN("whole-hop-native-potion-pickup");
        for (unsigned i=0;i<8u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
            rocket_press(core,1u,135);
        if (RC(ROCKET_FIELD_LAYOUT)!=10u||RC(ROCKET_FIELD)!=0x80000000u)
            fail("Native item pickup did not return to source control");
        rocket_press(core,1u<<3,40);
        rocket_press(core,1u<<7,20);
        rocket_press(core,1u,150);
        SCREEN("whole-hop-source-native-bag");
        rocket_press(core,1u<<1,140);
        if (!(RC(ROCKET_FIELD)&0x80000000u))
            rocket_press(core,1u<<1,95);
        rocket_campaign_save(core,addr,0u,0u);
        rocket_step(core,0,340);
        rocket_press(core,1u,80); /* Acknowledge native “saved the game.” */
        if (!(RC(ROCKET_FIELD)&0x80000000u))
            fail("Native Save acknowledgement did not restore source control");
        if (target) core->busWrite32(core,(uint32_t)m,0x58474231u);
        const char *cp=getenv("XGBA_NATIVE_WHOLE_ROCKET_START_CURSOR");
        if (!cp) fail("Missing source Start menu cursor witness");
        const unsigned long cursor=strtoul(cp,&end,16);
        if (end==cp||*end||cursor<0x02000000u||cursor>=0x02040000u)
            fail("Invalid source Start menu cursor witness");
        rocket_press(core,1u<<3,40);
        for (unsigned i=0;i<10u && core->busRead8(core,cursor);++i)
            rocket_press(core,1u<<6,15);
        if (core->busRead8(core,cursor)) fail("Could not position the physical Start menu cursor");
        rocket_press(core,1u,90);
        rocket_press(core,1u,20);
        rocket_press(core,1u<<7,12);
        rocket_press(core,1u,100);
        rocket_press(core,1u<<9,32);
        if (WC(0)!=0u||WC(4)!=1u||WH(1)||WH(2)||WH(3)||WH(4))
            fail("Cross-core selection did not start in documented zero-request state");
        SCREEN("whole-hop-rocket-selection");
        rocket_press(core,1u,90);
        if (target) {
            if (WH(1)!=1u||WH(2)!=2u||WH(3)!=28u||WH(4)||RC(ROCKET_FIELD_LAYOUT)!=10u||RC(ROCKET_DISPATCH))
                fail("A did not produce a single supported external request without a local warp");
            SCREEN("whole-hop-native-a-request");
        } else {
            if (WH(1)||WH(2)||WH(3)||WH(4)!=1u||RC(ROCKET_FIELD_LAYOUT)!=10u||RC(ROCKET_DISPATCH))
                fail("Unavailable target lost source state or published a transport request");
            SCREEN("whole-hop-native-target-refused");
            for (unsigned i=0;i<4u;++i)
                rocket_press(core,1u<<1,160);
            if (RC(ROCKET_FIELD_LAYOUT)!=10u||RC(ROCKET_FIELD)!=0x80000000u||RC(ROCKET_DISPATCH))
                fail("Unavailable target could not cancel safely to the original source field");
            SCREEN("whole-hop-refusal-native-source-control");
        }
        rocket_record_directory=NULL;
        printf("PASS_XGBA_WHOLE_ROCKET_SOURCE target_ready=%u request=%u item=%u no_local_warp=1 lcd_samples=%u\n",
               target,WH(1),WH(3),(rocket_record_ticks+4u)/5u);
        #undef WH
        return;
    }
    const char *opening=getenv("XGBA_NATIVE_CAMPAIGN_WAREHOUSE");
    if (opening) {
        const unsigned long q=strtoul(opening,&end,16);
        if (end==opening||*end||q<0x02000000ul||q>0x0203fff8ul||(q&3u)||!enabled||cold)
            fail("Invalid Warehouse opening witness");
        rocket_step(core,0,140);
        fprintf(stderr,"Warehouse arrival layout=%u field=%08x x=%u y=%u auth=%u guard=%u confirm=%u dispatch=%u failed=%u\n",
          RC(ROCKET_FIELD_LAYOUT),RC(ROCKET_FIELD),PC(RHH_LIVE_X),PC(RHH_LIVE_Y),
          core->busRead32(core,q),core->busRead32(core,q+4u),RC(ROCKET_CONFIRM),RC(ROCKET_DISPATCH),device->failed_reads);
        fprintf(stderr,"Warehouse provider not_found=%u digest=%u range=%u id=%u dma=%u other=%u\n",
            device->provider_not_found,device->provider_bad_sha256,device->rejected_ranges,
            device->rejected_ids,device->rejected_dma_aliases,device->provider_other_failures);
        SCREEN("campaign-warehouse-first-control");
        if (RC(ROCKET_FIELD_LAYOUT)!=790u || RC(ROCKET_FIELD)!=0x80000000u ||
                PC(RHH_LIVE_X)!=2u || PC(RHH_LIVE_Y)!=6u ||
                RC(ROCKET_CONFIRM)||RC(ROCKET_DISPATCH)||core->busRead32(core,q)!=1u ||
                core->busRead32(core,q+4u)||device->failed_reads)
            fail("Did not take genuine direct New Game control in the staged Warehouse");
        const char *actor_addr=getenv("XGBA_NATIVE_CAMPAIGN_WAREHOUSE_ACTORS");
        unsigned roster=0;
        if (actor_addr) {
            const unsigned long ob=strtoul(actor_addr,&end,16);
            if (end==actor_addr||*end||ob<0x02000000u||ob>0x0203fdc0u||ob&3u)
                fail("Invalid pinned native object-event witness");
            unsigned counts[5]={0};
            for (unsigned i=0;i<16u;++i) {
                const uint32_t p=(uint32_t)ob+36u*i;
                if (!(core->busRead8(core,p)&1u)) continue;
                const unsigned id=core->busRead16(core,p+4u);
                if (id>=0x0f11u&&id<=0x0f14u) ++counts[id-0x0f10u];
                if (core->busRead8(core,p+8u)==255u) ++counts[0];
            }
            if (counts[0]!=1u||counts[1]!=1u||counts[2]!=11u||counts[3]!=2u||counts[4]!=1u)
                fail("Warehouse didn't spawn the original viewport recruit roster");
            roster=15;
        }
        rocket_record_directory=directory;
        rocket_record_ticks=0;
        rocket_record_limit=1800u;
        rocket_step(core,0,35);
        for (unsigned i=0;i<120u && !core->busRead32(core,q+4u);++i)
            rocket_step(core,1u<<6,1);
        rocket_step(core,0,320);
        if (core->busRead32(core,q+4u)!=1u || RC(ROCKET_FIELD_LAYOUT)!=790u ||
                PC(RHH_LIVE_X)!=2u || PC(RHH_LIVE_Y)!=6u || (RC(ROCKET_FIELD)&0x80000000u))
            fail("Warehouse north move did not step back and open original dialogue");
        SCREEN("campaign-warehouse-north-guard");
        for (unsigned i=0;i<5u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
            rocket_press(core,1u,140);
        if (RC(ROCKET_FIELD)!=0x80000000u || RC(ROCKET_FIELD_LAYOUT)!=790u || device->failed_reads)
            fail("Warehouse north dialogue did not restore native field control");
        rocket_step(core,0,35);
        rocket_record_directory=NULL;
        printf("PASS_XGBA_CAMPAIGN_WAREHOUSE start=2,6 guard=2,5 step_back=2,6 original_dialogue=1 visible_roster=%u\n",roster);
        return;
    }
    const char *new_donor=getenv("XGBA_NATIVE_NEW_DONOR");
    if (new_donor && !strcmp(new_donor,"all-six")) {
        const unsigned mask=0x31bu; /* Independent first arrivals; no Oldale. */
        if (!enabled || !write_flash || !map_art || !starter || !firered || !johto || rocket_first)
            fail("Six-page native replay requires all gated maps and the clean Hoenn start");
        if (cold) {
            rocket_step(core,0,300);
            for (unsigned i=0;i<8u && !RC(ROCKET_CONTINUE_MENU);++i)
                rocket_press(core,1u<<3,110);
            if (!RC(ROCKET_CONTINUE_MENU) || RC(ROCKET_CONTINUE_SELECTED))
                fail("Six-page Flash did not present the native Continue choice");
            SCREEN("campaign-six-continue-choice");
            for (unsigned i=0;i<5u && !RC(ROCKET_CONTINUE_SELECTED);++i)
                rocket_press(core,1u,90);
            for (unsigned i=0;i<720u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
                rocket_step(core,0,1);
            if (!RC(ROCKET_CONTINUE_SELECTED)||RC(ROCKET_FIELD_LAYOUT)!=10u||WC(2)!=mask||
                RC(ROCKET_FIELD)!=0x80010001u||device->failed_reads||SC(1)!=6u)
                fail("Six-page Continue lost visits, Rocket gift, full party or field control");
            SCREEN("campaign-six-cold-control");
            printf("PASS_XGBA_CAMPAIGN_NEW_DONOR_COLD six_pages=1 visit=%x party=%08x reward=1\n",
                   mask,core->busRead32(core,party_addr));
            return;
        }
        rocket_step(core,0,95);
        const uint32_t team=core->busRead32(core,party_addr);
        if (RC(ROCKET_FIELD_LAYOUT)!=10u||WC(2)!=2u||SC(1)!=6u||!team)
            fail("Six-page run did not start with only Hoenn visited and a full native party");
        SCREEN("campaign-six-hoenn-start");
        rocket_record_directory=directory;
        rocket_record_ticks=0;
        rocket_record_limit=8000u;
        if (getenv("XGBA_NATIVE_FLY_FRAME_TRACE"))
            rocket_fly_trace_directory=directory;
        const unsigned page[]={0,2,3,4,5}, layout[]={786,789,788,792,793};
        const unsigned visit[]={3,11,27,283,795};
        const unsigned tx[]={14,10,11,40,1}, ty[]={5,11,13,22,2};
        const char *menu[]={"campaign-six-rocket-menu","campaign-six-johto-menu","campaign-six-kanto-menu",
                            "campaign-six-monomyth-menu","campaign-six-unbound-menu"};
        const char *arrival[]={"campaign-six-rocket","campaign-six-johto","campaign-six-kanto",
                               "campaign-six-monomyth","campaign-six-unbound"};
        for (unsigned i=0;i<5u;++i) {
            const uint32_t ready=RC(ROCKET_READY);
            rocket_open_fly(core);
            if (RC(ROCKET_READY)<=ready)
                fail("Native six-page run could not reopen Fly after landing");
            for (unsigned j=0;j<6u && WC(0)!=page[i];++j) {
                rocket_fly_trace_active=rocket_fly_trace_directory!=NULL;
                rocket_press(core,1u<<(i?8:9),24);
                rocket_fly_trace_active=false;
            }
            if (WC(0)!=page[i] || WC(1) || WC(4)!=page[i]+1u || WC(2)!=(i?visit[i-1]:2u))
                fail("Native six-page selector resolved the wrong art, destination slot or visit mask");
            SCREEN(menu[i]);
            rocket_press(core,1u,2);
            for (unsigned j=0;j<1500u && (RC(ROCKET_FIELD_LAYOUT)!=layout[i]||
                   !(RC(ROCKET_FIELD)&0x80000000u));++j)
                rocket_step(core,0,1);
            if (RC(ROCKET_FIELD_LAYOUT)!=layout[i]||WC(2)!=visit[i]||
                PC(RHH_LIVE_X)!=tx[i]||PC(RHH_LIVE_Y)!=ty[i]||
                core->busRead32(core,party_addr)!=team||SC(1)!=6u||
                RC(ROCKET_FIELD)!=(i?0x80010001u:0x80000000u)||device->failed_reads)
                fail("Six-page route lost the destination, shared data or exact visit subset");
            rocket_step(core,0,45);
            SCREEN(arrival[i]);
            if (i==0u) {
                for (unsigned j=0;j<180u && PC(RHH_LIVE_Y)>4u;++j)
                    rocket_step(core,1u<<6,1);
                rocket_step(core,0,32);
                if (PC(RHH_LIVE_X)!=14u||PC(RHH_LIVE_Y)!=4u)
                    fail("Could not physically walk to the Rocket exorcist");
                for (unsigned j=0;j<28u && !RC(ROCKET_REWARD);++j)
                    rocket_press(core,1u,140);
                for (unsigned j=0;j<24u && !(RC(ROCKET_FIELD)&0x80000000u);++j)
                    rocket_press(core,1u,145);
                if (RC(ROCKET_REWARD)!=1u||RC(ROCKET_FIELD)!=0x80010001u)
                    fail("Six-page route did not claim the true Rocket TM reward");
                SCREEN("campaign-six-rocket-gift");
            }
        }
        for (unsigned j=0;j<240u && PC(RHH_LIVE_Y)<4u;++j) rocket_step(core,1u<<7,1);
        rocket_step(core,0,36);
        if (PC(RHH_LIVE_X)!=1u||PC(RHH_LIVE_Y)!=4u) fail("Could not walk to the labelled test sign");
        rocket_press(core,1u<<4,18);
        rocket_press(core,1u,450);
        SCREEN("campaign-six-return-prompt");
        rocket_press(core,1u,2);
        for (unsigned j=0;j<1500u && (RC(ROCKET_FIELD_LAYOUT)!=10u||!(RC(ROCKET_FIELD)&0x80000000u));++j)
            rocket_step(core,0,1);
        if (RC(ROCKET_FIELD_LAYOUT)!=10u||WC(2)!=mask||device->failed_reads||
            RC(ROCKET_FIELD)!=0x80010001u||core->busRead32(core,party_addr)!=team||SC(1)!=6u)
            fail("The six-page return to Hoenn did not preserve party, TM and independent visit bits");
        SCREEN("campaign-six-returned");
        rocket_campaign_save(core,addr,0u,0u);
        rocket_step(core,0,215);
        SCREEN("campaign-six-saved");
        rocket_record_directory=NULL;
        printf("PASS_XGBA_CAMPAIGN_NEW_DONOR_LIVE six_pages=1 visit=%x party=%08x reward=1 lcd_samples=%u\n",
               mask,team,(rocket_record_ticks+4u)/5u);
        return;
    }
    if (new_donor) {
        unsigned page=0,layout=0,x=0,y=0,bit=0;
        if (sscanf(new_donor,"%u,%u,%u,%u,%u",&page,&layout,&x,&y,&bit)!=5
                || page<4u || page>5u || layout<790u || layout>794u || bit<8u || bit>9u
                || !enabled || !write_flash)
            fail("Invalid verified donor acceptance configuration");
        unsigned mask=2u|(1u<<bit);
        if (cold) {
            rocket_step(core,0,300);
            for (unsigned i=0;i<8u && !RC(ROCKET_CONTINUE_MENU);++i)
                rocket_press(core,1u<<3,110);
            if (!RC(ROCKET_CONTINUE_MENU) || RC(ROCKET_CONTINUE_SELECTED))
                fail("Donor Flash did not reach unchanged native Continue");
            const char *cold_asset=getenv("XGBA_TEST_COLD_LOAD_PHASE");
            if (cold_asset && strcmp(cold_asset,"missing") && strcmp(cold_asset,"normal")) {
                fault_dependency=cold_asset;
                fault_occurrence=!strcmp(cold_asset,"new.monooutside.grid.00")?2u:1u;
            }
            rocket_record_directory=cold_asset?directory:NULL;
            rocket_record_ticks=0;
            for (unsigned i=0;i<5u && !RC(ROCKET_CONTINUE_SELECTED);++i)
                rocket_press(core,1u,90);
            for (unsigned i=0;i<720u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
                rocket_step(core,0,1);
            if (cold_asset) {
                rocket_step(core,0,90);
                SCREEN("campaign-cold-asset-reaction");
                if (getenv("XGBA_TEST_COLD_RECOVERY_EXPECTED")) {
                    if (RC(ROCKET_FIELD_LAYOUT)!=10u || (RC(ROCKET_FIELD)&0x80000000u) ||
                        !(RC(ROCKET_FIELD)&1u) || WC(2)!=0x103u || !device->failed_reads)
                        fail("Cold failure did not display a locked recovery notice preserving the native gift");
                    SCREEN("campaign-cold-recovery-notice");
                    unsigned advance=0;
                    for (;advance<30u && !(RC(ROCKET_FIELD)&0x80000000u);++advance) {
                        rocket_press(core,1u,50);
                        if (advance==6u) SCREEN("campaign-cold-recovery-saving-off");
                        if (advance==12u) SCREEN("campaign-cold-recovery-retry-directions");
                    }
                    if (!advance || RC(ROCKET_FIELD)!=0x80010001u || RC(ROCKET_FIELD_LAYOUT)!=10u ||
                        WC(2)!=0x103u || PC(RHH_LIVE_X)!=11u || PC(RHH_LIVE_Y)!=8u)
                        fail("Cold failure did not restore a usable stock field with the exact pre-existing visits and gift");
                    SCREEN("campaign-cold-recovery-field");
                    rocket_press(core,1u<<3,35);
                    SCREEN("campaign-cold-recovery-readonly-menu");
                    for (unsigned i=0;i<10u;++i) {
                        rocket_press(core,1u<<7,12);
                        if (RC(ROCKET_SAVE_CURSOR)) fail("Save cursor was reachable during recovery");
                    }
                    if (RC(ROCKET_SAVE_CURSOR)||RC(ROCKET_SAVE_CONFIRMS)||RC(ROCKET_SAVE_WRITES))
                        fail("Save was reachable in the native recovery start menu");
                    rocket_press(core,1u<<1,75);
                    if (RC(ROCKET_FIELD)!=0x80010001u || RC(ROCKET_FIELD_LAYOUT)!=10u ||
                        core->busRead32(core,probe+RHH_LEASE_OWNER) ||
                        core->busRead32(core,probe+RHH_PAGE_RESIDENT) ||
                        core->busRead32(core,probe+RHH_GFX_PENDING))
                        fail("Closing the read-only menu did not return to clean recovery control");
                    printf("PASS_COLD_RECOVERY_READONLY resource=%s native_notice=1 menu_cursor_sweep=10 saves=0\n",cold_asset);
                }
                uint32_t hash=2166136261u;
                for (unsigned i=0;i<32768u;++i) hash=(hash^core->busRead8(core,0x06000000u+i))*16777619u;
                printf("OBS_COLD_LOAD resource=%s consumed=%u attempts=%u failures=%u field=%08x layout=%u xy=%u,%u visit=%x party=%08x vram=%08x owner=%u resident=%u dma=%u saves=%u\n",
                       cold_asset,fault_consumed,fault_seen,device->failed_reads,RC(ROCKET_FIELD),RC(ROCKET_FIELD_LAYOUT),
                       PC(RHH_LIVE_X),PC(RHH_LIVE_Y),WC(2),core->busRead32(core,party_addr),hash,
                       core->busRead32(core,probe+RHH_LEASE_OWNER),core->busRead32(core,probe+RHH_PAGE_RESIDENT),
                       core->busRead32(core,probe+RHH_GFX_PENDING),RC(ROCKET_SAVE_WRITES));
                rocket_record_directory=NULL;
                return;
            }
            if (getenv("XGBA_TEST_SAVE_REFUSAL")) {
                if (!RC(ROCKET_CONTINUE_SELECTED) || RC(ROCKET_FIELD_LAYOUT)!=10u || (WC(2)!=2u&&WC(2)!=3u) ||
                    !(RC(ROCKET_FIELD)&0x80000000u) || device->failed_reads)
                    fail("Cold Continue published the aborted visit or didn't retain source field");
                SCREEN("campaign-fault-cold-source");
                printf("PASS_XGBA_LOCAL_SHORT_COLD layout=%u visit=%x party=%08x reward=%u\n",
                       RC(ROCKET_FIELD_LAYOUT),WC(2),core->busRead32(core,party_addr),RC(ROCKET_FIELD)&1u);
                return;
            }
            if (!RC(ROCKET_CONTINUE_SELECTED)||RC(ROCKET_FIELD_LAYOUT)!=layout||
                WC(2)!=mask||PC(RHH_LIVE_X)!=x||PC(RHH_LIVE_Y)!=y+2||
                RC(ROCKET_FIELD)!=0x80000000u||device->failed_reads)
                fail("Cold Continue did not restore the exact donor map, coordinate, and visit bit");
            SCREEN("campaign-new-donor-cold");
            const uint32_t savedParty=core->busRead32(core,party_addr);
            if (bit==8u) {
                rocket_record_directory=directory;
                rocket_record_prefix="rocket-cold-record";
                rocket_record_ticks=0;
                rocket_record_limit=3800u;
                rocket_step(core,0,40);
                rocket_open_fly(core);
                for (unsigned i=0;i<6u && WC(0)!=1u;++i) rocket_press(core,1u<<9,24);
                if (WC(0)!=1u || WC(4)!=2u) fail("Monomyth could not page back to Emerald");
                rocket_press(core,1u,2);
                for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=10u || !(RC(ROCKET_FIELD)&0x80000000u));++i)
                    rocket_step(core,0,1);
                if (RC(ROCKET_FIELD_LAYOUT)!=10u || WC(2)!=mask || device->failed_reads ||
                    core->busRead32(core,party_addr)!=savedParty)
                    fail("Monomyth return changed the current party or a visit bit");
                rocket_step(core,0,70);
                SCREEN("campaign-new-donor-return-to-hoenn");
                rocket_record_directory=NULL;
            }
            if (bit==9u) {
                rocket_record_directory=directory;
                rocket_record_prefix="rocket-cold-record";
                rocket_record_ticks=0;
                rocket_record_limit=3800u;
                rocket_step(core,0,40);
                rocket_press(core,1u<<4,18);
                rocket_press(core,1u,450);
                SCREEN("campaign-unbound-test-return-prompt");
                // First decline, then reopen and choose Yes with native inputs.
                rocket_press(core,1u<<7,10);
                SCREEN("campaign-unbound-test-return-no-selected");
                rocket_press(core,1u,50);
                if (RC(ROCKET_FIELD_LAYOUT)!=layout || PC(RHH_LIVE_X)!=x ||
                    PC(RHH_LIVE_Y)!=y+2 || WC(2)!=mask)
                    fail("Declining the labelled test return should leave Shadow Base untouched");
                SCREEN("campaign-unbound-test-return-declined");
                rocket_press(core,1u,450);
                rocket_press(core,1u,2);
                for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=10u || !(RC(ROCKET_FIELD)&0x80000000u));++i)
                    rocket_step(core,0,1);
                if (RC(ROCKET_FIELD_LAYOUT)!=10u || WC(2)!=mask || device->failed_reads ||
                    core->busRead32(core,party_addr)!=savedParty)
                    fail("Labelled Unbound test return did not safely reach Littleroot with shared state intact");
                rocket_step(core,0,70);
                SCREEN("campaign-unbound-test-returned");
                rocket_record_directory=NULL;
            }
            printf("PASS_XGBA_CAMPAIGN_NEW_DONOR_COLD layout=%u visit=%x party=%08x fly_back=%u test_return=%u\n",
                   layout,mask,savedParty,bit==8u,bit==9u);
            return;
        }
        rocket_step(core,0,95);
        if (RC(ROCKET_FIELD_LAYOUT)!=10u || WC(2)!=2u || RC(ROCKET_FIELD)!=0x80000000u)
            fail("New campaign native replay must begin with only Hoenn visited");
        const uint32_t oldParty=core->busRead32(core,party_addr);
        if (getenv("XGBA_TEST_LOCAL_WITH_GIFT")) {
            rocket_open_fly(core);
            for (unsigned i=0;i<6u && WC(0)!=0u;++i) rocket_press(core,1u<<9,24);
            if (WC(0)||WC(4)!=1u) fail("Reward witness could not select real Rocket travel");
            rocket_press(core,1u,2);
            for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=786u || !(RC(ROCKET_FIELD)&0x80000000u));++i)
                rocket_step(core,0,1);
            if (RC(ROCKET_FIELD_LAYOUT)!=786u || PC(RHH_LIVE_X)!=14u || PC(RHH_LIVE_Y)!=5u || WC(2)!=3u)
                fail("Reward witness could not land in authentic Burned Tower");
            for (unsigned j=0;j<180u && PC(RHH_LIVE_Y)>4u;++j) rocket_step(core,1u<<6,1);
            rocket_step(core,0,32);
            for (unsigned j=0;j<28u && !RC(ROCKET_REWARD);++j) rocket_press(core,1u,140);
            for (unsigned j=0;j<24u && !(RC(ROCKET_FIELD)&0x80000000u);++j) rocket_press(core,1u,145);
            if (RC(ROCKET_REWARD)!=1u || RC(ROCKET_FIELD)!=0x80010001u) fail("Not a genuinely claimed native gift");
            SCREEN("campaign-fault-genuine-rocket-gift");
            if (!getenv("XGBA_TEST_EXTERNAL_SOURCE")) {
            rocket_open_fly(core);
            for (unsigned i=0;i<6u && WC(0)!=1u;++i) rocket_press(core,1u<<8,24);
            if (WC(0)!=1u || WC(4)!=2u) fail("Reward witness could not reselect Hoenn");
            rocket_press(core,1u,2);
            for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=10u || !(RC(ROCKET_FIELD)&0x80000000u));++i)
                rocket_step(core,0,1);
            if (RC(ROCKET_FIELD_LAYOUT)!=10u || WC(2)!=3u || RC(ROCKET_FIELD)!=0x80010001u || core->busRead32(core,party_addr)!=oldParty)
                fail("Genuine Rocket gift did not survive return to the fault origin");
            }
        }
        const char *external_source=getenv("XGBA_TEST_EXTERNAL_SOURCE");
        const uint32_t source_layout=RC(ROCKET_FIELD_LAYOUT),source_x=PC(RHH_LIVE_X),source_y=PC(RHH_LIVE_Y);
        uint32_t source_vram=2166136261u;
        if (external_source) {
            if (source_layout!=786u || RC(ROCKET_FIELD)!=0x80010001u)
                fail("External-source test did not begin at the actual Rocket field");
            for (unsigned i=0;i<32768u;++i) source_vram=(source_vram^core->busRead8(core,0x06000000u+i))*16777619u;
            SCREEN("campaign-fault-rocket-before");
        }
        const uint32_t preTravelVisit=WC(2);
        const uint32_t expectedArrivalVisit=preTravelVisit|(1u<<bit);
        const uint32_t rewardField=getenv("XGBA_TEST_LOCAL_WITH_GIFT")?0x80010001u:0x80000000u;
        rocket_record_directory=directory;
        rocket_record_ticks=0;
        rocket_record_limit=4200u;
        rocket_open_fly(core);
        for (unsigned i=0;i<6u && WC(0)!=page;++i) rocket_press(core,1u<<8,24);
        if (WC(0)!=page||WC(4)!=page+1u||WC(2)!=preTravelVisit)
            fail("L/R did not open the authenticated landing preview or touched visit flags too early");
        const char *local_fault = getenv("XGBA_TEST_LOCAL_SHORT_READ");
        if (local_fault) {
            const uint32_t failed = device->failed_reads;
            const uint32_t old_dispatch = RC(ROCKET_DISPATCH);
            const uint32_t old_refusals = WC(3);
            const uint32_t visit_before = WC(2);
            fault_occurrence=(unsigned)strtoul(local_fault,NULL,10);
            fault_dependency=getenv("XGBA_TEST_LATE_ART_ID");
            if (!fault_dependency) fault_dependency="new.monooutside.layers.00";
            if (external_source && !strcmp(external_source,"dual"))
                fault_rollback_dependency=getenv("XGBA_TEST_LATE_ART_ID")?"rhh.p.0312.00":"tre.burned.layers.00";

            unsigned leaked_visit=0, leaked_control=0, max_pending=0, settled=0;
            rocket_fly_trace_directory=directory;
            rocket_fly_trace_active=getenv("XGBA_TEST_LATE_ART_CAPTURE")!=NULL;
            for (unsigned frame=0;frame<1600u;++frame) {
                rocket_step(core,frame<2u?1u:0u,1u);
                const unsigned pending=core->busRead32(core,probe+RHH_GFX_PENDING);
                if (max_pending<pending) max_pending=pending;
                if (WC(2)!=(unsigned)visit_before) ++leaked_visit;
                if (RC(ROCKET_FIELD_LAYOUT)==layout && (RC(ROCKET_FIELD)&0x80000000u))
                    ++leaked_control;
                if (fault_consumed && (RC(ROCKET_FIELD)&0x80000000u)) {
                    if (++settled>=45u) break;
                }
            }
            rocket_fly_trace_active=false;
            rocket_fly_trace_directory=NULL;
            printf("OBS_XGBA_LATE_PUBLISH visit_frames=%u control_frames=%u max_gfx_pending=%u settled=%u\n",
                   leaked_visit,leaked_control,max_pending,settled);
            if (getenv("XGBA_TEST_LATE_ART_ID") && (leaked_visit || leaked_control || settled!=45u))
                fail("Fault published foreign control/visit or did not restore native control");
            SCREEN("campaign-fault-reaction");
            printf("OBS_XGBA_LOCAL_SHORT_READ occurrence=%u consumed=%u observed_reads=%u failed_reads=%u layout=%u field=%08x visit=%x baseline_visit=%x party=%08x baseline_party=%08x dispatch_delta=%u refusals_delta=%u\n",
                    fault_occurrence,fault_consumed,fault_seen,device->failed_reads-failed,RC(ROCKET_FIELD_LAYOUT),RC(ROCKET_FIELD),WC(2),visit_before,core->busRead32(core,party_addr),oldParty,RC(ROCKET_DISPATCH)-old_dispatch,WC(3)-old_refusals);
            const bool double_fault=fault_rollback_dependency!=NULL;
            const unsigned failure_count=double_fault?2u:1u;
            const unsigned expected_layout=double_fault?10u:source_layout;
            if (!fault_consumed || fault_rollback_consumed!=double_fault || device->failed_reads!=failed+failure_count ||
                RC(ROCKET_FIELD_LAYOUT)!=expected_layout || WC(2)!=visit_before || core->busRead32(core,party_addr)!=oldParty)
                fail("Short read published a donor map/visit, changed party or did not exercise real provider recovery");
            if (core->busRead32(core,probe+RHH_PAGE_RESIDENT) || core->busRead32(core,probe+RHH_LEASE_OWNER) ||
                core->busRead32(core,probe+RHH_GFX_PENDING))
                fail("Fault left a page or a graphics lease active");
            if (getenv("XGBA_TEST_LATE_ART_ID") && (PC(RHH_LIVE_X)!=(double_fault?11u:source_x) ||
                PC(RHH_LIVE_Y)!=(double_fault?8u:source_y)))
                fail("Late recovery did not restore the measured source tile");
            if (external_source) {
                uint32_t dst_vram=2166136261u;
                for (unsigned i=0;i<32768u;++i) dst_vram=(dst_vram^core->busRead8(core,0x06000000u+i))*16777619u;
                if (RC(ROCKET_FIELD)!=0x80010001u || PC(RHH_LIVE_X)!=(double_fault?11u:source_x) ||
                    PC(RHH_LIVE_Y)!=(double_fault?8u:source_y) || (source_vram==dst_vram)==double_fault)
                    fail("External recovery changed gift, position or source-specific graphics");
                printf("PASS_XGBA_EXTERNAL_ROLLBACK dual=%u source_tiles=%08x recovered_tiles=%08x coords=%u,%u page_resident=0 lease_owner=0 gfx_pending=0 reward=1\n",
                       double_fault,source_vram,dst_vram,PC(RHH_LIVE_X),PC(RHH_LIVE_Y));
            }
            fault_dependency=NULL;
            fault_rollback_dependency=NULL;
            if (fault_occurrence==1u && !getenv("XGBA_TEST_LATE_ART_ID") && WC(3)!=old_refusals+1u)
                fail("Preflight failure did not register its refusal");
            if (fault_occurrence==1u || getenv("XGBA_TEST_SAVE_REFUSAL")) {
                if (fault_occurrence==1u && !getenv("XGBA_TEST_LATE_ART_ID") && getenv("XGBA_TEST_SAVE_REFUSAL"))
                    rocket_press(core,1u<<1,120);
            }
            if (getenv("XGBA_TEST_SAVE_REFUSAL")) {
                if (getenv("XGBA_TEST_LOCAL_WITH_GIFT") && RC(ROCKET_FIELD)!=0x80010001u)
                    fail("Refusal changed the actual Rocket TM or its quest flag");
                if (!(RC(ROCKET_FIELD)&0x80000000u))
                    fail("Cannot native Save after refusal; source control did not return");
                rocket_campaign_save(core,addr,0u,0u);
                rocket_step(core,0,250);
                SCREEN("campaign-fault-saved-source");
                printf("PASS_XGBA_LOCAL_SHORT_SAVE layout=%u visit=%x party=%08x reward=%u\n",RC(ROCKET_FIELD_LAYOUT),WC(2),oldParty,RC(ROCKET_FIELD)&1u);
            } else {
                if (fault_occurrence!=1u || getenv("XGBA_TEST_LATE_ART_ID")) {
                    rocket_open_fly(core);
                    for (unsigned i=0;i<6u && WC(0)!=page;++i) rocket_press(core,1u<<8,24);
                }
                rocket_press(core,1u,3);
                for (unsigned i=0;i<1600u && (RC(ROCKET_FIELD_LAYOUT)!=layout || !(RC(ROCKET_FIELD)&0x80000000u));++i)
                    rocket_step(core,0,1);
                SCREEN("campaign-fault-retry");
                if (RC(ROCKET_FIELD_LAYOUT)!=layout || WC(2)!=(visit_before|(1u<<bit)) ||
                    PC(RHH_LIVE_X)!=x || PC(RHH_LIVE_Y)!=y || core->busRead32(core,party_addr)!=oldParty || device->failed_reads!=failed+failure_count)
                    fail("The same flight did not succeed exactly once once I/O was restored");
                printf("OBS_XGBA_LOCAL_SHORT_RETRY layout=%u coords=%u,%u visit=%x party=%08x\n",
                       RC(ROCKET_FIELD_LAYOUT),PC(RHH_LIVE_X),PC(RHH_LIVE_Y),WC(2),core->busRead32(core,party_addr));
            }
            rocket_record_directory=NULL;
            return;
        }
        SCREEN("campaign-new-donor-fly-preview");
        rocket_press(core,1u,2);
        for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=layout || !(RC(ROCKET_FIELD)&0x80000000u));++i)
             rocket_step(core,0,1);
        if (RC(ROCKET_FIELD_LAYOUT)!=layout||WC(2)!=expectedArrivalVisit||PC(RHH_LIVE_X)!=x||PC(RHH_LIVE_Y)!=y||
            RC(ROCKET_FIELD)!=rewardField||device->failed_reads)
            fail("Native Fly did not land at the donor's measured control tile");
        SCREEN("campaign-new-donor-arrival");
        for (unsigned i=0;i<240u && PC(RHH_LIVE_Y)<y+2;++i)
            rocket_step(core,1u<<7,1);
        rocket_step(core,0,36);
        if (RC(ROCKET_FIELD_LAYOUT)!=layout||PC(RHH_LIVE_X)!=x||PC(RHH_LIVE_Y)!=y+2||
            WC(2)!=expectedArrivalVisit||core->busRead32(core,party_addr)!=oldParty)
            fail("Donor native walking did not preserve shared state");
        SCREEN("campaign-new-donor-moved");
        rocket_campaign_save(core,addr,0u,0u);
        rocket_step(core,0,215);
        SCREEN("campaign-new-donor-saved");
        rocket_record_directory=NULL;
        printf("PASS_XGBA_CAMPAIGN_NEW_DONOR_LIVE layout=%u visit=%x party=%08x reward=%u\n",layout,expectedArrivalVisit,oldParty,rewardField&1u);
        return;
    }
    const uint32_t all_towns = 0x1bu; /* Oldale remains unvisited. */
    if (cold) {
        rocket_step(core,0,300);
        for (unsigned i=0;i<8u && !RC(ROCKET_CONTINUE_MENU);++i)
            rocket_press(core,1u<<3,110);
        if (flash_recover && !RC(ROCKET_CONTINUE_MENU)) {
            /* The stock warning branch doesn't go through the clean-save menu
             * witness. Capture it before pressing A; the Continue-selected
             * witness and expected field/contents below still must be real. */
            SCREEN("campaign-flash-fallback-warning");
            rocket_press(core,1u,150);
            if (!RC(ROCKET_CONTINUE_SELECTED))
                SCREEN("campaign-flash-fallback-continue");
        } else if (!RC(ROCKET_CONTINUE_MENU) || RC(ROCKET_CONTINUE_SELECTED)) {
            fail("Campaign cold process did not reach native Continue");
        }
        for (unsigned i=0;i<5u && !RC(ROCKET_CONTINUE_SELECTED);++i)
            rocket_press(core,1u,90);
        for (unsigned i=0;i<720u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
            rocket_step(core,0,1);
        if (flash_recover) {
            const bool old=WC(2)==2u;
            if (RC(ROCKET_FIELD)!=(old?0x80000000u:0x80010001u) || RC(ROCKET_FIELD_LAYOUT)!=10u ||
                !RC(ROCKET_CONTINUE_SELECTED) || device->failed_reads || SC(1)!=6u || SC(4) ||
                (old ? (SC(0)||SC(2)||SC(3)||SC(5)||SC(6)||SC(7)||SC(9)||SC(10)||SC(11)||WC(2)!=2u) :
                (WC(2)!=all_towns||SC(0)!=1u||SC(2)!=1u||SC(3)!=1u||SC(5)!=1u||SC(6)!=1u||
                 SC(7)!=1u||SC(9)!=1u||SC(10)!=1u||SC(11)!=1u)))
                fail("Interrupted campaign Flash recovered mixed live data");
            SCREEN("campaign-flash-recovered");
            printf("PASS_XGBA_CAMPAIGN_FLASH_RECOVER snapshot=%s visited=%02x party=%08x\n",
                    old?"old":"new",WC(2),core->busRead32(core,party_addr));
            return;
        }
        if (flash_cut && (!RC(ROCKET_CONTINUE_SELECTED) || RC(ROCKET_FIELD)!=0x80000000u))
            fail("Second Save setup did not load the clean first native slot");
        if (!flash_cut) {
        if (WC(2)!=all_towns || RC(ROCKET_FIELD)!=0x80010001u ||
            RC(ROCKET_FIELD_LAYOUT)!=10u || !RC(ROCKET_CONTINUE_SELECTED) || device->failed_reads)
            fail("Native Continue did not restore all visit bits and Rocket reward");
        SCREEN("campaign-cold-continue");
        if (wild) {
            const uint32_t species=core->busRead32(core,wild+12u);
            const uint32_t pid=core->busRead32(core,wild+16u);
            if (!species || !core->busRead32(core,wild+20u) || core->busRead32(core,wild+24u))
                fail("Fresh Continue lost the boxed wild capture or its caught data");
            printf("PASS_XGBA_CAMPAIGN_WILD_COLD species=%u pid=%08x dex_caught=1 rocket_tm=1\n",species,pid);
        }
        if (starter) {
            if (SC(0)!=1u || SC(1)!=6u || SC(2)!=1u || SC(3)!=1u || SC(4))
                fail("Fresh Continue failed the Hoenn starter, PC, Pokédex, or original party checks");
            rocket_press(core,1u<<7,20);
            rocket_press(core,1u,180);
            if (SC(4)!=1u || SC(0)!=1u || SC(1)!=6u || SC(2)!=1u || SC(3)!=1u)
                fail("Cold duplicate Birch visit changed starter state or did not take the repeat branch");
            rocket_step(core,0,540);
            SCREEN("campaign-birch-cold-duplicate");
            puts("PASS_XGBA_CAMPAIGN_STARTER_COLD party_count=6 treecko_pc=1 dex_caught=1 duplicate_refused=1");
        }
        if (firered) {
            if (!starter || SC(5)!=1u || SC(6)!=1u || SC(7)!=1u || SC(8))
                fail("Fresh Continue did not restore FireRed starter state separately from Hoenn");
            for (unsigned i=0;i<12u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
                rocket_press(core,1u,140);
            rocket_open_fly(core);
            rocket_press(core,1u<<9,20);
            rocket_press(core,1u<<9,20);
            if (WC(0)!=3u || WC(1))
                fail("Cold native L wrap did not select FireRed");
            rocket_press(core,1u,2);
            for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=788u ||
                    !(RC(ROCKET_FIELD)&0x80000000u));++i)
                rocket_step(core,0,1);
            rocket_step(core,0,75);
            if (RC(ROCKET_FIELD_LAYOUT)!=788u || WC(2)!=all_towns)
                fail("Could not return to Pallet in a new emulator process");
            rocket_press(core,1u<<6,20);
            rocket_press(core,1u,180);
            if (SC(8)!=1u || SC(5)!=1u || SC(6)!=1u || SC(7)!=1u || SC(0)!=1u || SC(2)!=1u || SC(3)!=1u)
                fail("Cold Oak duplicate did not take the native repeat branch or modified shared storage");
            rocket_step(core,0,540);
            SCREEN("campaign-oak-cold-duplicate");
            puts("PASS_XGBA_CAMPAIGN_FIRERED_COLD both_starters_in_pc=1 dex_caught=1 duplicate_refused=1");
        }
        if (johto) {
            if (!starter || SC(9)!=1u || SC(10)!=1u || SC(11)!=1u || SC(12))
                fail("Fresh Continue did not restore Johto starter state separately from the other regions");
            for (unsigned i=0;i<12u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
                rocket_press(core,1u,140);
            rocket_open_fly(core);
            rocket_press(core,1u<<9,20);
            if (WC(0)!=2u || WC(1))
                fail("Cold native L from FireRed did not select New Bark");
            rocket_press(core,1u,2);
            for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=789u ||
                    !(RC(ROCKET_FIELD)&0x80000000u));++i)
                rocket_step(core,0,1);
            rocket_step(core,0,75);
            if (RC(ROCKET_FIELD_LAYOUT)!=789u || WC(2)!=all_towns)
                fail("Could not return to New Bark in a new emulator process");
            rocket_press(core,1u<<6,20);
            rocket_press(core,1u,180);
            if (SC(12)!=1u || SC(9)!=1u || SC(10)!=1u || SC(11)!=1u ||
                SC(0)!=1u || SC(2)!=1u || SC(3)!=1u || SC(5)!=1u || SC(6)!=1u || SC(7)!=1u)
                fail("Cold Elm duplicate did not take native repeat branch or altered another starter");
            rocket_step(core,0,540);
            SCREEN("campaign-elm-cold-duplicate");
            puts("PASS_XGBA_CAMPAIGN_JOHTO_COLD three_starters_in_pc=1 dex_caught=1 duplicate_refused=1");
        }
        printf("PASS_XGBA_CAMPAIGN_COLD visited=%02x party=%08x reward=1\n",
               WC(2),core->busRead32(core,party_addr));
        return;
        }
    }
    rocket_step(core,0,90);
    const uint32_t team = core->busRead32(core,party_addr);
    const bool direct=rocket_first && enabled;
    if (!team || WC(2)!=(direct?1u:2u) || PC(RHH_LIVE_LAYOUT)!=(direct?786u:10u)
        || (direct && (RC(ROCKET_FIELD)!=0x80000000u || PC(RHH_LIVE_X)!=14u ||
                      PC(RHH_LIVE_Y)!=5u || RC(ROCKET_CONFIRM)||RC(ROCKET_DISPATCH))))
        fail("Campaign fixture did not reach the expected first playable map under stock New Game");
    if (starter && (SC(0) || SC(1)!=6u || SC(2) || SC(3) || SC(4)))
        fail("Starting Hoenn event must be untouched with exactly six travelling Pokémon");
    if (flash_baseline) {
        if (!starter || !firered || !johto || !map_art || cold || !enabled)
            fail("Power cut needs distinct campaign snapshots");
        rocket_campaign_save(core,addr,0u,0u);
        SCREEN("campaign-flash-baseline");
        printf("PASS_XGBA_CAMPAIGN_FLASH_BASELINE party=%08x\n",team);
        return;
    }
    if (direct) {
        SCREEN("campaign-rocket-first-control");
        puts("PASS_XGBA_CAMPAIGN_ROCKET_FIRST location=burned_tower initial_visits=01 initial_flights=0");
    } else {
        rocket_open_fly(core);
        rocket_press(core,1u<<9,20); /* native L: Hoenn -> Rocket */
        if (WC(0)!=0u || WC(1)!=0u || (map_art && WC(4)!=(enabled ? 1u : 0u)))
            fail("Native L did not cycle to Rocket Edition with the correct authenticated backdrop");
        SCREEN("campaign-fly-rocket");
        rocket_press(core,1u,2);
        if (!enabled) {
            rocket_step(core,0,120);
            if (WC(3)!=1u || RC(ROCKET_CONFIRM) || WC(2)!=2u || PC(RHH_LIVE_LAYOUT)!=10u)
                fail("Provider-off Rocket was not declined before travel");
            rocket_press(core,1u<<1,120);
            puts("PASS_XGBA_CAMPAIGN_DISABLED rocket_refused=1");
            return;
        }
        for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=786u || !(RC(ROCKET_FIELD)&0x80000000u));++i)
            rocket_step(core,0,1);
        if (RC(ROCKET_FIELD_LAYOUT)!=786u || WC(2)!=3u)
            fail("First Rocket arrival did not commit its independent visit");
    }
    SCREEN("campaign-rocket-arrival");
    for (unsigned i=0;i<180u && PC(RHH_LIVE_Y)>4u;++i)
        rocket_step(core,1u<<6,1);
    rocket_step(core,0,32);
    if (PC(RHH_LIVE_X)!=14u || PC(RHH_LIVE_Y)!=4u)
        fail("Campaign route failed to walk up to the native Rocket gift");
    for (unsigned i=0;i<28u && !RC(ROCKET_REWARD);++i)
        rocket_press(core,1u,140);
    if (RC(ROCKET_REWARD)!=1u)
        fail("Native Rocket gift not claimed in campaign mode");
    SCREEN("campaign-rocket-reward");
    for (unsigned i=0;i<24u && !(RC(ROCKET_FIELD)&0x80000000u);++i)
        rocket_press(core,1u,145);
    if (RC(ROCKET_FIELD)!=0x80010001u)
        fail("Native Rocket gift left incorrect field state");
    const unsigned page[] = {1,2,3,0,1};
    const unsigned layouts[] = {10,johto?789u:787u,788,786,10};
    const unsigned masks[] = {3,11,27,27,27};
    const char *menus[] = {"campaign-fly-hoenn","campaign-fly-johto",
                           "campaign-fly-firered","campaign-fly-rocket-revisit","campaign-fly-home"};
    const char *landings[] = {"campaign-hoenn-arrival","campaign-johto-arrival",
                              "campaign-firered-arrival","campaign-rocket-return","campaign-hoenn-return"};
    for (unsigned trip=0;trip<5u;++trip) {
        rocket_step(core,0,100);
        const uint32_t ready = RC(ROCKET_READY);
        rocket_open_fly(core);
        if (RC(ROCKET_READY) <= ready)
            fail("Could not reopen the in-game Fly menu after campaign landing");
        rocket_press(core,1u<<8,20); /* native R: next page, including wrap */
        if (WC(0)!=page[trip] || WC(1)!=0u || (map_art && WC(4)!=page[trip]+1u))
            fail("Native R did not choose the expected campaign page and visible map art");
        SCREEN(menus[trip]);
        if (trip==0u) {
            rocket_press(core,1u<<7,20);
            if (WC(1)!=1u) fail("Native Down did not select the second Hoenn slot");
            rocket_press(core,1u,30);
            if (WC(3)!=1u || WC(2)!=(direct?1u:3u) || RC(ROCKET_FIELD_LAYOUT)!=786u)
                fail("Unvisited Oldale selection changed campaign or visited bits");
            SCREEN("campaign-unvisited-refused");
            rocket_press(core,1u<<6,20);
        }
        const struct GBA *gba = core->board;
        struct RocketFaultLogger trace={{rocket_fault_log,NULL},gba->cpu,core,
          addr[ROCKET_RELOAD_OBJECT],addr[ROCKET_RELOAD_POINTER],0};
        struct mLogger *prior=mLogGetContext();
        mLogSetDefaultLogger(&trace.logger);
        rocket_press(core,1u,2);
        for (unsigned i=0;i<1500u && (RC(ROCKET_FIELD_LAYOUT)!=layouts[trip] ||
                !(RC(ROCKET_FIELD)&0x80000000u));++i)
            rocket_step(core,0,1);
        rocket_step(core,0,75);
        mLogSetDefaultLogger(prior);
        fprintf(stderr,"Campaign trip %u layout=%u mask=%x field=%x failed=%u\n",trip,
                RC(ROCKET_FIELD_LAYOUT),WC(2),RC(ROCKET_FIELD),device->failed_reads);
        if (RC(ROCKET_FIELD_LAYOUT)!=layouts[trip] || WC(2)!=masks[trip] ||
            RC(ROCKET_FIELD)!=0x80010001u || device->failed_reads)
            fail("Campaign Fly failed its destination layout, state, or sidecar check");
        SCREEN(landings[trip]);
        if (johto && trip==1u) {
            if (!starter || SC(0)!=1u || SC(1)!=6u || SC(2)!=1u || SC(3)!=1u ||
                SC(5) || SC(6) || SC(7) || SC(9) || SC(10) || SC(11) || SC(12))
                fail("Johto starter must be untouched after Birch and before Oak");
            if (!rocket_sprite_in_oam(core,addr[ROCKET_SPRITE_BUFFER],
                                      addr[ROCKET_UNFADED_PALETTES],addr[ROCKET_FADED_PALETTES]))
                fail("Elm's authentic staged frame and BGR555 palette were not in native video memory");
            rocket_press(core,1u<<6,20);
            rocket_press(core,1u,180);
            rocket_step(core,0,540);
            if (SC(9) || SC(10) || SC(11)) fail("Cyndaquil was given before confirming Elm's offer");
            SCREEN("campaign-elm-offer");
            for (unsigned n=0;n<5u && !SC(9);++n)
                rocket_press(core,1u,90);
            if (SC(9)!=1u || SC(1)!=6u || SC(10)!=1u || SC(11)!=1u || SC(12) ||
                SC(0)!=1u || SC(2)!=1u || SC(3)!=1u || SC(5) || SC(6) || SC(7))
                fail("Native Elm did not box Cyndaquil separately from Birch and Oak");
            rocket_step(core,0,540);
            SCREEN("campaign-elm-starter-boxed");
            for (unsigned n=0;n<8u && !(RC(ROCKET_FIELD)&0x80000000u);++n)
                rocket_press(core,1u,90);
            if (!(RC(ROCKET_FIELD)&0x80000000u)) fail("Elm grant did not release native field controls");
            puts("PASS_XGBA_CAMPAIGN_JOHTO_NATURAL authentic_obj=1 distinct_joins=1 dex_caught=1");
        }
        if (firered && trip==2u) {
            if (!starter || SC(0)!=1u || SC(1)!=6u || SC(2)!=1u || SC(3)!=1u || SC(5) || SC(6) || SC(7) || SC(8))
                fail("FireRed starter state should start untouched while Hoenn is already complete");
            if (!rocket_sprite_in_oam(core,addr[ROCKET_SPRITE_BUFFER],
                                      addr[ROCKET_UNFADED_PALETTES],addr[ROCKET_FADED_PALETTES]))
                fail("Active Oak object did not have its staged frame and RGB555 palette in native video memory");
            rocket_press(core,1u<<6,20); /* Face Oak in Pallet by physical Up. */
            rocket_press(core,1u,180);
            rocket_step(core,0,540);
            if (SC(5) || SC(6) || SC(7)) fail("Squirtle was granted before confirming Oak's offer");
            SCREEN("campaign-oak-offer");
            for (unsigned n=0;n<5u && !SC(5);++n)
                rocket_press(core,1u,90);
            if (SC(5)!=1u || SC(1)!=6u || SC(6)!=1u || SC(7)!=1u || SC(8) ||
                SC(0)!=1u || SC(2)!=1u || SC(3)!=1u)
                fail("Native Oak acceptance did not box Squirtle independently of Hoenn");
            rocket_step(core,0,540);
            SCREEN("campaign-oak-starter-boxed");
            for (unsigned n=0;n<8u && !(RC(ROCKET_FIELD)&0x80000000u);++n)
                rocket_press(core,1u,90);
            if (!(RC(ROCKET_FIELD)&0x80000000u))
                fail("Oak grant did not release native field controls");
            puts("PASS_XGBA_CAMPAIGN_FIRERED_NATURAL authentic_obj=1 both_starters_in_pc=1 dex_caught=1");
        }
        if (starter && trip==0u) {
            rocket_press(core,1u<<7,20); /* Face the actual outdoor Birch object. */
            rocket_press(core,1u,180);   /* Open his native yes/no menu. */
            if (SC(0) || SC(2) || SC(3))
                fail("Treecko was given before confirming Birch's starter prompt");
            rocket_step(core,0,540);
            SCREEN("campaign-birch-offer");
            for (unsigned n=0;n<5u && !SC(0);++n)
                rocket_press(core,1u,90);
            if (SC(0)!=1u || SC(1)!=6u || SC(2)!=1u || SC(3)!=1u || SC(4))
                fail("Native Birch acceptance did not box Treecko and register it without replacing the party");
            rocket_step(core,0,540);
            SCREEN("campaign-birch-starter-boxed");
            for (unsigned n=0;n<8u && !(RC(ROCKET_FIELD)&0x80000000u);++n)
                rocket_press(core,1u,90);
            if (!(RC(ROCKET_FIELD)&0x80000000u))
                fail("Birch starter dialogue did not release overworld controls");
            puts("PASS_XGBA_CAMPAIGN_STARTER_NATURAL party_count=6 treecko_pc=1 dex_caught=1");
        }
    }
    if (starter && (SC(0)!=1u || SC(1)!=6u || SC(2)!=1u || SC(3)!=1u || SC(4)))
        fail("Visiting other campaigns after receiving a starter altered the live PC or Pokédex");
    if (johto && (SC(9)!=1u || SC(10)!=1u || SC(11)!=1u || SC(12)))
        fail("Later campaigns affected Johto starter data");
    if (firered && (SC(5)!=1u || SC(6)!=1u || SC(7)!=1u || SC(8)))
        fail("Returning to Rocket and Hoenn lost FireRed starter data");
    if (core->busRead32(core,party_addr)!=team)
        fail("Native four-page circuit changed the party fingerprint");
    if (wild) {
        rocket_campaign_wild_capture(core,directory,wild,w,addr,probe,party_addr);
        if (SC(1)!=6u || WC(2)!=all_towns)
            fail("Wild capture route modified the carried party or visit data");
    }
    if (!write_flash) fail("Campaign acceptance requires native Flash output");
    unsigned cut_threshold=flash_cut?(unsigned)strtoul(flash_cut,NULL,10):0u;
    if (flash_cut && !cut_threshold) cut_threshold=UINT32_MAX;
    rocket_campaign_save(core,addr,0u,cut_threshold);
    SCREEN("campaign-native-saved");
    if (map_art) puts("PASS_XGBA_CAMPAIGN_MAP_ART native_art_pages=4 source_johto=1 rocket_chrome=1");
    printf("PASS_XGBA_CAMPAIGN_ROUNDTRIP visited=%02x party=%08x flights=%u reward=1 unvisited_refused=1\n",
           WC(2),core->busRead32(core,party_addr),(direct?5u:6u)+(wild?2u:0u));
    #undef SC
    #undef SCREEN
    #undef PC
    #undef RC
    #undef WC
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
    const char *campaign_witness = getenv("XGBA_NATIVE_CAMPAIGN_WITNESS");
    if (campaign_witness) {
        if (!three || sajadi || loss || missing)
            fail("Campaign acceptance needs the bounded no-trainer four-page fixture");
        rocket_campaign_fly(core,directory,enabled,cold_continue,write_flash,probe,addr,
            addr[ROCKET_SYMBOL_COUNT]+4u,device,campaign_witness);
        return;
    }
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
        if (sajadi) {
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
            if (sajadi) {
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
        if (sajadi) {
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
                || device->failed_reads || faults.reports || RP(RHH_PAGE_RESIDENT)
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
