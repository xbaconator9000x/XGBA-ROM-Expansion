#define _POSIX_C_SOURCE 200809L
#include "private_runtime.h"
#include "xgba_mgba_device.h"
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef PRIVATE_SYNTHETIC_TEST
#include "tardis_probe_identities.h"
#endif
extern void XgbaProviderSha256(const uint8_t*,size_t,uint8_t[32]);
#define HROM "d200cc8f9bb25b9872a8af789d913673a6b909178a8ab2c8bd770d961731514c"
#define FROM "48c1875729bc41f70581ea609e3dacd97822c6a077867e740777d79605f9357c"
#define HSAVE "ed9c651aa19139495d3f629177f7f1077df2541bb539354f8cf8db59c23fdc83"
#define HNS_ARRIVAL "729d8868fad52b3346d741e74c7cadd4c5a9eef8071a562dd2ff4c4e7b1d2424"
#define FR_MUTED "886e909b2f88566cd0f6a84ef3723267d8ca7b97439de4b7f9f810ef15d3792f"
#define FSAVE "38b4c9587f5953ebd9dd857ebc839771ba7ec9a3efd1dfa91a273dacbce1f487"
struct World {struct mCore *core; struct XgbaGbaDevice device; uint8_t *rom;size_t n;uint8_t sha[32];uint8_t *flash; mColor *lcd;void *pause;size_t pause_size;uint8_t pause_lcd[32];int index;};
struct Journey {struct World w[2];unsigned active;uint64_t generation;int failed;int await_neutral;};
static int hex_eq(const uint8_t *sha,const char *hex){
 for(int i=0;i<32;i++){unsigned x; if(sscanf(hex+2*i,"%2x",&x)!=1||sha[i]!=x)return 0;}return 1;
}
static uint8_t *read_exact(const char *path,size_t n){FILE *f=fopen(path,"rb");if(!f)return NULL;uint8_t *b=malloc(n);if(!b||fread(b,1,n,f)!=n||fgetc(f)!=EOF){free(b);b=NULL;}fclose(f);return b;}
static int allowed_rom(const uint8_t *sha,int index){
#ifdef PRIVATE_SYNTHETIC_TEST
 return !memcmp(sha,index?TARDIS_HASH_B:TARDIS_HASH_A,32);
#else
 return hex_eq(sha,index?FROM:HROM)||(index&&hex_eq(sha,FR_MUTED));
#endif
}
static int allowed_save(const uint8_t *b,int index){
 uint8_t sha[32];XgbaProviderSha256(b,131072,sha);
 int blank=1;for(size_t i=0;i<131072;i++)if(b[i]!=255){blank=0;break;}
 return blank||hex_eq(sha,index?FSAVE:HSAVE)||(index==0&&hex_eq(sha,HNS_ARRIVAL));
}
int journey_verify_input(unsigned slot,const char *path){
 if(slot>3||!path)return 0;
 int index=slot&1;
 size_t n=slot>=2?131072:index?16u<<20:32u<<20;
#ifdef PRIVATE_SYNTHETIC_TEST
 if(slot<2){FILE *f=fopen(path,"rb");if(!f)return 0;if(fseek(f,0,SEEK_END)){fclose(f);return 0;}long length=ftell(f);fclose(f);if(length<192||length>2048*1024)return 0;n=(size_t)length;}
#endif
 uint8_t *bytes=read_exact(path,n);if(!bytes)return 0;
 int ok;
 if(slot>=2)ok=allowed_save(bytes,index);
 else {uint8_t sha[32];XgbaProviderSha256(bytes,n,sha);ok=allowed_rom(sha,index);}
 free(bytes);return ok;
}
static int preflight(struct World *w,const char *rom,const char *save,int index){
 w->index=index;
#ifdef PRIVATE_SYNTHETIC_TEST
 FILE *f=fopen(rom,"rb");if(!f)return 0;if(fseek(f,0,SEEK_END)){fclose(f);return 0;}long n=ftell(f);fclose(f);if(n<192||n>2048*1024)return 0;w->n=n;
#else
 w->n=index?16u*1024u*1024u:32u*1024u*1024u;
#endif
 w->rom=read_exact(rom,w->n);if(!w->rom)return 0;XgbaProviderSha256(w->rom,w->n,w->sha);
 if(!allowed_rom(w->sha,index))return 0;
 if(save&&*save){
   uint8_t *b=read_exact(save,131072);if(!b)return 0;
   if(!allowed_save(b,index)){free(b);return 0;}
   w->flash=b;
 }return 1;
}
static int lookup(void *ctx,const char *id,uint64_t *n,uint8_t sha[32]){
#ifdef PRIVATE_SYNTHETIC_TEST
 struct World *w=ctx; if(strcmp(id,w->index?"route.b":"route.a"))return 1;uint8_t b[64];for(unsigned i=0;i<64;i++)b[i]=(uint8_t)((w->index?0xa0:0x31)+i);*n=64;XgbaProviderSha256(b,64,sha);return 0;
#else
 (void)ctx;(void)id;(void)n;(void)sha;return 1;
#endif
}
static int read_data(void *ctx,const char *id,uint8_t *b,size_t cap,size_t *n){
#ifdef PRIVATE_SYNTHETIC_TEST
 struct World *w=ctx;if(cap<64||strcmp(id,w->index?"route.b":"route.a"))return 1;for(unsigned i=0;i<64;i++)b[i]=(uint8_t)((w->index?0xa0:0x31)+i);*n=64;return 0;
#else
 (void)ctx;(void)id;(void)b;(void)cap;(void)n;return 1;
#endif
}
static int open_world(struct World *w){
 w->lcd=calloc(PRIVATE_PIXELS,sizeof(mColor));if(!w->lcd)return 0;w->core=GBACoreCreate();if(!w->core)return 0;
 if(!w->core->init(w->core)){w->core=NULL;return 0;}
 mCoreInitConfig(w->core,NULL);w->core->setVideoBuffer(w->core,w->lcd,240);
 struct VFile *vf=VFileFromConstMemory(w->rom,w->n);if(!vf||!w->core->loadROM(w->core,vf))return 0;
 if(w->flash){struct VFile *save=VFileMemChunk(w->flash,131072);if(!save||!w->core->loadSave(w->core,save))return 0;}
 w->core->reset(w->core);
 w->core->rtc.override=RTC_FIXED;w->core->rtc.value=1797991200000LL;
 struct XgbaMgbaProviderV1 host={.abi_version=1,.struct_size=sizeof(host),.context=w,.lookup=lookup,.read=read_data};
 strcpy(host.source_id,w->index?"private-firered":"private-heart-soul");memcpy(host.source_sha256,w->sha,32);
 if(XgbaDeviceInit(&w->device,&host,1,host.source_id,w->sha))return 0;
 ((struct GBA*)w->core->board)->xgbaDevice=&w->device;return 1;
}
static unsigned target(const struct World *w){
#ifdef PRIVATE_SYNTHETIC_TEST
 return w->index?7:2;
#else
 return w->index?7:1;
#endif
}
static int arm(Journey *j,struct World *w){return XgbaTardisArm(&w->device,w->sha,1u<<target(w),++j->generation);}
void journey_close(Journey *j){
 if(!j)return;for(int i=0;i<2;i++){struct World *w=&j->w[i];if(w->core){((struct GBA*)w->core->board)->xgbaDevice=NULL;mCoreConfigDeinit(&w->core->config);w->core->deinit(w->core);}free(w->rom);free(w->flash);free(w->lcd);free(w->pause);}free(j);
}
Journey *journey_open(const char *hrom,const char *from,const char *hsave,const char *fsave,char *error,size_t cap){
 if(!error||!cap)return NULL;Journey *j=calloc(1,sizeof(*j));if(!j){snprintf(error,cap,"Out of memory");return NULL;}
 if(!preflight(&j->w[0],hrom,hsave,0)){snprintf(error,cap,"H&S file not the exact prepared ROM / reviewed save");goto fail;}
 if(!preflight(&j->w[1],from,fsave,1)){snprintf(error,cap,"FireRed file not the exact prepared ROM / reviewed save");goto fail;}
 if(!open_world(&j->w[0])||!arm(j,&j->w[0])){snprintf(error,cap,"Cannot initialize native H&S");goto fail;}return j;
fail:journey_close(j);return NULL;
}
static int suspend_world(struct World *w){
 free(w->pause);w->pause_size=w->core->stateSize(w->core);w->pause=malloc(w->pause_size);
 if(!w->pause||!w->core->saveState(w->core,w->pause))return 0;
 XgbaProviderSha256((uint8_t*)w->lcd,PRIVATE_PIXELS*sizeof(mColor),w->pause_lcd);return 1;
}
static int resume_world(struct World *w){
 if(!w->pause||w->core->stateSize(w->core)!=w->pause_size)return 0;
 void *after=malloc(w->pause_size);uint8_t lcd[32];if(!after)return 0;
 XgbaProviderSha256((uint8_t*)w->lcd,PRIVATE_PIXELS*sizeof(mColor),lcd);
 int ok=w->core->saveState(w->core,after)&&!memcmp(after,w->pause,w->pause_size)&&!memcmp(lcd,w->pause_lcd,32);
 free(after);return ok;
}
static void pixels(struct World *w,uint32_t *out){for(size_t i=0;i<PRIVATE_PIXELS;i++){uint32_t c=w->lcd[i];
#ifdef COLOR_16_BIT
 uint32_t r=(c&31u)*255u/31u,g=((c>>5)&31u)*255u/31u,b=((c>>10)&31u)*255u/31u;
#else
 uint32_t r=c&255u,g=(c>>8)&255u,b=(c>>16)&255u;
#endif
 out[i]=0xff000000u|(r<<16)|(g<<8)|b;}}
int journey_frame(Journey *j,unsigned keys,uint32_t *out,char *error,size_t cap){
 if(!j||j->failed||!out)return -1;
 struct World *w=&j->w[j->active];if(j->await_neutral){if(!(keys&0x3ff))j->await_neutral=0;keys=0;}w->core->setKeys(w->core,keys&0x3ff);w->core->runFrame(w->core);
 struct XgbaTardisRequest request={0};
 if(XgbaTardisTake(&w->device,&request)){
    struct XgbaTardisRequest duplicate={0};
    if(request.target!=target(w)||request.generation!=j->generation||memcmp(request.source_sha256,w->sha,32)||XgbaTardisTake(&w->device,&duplicate)){snprintf(error,cap,"Invalid native route receipt");goto fail;}
    XgbaTardisDisarm(&w->device);w->core->setKeys(w->core,0);
    if(!suspend_world(w)){snprintf(error,cap,"Cannot capture paused source");goto fail;}
    struct World *d=&j->w[1-j->active];
    if(d->core?!resume_world(d):!open_world(d)){snprintf(error,cap,"Destination state failed; original input untouched");goto fail;}
    if(!arm(j,d)){snprintf(error,cap,"Destination route refused");goto fail;}
    j->active=1-j->active;j->await_neutral=1;w=d;
 }
 pixels(w,out);return (int)j->active;
fail:j->failed=1;return -1;
}
#ifdef PRIVATE_SYNTHETIC_TEST
uint32_t journey_read(Journey *j,uint32_t addr){struct mCore *c=j->w[j->active].core;return c->busRead32(c,addr);}
#endif
