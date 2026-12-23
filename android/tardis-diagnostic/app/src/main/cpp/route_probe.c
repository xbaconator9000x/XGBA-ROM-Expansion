#define _FILE_OFFSET_BITS 64
#define _POSIX_C_SOURCE 200809L
#include "route_probe.h"
#include "tardis_probe_identities.h"
#include "xgba_mgba_device.h"
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>
#include <mgba-util/image.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);
#define SIDE_A ((off_t)0x02000100)
#define SIDE_B ((off_t)0x02000200)
#define PROBE(i) (0x0203f900u+4u*(i))
struct Pack {FILE *f;const char *id;off_t offset;uint8_t sha[32];};
struct World {struct mCore *core;struct XgbaGbaDevice device;struct Pack pack;mColor *lcd;uint8_t sha[32];};
static int lookup(void *p,const char *id,uint64_t *n,uint8_t sha[32]){
    struct Pack *pack=p;if(!n||strcmp(pack->id,id))return 1;*n=64;memcpy(sha,pack->sha,32);return 0;
}
static int read_data(void *p,const char *id,uint8_t *dst,size_t cap,size_t *actual){
    struct Pack *pack=p;if(!actual||strcmp(pack->id,id)||cap<64||!pack->f)return 1;
    if(fseeko(pack->f,pack->offset,SEEK_SET)||fread(dst,1,64,pack->f)!=64)return 1;
    *actual=64;return 0;
}
/* The destination ready bit is granted only after both external payloads
 * are authenticated. Native provider independently verifies each guest read. */
static int verify_sidecar(const char *path){
    FILE *f=fopen(path,"rb");if(!f)return 0;
    int ok=!fseeko(f,0,SEEK_END)&&ftello(f)==SIDE_B+64;
    for(unsigned j=0;ok&&j<2;j++){
        uint8_t got[64],expected[64],actual_sha[32],expected_sha[32];
        for(unsigned i=0;i<64;i++)expected[i]=(uint8_t)((j?0xa0:0x31)+i);
        if(fseeko(f,j?SIDE_B:SIDE_A,SEEK_SET)||fread(got,1,64,f)!=64){ok=0;break;}
        XgbaProviderSha256(got,64,actual_sha);XgbaProviderSha256(expected,64,expected_sha);
        ok=!memcmp(actual_sha,expected_sha,32);
    }
    fclose(f);return ok;
}
static void close_world(struct World *w){
    if(w->core){
        if(w->core->board)((struct GBA*)w->core->board)->xgbaDevice=NULL;
        mCoreConfigDeinit(&w->core->config);w->core->deinit(w->core);w->core=NULL;
    }
    if(w->pack.f)fclose(w->pack.f);
    free(w->lcd);
}
static int open_world(struct World *w,const uint8_t *rom,size_t n,const uint8_t sha[32],const char *file,int dest){
    if(!rom||n<192||n>2u*1024u*1024u)return 0;
    XgbaProviderSha256(rom,n,w->sha);if(memcmp(w->sha,sha,32))return 0;
    w->pack.f=fopen(file,"rb");if(!w->pack.f||fseeko(w->pack.f,0,SEEK_END)||ftello(w->pack.f)!=(SIDE_B+64))return 0;
    w->pack.id=dest?"route.b":"route.a";w->pack.offset=dest?SIDE_B:SIDE_A;
    uint8_t expected[64];for(unsigned i=0;i<64;i++)expected[i]=(uint8_t)((dest?0xa0:0x31)+i);
    XgbaProviderSha256(expected,sizeof(expected),w->pack.sha);
    w->lcd=calloc(TARDIS_LCD_PIXELS,sizeof(mColor));if(!w->lcd)return 0;
    w->core=GBACoreCreate();if(!w->core)return 0;
    if(!w->core->init(w->core)){w->core=NULL;return 0;}
    mCoreInitConfig(w->core,NULL);w->core->setVideoBuffer(w->core,w->lcd,240);
    struct VFile *vf=VFileFromConstMemory(rom,n);if(!vf||!w->core->loadROM(w->core,vf))return 0;
    w->core->reset(w->core);
    w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
    struct XgbaMgbaProviderV1 host={.abi_version=1,.struct_size=sizeof(host),.context=&w->pack,.lookup=lookup,.read=read_data};
    strcpy(host.source_id,dest?"android-route-b":"android-route-a");memcpy(host.source_sha256,w->sha,32);
    if(XgbaDeviceInit(&w->device,&host,1,host.source_id,w->sha))return 0;
    ((struct GBA*)w->core->board)->xgbaDevice=&w->device;
    return 1;
}
static void frames(struct World *w,unsigned keys,unsigned count){
    w->core->setKeys(w->core,keys);while(count--)w->core->runFrame(w->core);w->core->setKeys(w->core,0);
}
static void tap(struct World *w,unsigned key){frames(w,key,3);frames(w,0,12);}
static unsigned read_probe(struct World *w,unsigned i){return w->core->busRead32(w->core,PROBE(i));}
static void pixels(struct World *w,uint32_t *out){
    if(!out)return;
    for(size_t i=0;i<TARDIS_LCD_PIXELS;i++){
        uint32_t c=w->lcd[i];
#ifdef COLOR_16_BIT
        uint32_t r=((c&31u)*255u+15u)/31u,g=(((c>>5)&31u)*255u+15u)/31u,b=(((c>>10)&31u)*255u+15u)/31u;
#else
        uint32_t r=c&255u,g=(c>>8)&255u,b=(c>>16)&255u;
#endif
        out[i]=0xff000000u|(r<<16)|(g<<8)|b;
    }
}
static int take(struct World *w,unsigned target,unsigned generation){
    struct XgbaTardisRequest r={0};
    if(!XgbaTardisTake(&w->device,&r)||r.target!=target||r.generation!=generation||memcmp(r.source_sha256,w->sha,32))return 0;
    if(XgbaTardisTake(&w->device,&r))return 0;
    return 1;
}
int XgbaAndroidRouteProbe(const uint8_t *a,size_t an,const uint8_t *b,size_t bn,
                          const char *sidecar,uint32_t *source_rgba,uint32_t *dest_rgba,
                          char *error,size_t cap){
    struct World s={0},d={0};int ok=0;void *paused=NULL,*after=NULL;size_t sz=0;
#define CHECK(x,msg) do{if(!(x)){snprintf(error,cap,"%s",msg);goto done;}}while(0)
    if(!error||!cap)return 0;error[0]=0;
    CHECK(a&&b&&sidecar,"Invalid diagnostic inputs");
    /* Authenticate both authored ROM inputs before arming any ready bit. */
    uint8_t bsha[32];CHECK(bn>=192&&bn<=2u*1024u*1024u,"Destination fixture size");
    XgbaProviderSha256(b,bn,bsha);CHECK(!memcmp(bsha,TARDIS_HASH_B,32),"Destination fixture SHA mismatch");
    CHECK(verify_sidecar(sidecar),"Source/destination sidecar preflight SHA mismatch");
    CHECK(open_world(&s,a,an,TARDIS_HASH_A,sidecar,0),"Cannot open reviewed source fixture");
    uint8_t wrong[32];memcpy(wrong,s.sha,32);wrong[0]^=1;
    CHECK(!XgbaTardisArm(&s.device,wrong,1u<<2,1),"Wrong source identity accepted");
    CHECK(XgbaTardisArm(&s.device,s.sha,1u<<2,1),"Cannot arm authenticated source");
    frames(&s,0,120);
    CHECK(read_probe(&s,0)==0x58475444u&&read_probe(&s,1)==1&&s.device.successful_reads==1&&read_probe(&s,7)==2,"Source guest sidecar validation failed");
    tap(&s,2);struct XgbaTardisRequest no={0};
    CHECK(read_probe(&s,2)==1&&read_probe(&s,3)==1&&!XgbaTardisTake(&s.device,&no),"Source unarmed guest target was not refused");
    tap(&s,1);CHECK(read_probe(&s,4)==1&&read_probe(&s,5)==1&&take(&s,2,1),"Source A guest request not authenticated/take-once");
    CHECK(!XgbaTardisArm(&s.device,s.sha,1u<<2,1),"Replayed generation accepted");
    XgbaTardisDisarm(&s.device);sz=s.core->stateSize(s.core);paused=malloc(sz);after=malloc(sz);
    CHECK(paused&&after&&s.core->saveState(s.core,paused),"Cannot suspend source");uint8_t lcd1[32],lcd2[32];XgbaProviderSha256((uint8_t*)s.lcd,TARDIS_LCD_PIXELS*sizeof(mColor),lcd1);
    /* Only after a checked guest request does the destination core launch. */
    CHECK(open_world(&d,b,bn,TARDIS_HASH_B,sidecar,1),"Cannot open destination fixture");
    CHECK(XgbaTardisArm(&d.device,d.sha,1u<<7,2),"Cannot arm authenticated destination");
    frames(&d,0,120);
    CHECK(read_probe(&d,0)==0x58475444u&&read_probe(&d,1)==1&&d.device.successful_reads==1&&read_probe(&d,7)==7,"Destination guest sidecar validation failed");
    tap(&d,2);CHECK(read_probe(&d,2)==1&&read_probe(&d,3)==1&&!XgbaTardisTake(&d.device,&no),"Destination unarmed guest target was not refused");
    tap(&d,1);CHECK(read_probe(&d,4)==1&&read_probe(&d,5)==1&&take(&d,7,2),"Destination A return request not authenticated/take-once");
    XgbaTardisDisarm(&d.device);pixels(&d,dest_rgba);
    CHECK(s.core->saveState(s.core,after)&&!memcmp(paused,after,sz),"Suspended source state changed");
    XgbaProviderSha256((uint8_t*)s.lcd,TARDIS_LCD_PIXELS*sizeof(mColor),lcd2);CHECK(!memcmp(lcd1,lcd2,32),"Suspended source LCD changed");
    tap(&s,0x100);CHECK(read_probe(&s,6)==1,"Source guest did not resume after return");
    pixels(&s,source_rgba);ok=1;
done:
    close_world(&d);close_world(&s);free(paused);free(after);return ok;
#undef CHECK
}
