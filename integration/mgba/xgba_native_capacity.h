/* Private native authoring stress harness: assertions use actual guest CPU
 * witnesses and authenticated file reads, never direct game memory writes. */
#include <time.h>

struct CapacityStats {
    uint64_t frames,ns,maximum,hist[6];
    uint32_t active_page,display_pending;
    struct RocketHeapMinimum heap;
};

static uint64_t capacity_now(void)
{
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t))fail("Monotonic clock unavailable");
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}

static void capacity_frame(struct mCore *core,uint32_t p,uint32_t heap,uint32_t keys,
                           struct CapacityStats *stat,bool measure_heap)
{
    const uint64_t start=capacity_now();
    core->setKeys(core,keys);
    core->runFrame(core);
    const uint64_t d=capacity_now()-start;
    stat->frames++;
    stat->ns+=d;
    if(d>stat->maximum)stat->maximum=d;
    unsigned bin=d<=1000000?0:d<=2000000?1:d<=4000000?2:d<=8000000?3:d<=16666667?4:5;
    stat->hist[bin]++;
    uint32_t amount=core->busRead32(core,p+RHH_PAGE_RESIDENT);
    if(amount>stat->active_page)stat->active_page=amount;
    amount=core->busRead32(core,p+RHH_GFX_PENDING);
    if(amount>stat->display_pending)stat->display_pending=amount;
    if(measure_heap||stat->frames%15u==0)rocket_heap_sample(core,heap,&stat->heap);
}

static const struct ExtraResourceFile *capacity_page(const struct ResourceFile *r,
                                                       char kind,unsigned layout)
{
    char id[24];
    snprintf(id,sizeof(id),"rhh.%c.%04x.00",kind,layout);
    for(unsigned i=0;i<r->extra_count;++i)if(!strcmp(id,r->extra[i].id))return &r->extra[i];
    fail("Capacity pack not supplied");
    return NULL;
}

static void capacity_shot(struct mCore *core,const char *dir,const char *name)
{
    char p[1024];
    if(snprintf(p,sizeof(p),"%s/%s.png",dir,name)>=(int)sizeof(p))
        fail("Capacity LCD path too long");
    save_native_frame(core,p);
}

static bool capacity_vram_marker(struct mCore *core,const struct ResourceFile *r,unsigned layout)
{
    const unsigned bg2cnt=core->busRead16(core,0x0400000cu);
    const unsigned chr=0x06000000u+((bg2cnt>>2)&3u)*0x4000u;
    const char types[2]={'p','s'};
    for(unsigned k=0;k<2;++k) {
        const struct ExtraResourceFile *entry=capacity_page(r,types[k],layout);
        FILE *file=fopen(r->path,"rb");
        if(!file || fseeko(file,(off_t)(entry->offset+64u),SEEK_SET))fail("VRAM marker source");
        int a=fgetc(file),b=fgetc(file);
        fclose(file);
        if(a==EOF||b==EOF)fail("VRAM file marker unexpectedly truncated");
        unsigned want=(unsigned)(a|(b<<8)),where=chr+k*0x4000u+64u;
        unsigned observed=core->busRead16(core,where);
        if(want!=observed){
            fprintf(stderr,"capacity VRAM native marker bad kind=%c layout=%u at=%08x want=%04x observed=%04x bg2=%04x\n",
                    types[k],layout,where,want,observed,bg2cnt);
            return false;
        }
    }
    return true;
}

static void capacity_live(struct mCore *core,uint32_t probe,const char *directory,
                          const struct XgbaGbaDevice *d,const struct ResourceFile *r,
                          const char *arguments,int enabled)
{
    unsigned first,count,laps,heap,over,metrics;
    if(!enabled || sscanf(arguments,"%u:%u:%u:%x:%u:%x",&first,&count,&laps,&heap,&over,&metrics)!=6 ||
       count<2 || count>64 || !laps || laps>8 || over>1)
        fail("Bad bounded native capacity run configuration");
    struct CapacityStats s={.heap={0xffffffffu,0xffffffffu,0}};
    #define READ(o) core->busRead32(core,probe+(o))
    #define RUN(k,v) capacity_frame(core,probe,heap,k,&s,v)
    const char *flashpath=getenv("XGBA_NATIVE_CAPACITY_FLASH");
    if(getenv("XGBA_NATIVE_CAPACITY_COLD")) {
        if(!flashpath || !over)fail("Cold boundary proof lacks guarded native Flash");
        rocket_step(core,0,550);
        rocket_press(core,1u<<3,120);
        capacity_shot(core,directory,"native-capacity-cold-continue-menu");
        for(unsigned i=0;i<5u&&READ(RHH_LIVE_LAYOUT)!=first+count-1u;++i)
            rocket_press(core,1u,150);
        rocket_step(core,0,75);
        if(READ(RHH_LIVE_LAYOUT)!=first+count-1u || READ(RHH_LIVE_STATE)!=1u ||
           READ(RHH_CHURN_EXTERNAL)!=1u || !capacity_vram_marker(core,r,first+count-1u))
            fail("Cold Continue did not restore saved near-limit resident map");
        const unsigned x=READ(RHH_LIVE_X), y=READ(RHH_LIVE_Y);
        for(unsigned f=0;f<60u&&READ(RHH_LIVE_X)==x;++f)RUN(1u<<5,false);
        for(unsigned f=0;f<20u;++f)RUN(0,true);
        if(READ(RHH_LIVE_LAYOUT)!=first+count-1u || READ(RHH_LIVE_X)>=x || READ(RHH_LIVE_Y)!=y)
            fail("Cold Continue did not restore native movement at saved location");
        capacity_shot(core,directory,"native-capacity-cold-control");
        printf("PASS_XGBA_NATIVE_GRID_GUARD_COLD layout=%u saved_xy=%u,%u physical_control=1\n",
            READ(RHH_LIVE_LAYOUT),x,y);
        return;
    }
    for(unsigned f=0;f<1200u&&READ(RHH_LIVE_FRAMES)<20u;++f)RUN(0,true);
    if(READ(RHH_LIVE_STATE)!=1u || READ(RHH_LIVE_LAYOUT)!=first)
        fail("Native capacity fixture failed to reach first real room");
    rocket_heap_sample(core,heap,&s.heap);
    unsigned heaps0=s.heap.count;
    uint32_t transitions=READ(RHH_LIVE_TRANSITIONS);
    const uint32_t page=READ(RHH_PAGE_ADDRESS);
    if(capacity_page(r,'m',first)->complete_reads!=1u ||
       capacity_page(r,'p',first)->complete_reads!=1u ||
       capacity_page(r,'s',first)->complete_reads!=1u) {
        fprintf(stderr,"boot page map=%u primary=%u secondary=%u failed=%u too_large=%u\n",
            capacity_page(r,'m',first)->complete_reads,capacity_page(r,'p',first)->complete_reads,
            capacity_page(r,'s',first)->complete_reads,d->failed_reads,d->provider_too_large);
        fail("Three distinct capacity boot pages were not fetched");
    }
    if(!capacity_vram_marker(core,r,first))fail("Boot did not render both external tileset markers");
    capacity_shot(core,directory,"native-capacity-start");
    unsigned current=first;
    for(unsigned l=0;l<laps;++l)for(unsigned step=0;step<2u*(count-1u);++step)
    {
        bool east=step<count-1u;
        unsigned target=east?current+1u:current-1u;
        uint32_t native0=READ(RHH_LIVE_TRANSITIONS), serial=READ(RHH_CHURN_SERIAL), generation=READ(RHH_PAGE_GENERATION);
        const unsigned mr=capacity_page(r,'m',target)->complete_reads,
                       pr=capacity_page(r,'p',target)->complete_reads,
                       sr=capacity_page(r,'s',target)->complete_reads;
        bool crossed=false;
        for(unsigned f=0;f<900u;++f) {
            RUN(1u<<(east?4u:5u),false);
            if(READ(RHH_LIVE_LAYOUT)!=current){crossed=true;break;}
        }
        for(unsigned f=0;f<32u;++f)RUN(0,true);
        unsigned actual=READ(RHH_LIVE_LAYOUT);
        unsigned map_bytes=READ(RHH_CHURN_BYTES);
        char prefix[24];
        snprintf(prefix,sizeof(prefix),"rhh.m.%04x.",target);
        if(!crossed || actual!=target || READ(RHH_LIVE_TRANSITIONS)!=native0+1 ||
           READ(RHH_CHURN_SERIAL)!=serial+1 || READ(RHH_CHURN_LAYOUT)!=target ||
           READ(RHH_CHURN_EXTERNAL)!=1u || READ(RHH_PAGE_GENERATION)<generation+3 ||
           capacity_page(r,'m',target)->complete_reads!=mr+1 ||
           capacity_page(r,'p',target)->complete_reads!=pr+1 ||
           capacity_page(r,'s',target)->complete_reads!=sr+1 ||
           READ(RHH_PAGE_RESIDENT)||READ(RHH_GFX_PENDING)||core->busRead32(core,metrics+4u)||d->failed_reads||
           rhh_dma_hits_range(core,page,16384u) || !capacity_vram_marker(core,r,target) ||
           xgba_expansion_source_hash(r,prefix,map_bytes)!=READ(RHH_CHURN_HASH))
        {
            fprintf(stderr,"capacity first failure lap=%u step=%u from=%u expected=%u actual=%u "
              "xy=%u,%u serial0=%u serial=%u external=%u gen=%u failed=%u p=%u s=%u m=%u "
              "pending=%u resident=%u\n",
              l,step,current,target,actual,READ(RHH_LIVE_X),READ(RHH_LIVE_Y),serial,READ(RHH_CHURN_SERIAL),
              READ(RHH_CHURN_EXTERNAL),READ(RHH_PAGE_GENERATION),d->failed_reads,
              capacity_page(r,'p',target)->complete_reads,capacity_page(r,'s',target)->complete_reads,
              capacity_page(r,'m',target)->complete_reads,READ(RHH_GFX_PENDING),READ(RHH_PAGE_RESIDENT));
            capacity_shot(core,directory,"native-capacity-first-failure");
            fail("Native authored capacity transition failed");
        }
        for(unsigned i=0;i<16384u;++i)
            if(core->busRead8(core,page+i)!=0xa5u)fail("Released native page sentinel overwritten");
        if(step==count-2u && l==0u)
            capacity_shot(core,directory,"native-capacity-farthest");
        current=target;
    }
    uint64_t touched=0, repeated=0, library=0;
    unsigned touched_pages=0;
    for(unsigned i=0;i<r->extra_count;++i) {
        const struct ExtraResourceFile *e=&r->extra[i];
        library+=e->length;
        if(e->complete_reads) {
            touched_pages++;
            touched+=e->length;
            repeated+=e->length*e->complete_reads;
        }
    }
    if(touched_pages!=count*3u || READ(RHH_LIVE_TRANSITIONS)-transitions!=2u*laps*(count-1u) || !heaps0)
        fail("Native capacity benchmark cardinality mismatch");
    printf("PASS_XGBA_NATIVE_CAPACITY layouts=%u laps=%u transitions=%u unique_pages=%u "
           "unique_bytes=%"PRIu64" streamed_bytes=%"PRIu64" library_bytes=%"PRIu64" "
           "total_provider_reads=%u live_map_reads=%u primary_loads=%u secondary_loads=%u "
           "graphics_granted=%u graphics_released=%u graphics_refused=%u "
           "frame_boundary_page_resident_peak=%u frame_boundary_gfx_pending_peak=%u "
           "peak_exact_page=%u peak_exact_gfx_stage=%u peak_exact_simultaneous_scratch=%u "
           "primary_vram_bytes=%u secondary_vram_bytes=%u "
           "heap_free_min=%u heap_largest_min=%u heap_samples=%u frames=%"PRIu64" "
           "frame_mean_ns=%"PRIu64" frame_max_ns=%"PRIu64" frame_over_16_67ms=%"PRIu64"\n",
           count,laps,READ(RHH_LIVE_TRANSITIONS)-transitions,touched_pages,touched,repeated,library,d->successful_reads,
           READ(RHH_LIVE_MAP_READS),READ(RHH_LIVE_PRIMARY_READS),READ(RHH_LIVE_SECONDARY_READS),
           READ(RHH_GFX_GRANTED),READ(RHH_GFX_RELEASED),READ(RHH_GFX_REFUSED),s.active_page,
           s.display_pending,core->busRead32(core,metrics),core->busRead32(core,metrics+8u),
           core->busRead32(core,metrics+12u),core->busRead32(core,metrics+16u),core->busRead32(core,metrics+20u),s.heap.free,s.heap.largest,s.heap.count,s.frames,s.ns/s.frames,s.maximum,s.hist[5]);
    fflush(stdout);
    if(over) {
        /* Explicitly isolated destructive boundary attempt *after* the
         * healthy sweep. Never call a staged header a loaded layout. */
        for(unsigned i=0;i<count-1u;++i) {
            unsigned old=READ(RHH_LIVE_LAYOUT);
            for(unsigned f=0;f<900u&&READ(RHH_LIVE_LAYOUT)==old;++f)RUN(1u<<4,false);
            for(unsigned f=0;f<32u;++f)RUN(0,true);
            if(READ(RHH_LIVE_LAYOUT)!=old+1u)fail("Overflow approaching path failed early");
        }
        unsigned old=READ(RHH_LIVE_LAYOUT),before=READ(RHH_CHURN_SERIAL),mid;
        for(unsigned f=0;f<900u&&READ(RHH_LIVE_LAYOUT)==old;++f)RUN(1u<<4,false);
        for(unsigned f=0;f<80u;++f)RUN(0,true);
        mid=READ(RHH_LIVE_LAYOUT);
        fprintf(stdout,"XGBA_NATIVE_CAPACITY_BOUNDARY attempted_cells=10246 from=%u published_layout=%u "
                "map_external_reads=%u hash_serial_delta=%u failed_reads=%u\n",
                old,mid,capacity_page(r,'m',old+1u)->complete_reads,READ(RHH_CHURN_SERIAL)-before,d->failed_reads);
        capacity_shot(core,directory,"native-capacity-above-boundary");
        fflush(stdout);
        if(flashpath) {
            if(mid!=old || READ(RHH_CHURN_SERIAL)!=before || READ(RHH_CHURN_LAYOUT)!=old ||
               capacity_page(r,'m',old+1u)->complete_reads || capacity_page(r,'p',old+1u)->complete_reads ||
               capacity_page(r,'s',old+1u)->complete_reads || d->failed_reads ||
               READ(RHH_PAGE_RESIDENT)||READ(RHH_GFX_PENDING)|| !capacity_vram_marker(core,r,old))
                fail("Early grid refusal mutated live origin or requested target resources");
            const unsigned before_x=READ(RHH_LIVE_X);
            for(unsigned f=0;f<65u && READ(RHH_LIVE_X)==before_x;++f)RUN(1u<<5,false);
            for(unsigned f=0;f<25u;++f)RUN(0,true);
            if(READ(RHH_LIVE_LAYOUT)!=old || READ(RHH_LIVE_X)>=before_x)
                fail("Oversized warp refusal left player controls locked");
            capacity_shot(core,directory,"native-capacity-guard-controllable");
            const unsigned sx=READ(RHH_LIVE_X), sy=READ(RHH_LIVE_Y);
            rocket_press(core,1u<<3,35);
            rocket_press(core,1u<<7,25);
            rocket_press(core,1u<<7,25);
            capacity_shot(core,directory,"native-capacity-save-highlighted");
            rocket_press(core,1u,125);
            capacity_shot(core,directory,"native-capacity-save-confirmation");
            for(unsigned n=0;n<4u;++n) rocket_press(core,1u,130);
            struct GBASavedata *savedata=&((struct GBA *)core->board)->memory.savedata;
            if (!savedata->data || savedata->type!=GBA_SAVEDATA_FLASH1M || !savedata->vf)
                fail("Grid guard proof did not create native 128 KiB Flash");
            unsigned gens=0;
            for(unsigned f=0;f<7200u && gens<14u;++f) {
                RUN(0,false);
                if(f%20u)continue;
                gens=0;
                for(unsigned o=0;o<0x20000u;o+=0x1000u)
                    if(savedata->data[o+0xff8u]==0x25u && savedata->data[o+0xff9u]==0x20u &&
                       savedata->data[o+0xffau]==0x01u && savedata->data[o+0xffbu]==0x08u) ++gens;
            }
            rocket_step(core,0,90);
            fprintf(stderr,"Native guarded Save valid section signatures=%u\n",gens);
            if(gens<14 || !savedata->vf->sync ||
               !savedata->vf->sync(savedata->vf,savedata->data,0x20000u))
                fail("Grid guard proof did not complete genuine Flash sections");
            capacity_shot(core,directory,"native-capacity-guard-saved");
            printf("PASS_XGBA_NATIVE_GRID_GUARD native_save_layout=%u saved_xy=%u,%u sectors=%u target_reads=0 physical_control=1\n",
                old,sx,sy,gens);
            return;
        }
        for(unsigned f=0;f<700u&&READ(RHH_LIVE_LAYOUT)==mid;++f)RUN(1u<<5,false);
        for(unsigned f=0;f<32u;++f)RUN(0,true);
        printf("XGBA_NATIVE_CAPACITY_BOUNDARY_RECOVERY dpad_returned=%u current=%u expected_healthy=%u\n",
               READ(RHH_LIVE_LAYOUT)==old,READ(RHH_LIVE_LAYOUT),old);
        fflush(stdout);
    }
    #undef RUN
    #undef READ
}
