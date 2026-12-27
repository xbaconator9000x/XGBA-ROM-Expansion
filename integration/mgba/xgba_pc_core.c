#include "xgba_pc_core.h"
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>
#include <stdlib.h>
#include <string.h>
extern void XgbaProviderSha256(const uint8_t *,size_t,uint8_t[32]);
enum { FLASH=0x20000, ROM=32<<20, W=240, H=160 };
struct XgbaPcCore { struct mCore *core; uint8_t *rom; mColor lcd[W*H]; bool initialized,frame_ready; };
static bool pinned(const uint8_t *rom,size_t n){
 static const uint8_t gg[32]={0x0e,0xbb,0x42,0xa3,0xe0,0xb2,0x4b,0xfe,0x70,0xa8,0xd3,0xec,0xbb,0xdc,0xd1,0x2c,0x96,0xf7,0xdb,0x98,0xc2,0x6d,0x77,0xb9,0xc0,0xba,0x33,0xac,0x25,0x77,0xb2,0xbe};
 static const uint8_t rr[32]={0x05,0xf3,0x6b,0xca,0xa3,0x17,0xcd,0x32,0xec,0x8e,0xba,0x52,0x94,0xf4,0x5a,0xe0,0x00,0x40,0x0a,0x71,0x7a,0xb6,0x90,0x46,0x69,0x99,0xa9,0xa8,0x58,0xc0,0x6a,0x1a};
 static const uint8_t origin[32]={0xe5,0xe3,0xf3,0x03,0x35,0x6d,0x60,0x63,0x74,0xa7,0x23,0xf7,0x5e,0x67,0xe4,0xd1,0x12,0xed,0x01,0xf2,0x1e,0xa9,0x9f,0x9f,0xd7,0xf8,0x1a,0xd6,0xb5,0x6a,0x1d,0xaf};
 uint8_t sha[32]; if(!rom||n!=ROM)return false;
 XgbaProviderSha256(rom,n,sha);return !memcmp(sha,gg,32)||!memcmp(sha,rr,32)||!memcmp(sha,origin,32);
}
void xgba_pc_core_close(struct XgbaPcCore *s){
 if(!s)return;
 if(s->initialized){mCoreConfigDeinit(&s->core->config);s->core->deinit(s->core);}
 else free(s->core);
 free(s->rom);free(s);
}
static struct XgbaPcCore *mount(const uint8_t *rom,size_t n,const uint8_t *seed,size_t len){
 if(!rom||!seed||len!=FLASH||!n)return NULL;
 struct XgbaPcCore *s=calloc(1,sizeof(*s));if(!s)return NULL;
 s->rom=malloc(n);s->core=GBACoreCreate();
 if(!s->rom||!s->core||!s->core->init(s->core))goto bad;
 s->initialized=true;memcpy(s->rom,rom,n);
 mCoreInitConfig(s->core,NULL);s->core->setVideoBuffer(s->core,s->lcd,W);
 struct VFile *r=VFileFromConstMemory(s->rom,n);
 if(!r)goto bad;
 if(!s->core->loadROM(s->core,r)){r->close(r);goto bad;}
 struct VFile *f=VFileMemChunk(seed,len);
 if(!f)goto bad;
 if(!s->core->loadSave(s->core,f)){f->close(f);goto bad;}
 s->core->reset(s->core);
 /* Exact reviewed cartridges use FLASH1M. Hydrate autodetect before first frame. */
 struct GBASavedata *sd=&((struct GBA*)s->core->board)->memory.savedata;
 if(sd->type==GBA_SAVEDATA_AUTODETECT)GBASavedataForceType(sd,GBA_SAVEDATA_FLASH1M);
 if(sd->type!=GBA_SAVEDATA_FLASH1M)goto bad;
 uint8_t *actual=malloc(FLASH);
 bool ok=actual&&xgba_pc_core_flash(s,actual,FLASH)&&!memcmp(actual,seed,FLASH);
 free(actual);if(!ok)goto bad;
 return s;
 bad:xgba_pc_core_close(s);return NULL;
}
struct XgbaPcCore *xgba_pc_core_open(const uint8_t *rom,size_t n,const uint8_t *seed,size_t len){
 return pinned(rom,n)?mount(rom,n,seed,len):NULL;
}
bool xgba_pc_core_frame(struct XgbaPcCore *s,unsigned keys){
 if(!s||keys>0x3ff)return false;
 s->core->setKeys(s->core,keys);s->core->runFrame(s->core);s->core->setKeys(s->core,0);
 s->frame_ready=true;return true;
}
static uint8_t *span(struct XgbaPcCore *s,uint32_t a,size_t n,bool write){
 if(!s||!n)return NULL;
 unsigned region=a>>24;
 if(region!=2&&(write||region!=3))return NULL;
 size_t size=0,off=a&0xffffff;uint8_t *p=s->core->getMemoryBlock(s->core,region,&size);
 return p&&n<=size&&off<=size-n?p+off:NULL;
}
bool xgba_pc_core_read(struct XgbaPcCore *s,uint32_t a,uint8_t *out,size_t n){
 uint8_t *p=span(s,a,n,false);if(!p||!out)return false;memcpy(out,p,n);return true;
}
bool xgba_pc_core_compare_byte(struct XgbaPcCore *s,uint32_t a,uint8_t expected,uint8_t value){
 uint8_t *p=span(s,a,1,true);if(!p||*p!=expected)return false;*p=value;return true;
}
bool xgba_pc_core_flash(struct XgbaPcCore *s,uint8_t *out,size_t n){
 if(!s||!out||n!=FLASH)return false;
 size_t size=0;uint8_t *p=s->core->getMemoryBlock(s->core,GBA_REGION_SRAM_MIRROR,&size);
 if(!p||size!=FLASH)return false;memcpy(out,p,n);return true;
}
bool xgba_pc_core_restore(struct XgbaPcCore *s,const uint8_t *in,size_t n){
 if(!s||!in||n!=FLASH)return false;
 size_t size=0;uint8_t *p=s->core->getMemoryBlock(s->core,GBA_REGION_SRAM_MIRROR,&size);
 if(!p||size!=FLASH)return false;memcpy(p,in,n);return !memcmp(p,in,n);
}
bool xgba_pc_core_rgb(struct XgbaPcCore *s,uint8_t *out,size_t n){
 if(!s||!s->frame_ready||!out||n!=W*H*3)return false;
 for(unsigned i=0;i<W*H;i++){
  mColor v=s->lcd[i];
#ifdef COLOR_16_BIT
  out[3*i]=(v&31)*255/31;
 #ifdef COLOR_5_6_5
  out[3*i+1]=((v>>5)&63)*255/63;out[3*i+2]=((v>>11)&31)*255/31;
 #else
  out[3*i+1]=((v>>5)&31)*255/31;out[3*i+2]=((v>>10)&31)*255/31;
 #endif
#else
  out[3*i]=v&255;out[3*i+1]=(v>>8)&255;out[3*i+2]=(v>>16)&255;
#endif
 }
 return true;
}
